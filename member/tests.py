from django.test import TestCase
from user.models import User, MetaData
from coach.models import Coach
from package.models import Package
from transaction.models import Debit, Bill
from .models import Member, Visit, Program
from datetime import date,timedelta
from django.core import signing


class GymTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user('manager',password='temporary',is_manager=True,is_employee=False)
        self.client.login(username='manager',password='temporary')
        self.client.get('/managerDashboard/')
        self.plan = Package.objects.create(name='Standard',frequency='monthly',price=500)
        self.m = Member.objects.create(name='Test',package=self.plan,memberId='FKM-1')

    def test_pages(self):
        Coach.objects.create(name='Coach',salary=100)
        for path in ['managerDashboard','coachDashboard','member','member/admin_view','member/bill','coach','coach/book','user','schedule','package','transaction','equipment','equipment/book','reports','settings/password']+['desk/'+x for x in ['workout','diet','attendance','membership','profile','bmi']]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get('/'+path+'/',follow=True).status_code,200)

    def test_month(self):
        MetaData.objects.update(lastChecked=date.today().replace(day=1)-timedelta(days=1))
        for _ in range(2):
            self.client.get('/managerDashboard/')
        self.assertEqual(Bill.objects.count(),1)

    def test_register(self):
        self.client.post('/member/',dict(name='New',phone='1234567890',package=str(self.plan.pk),amount='300',dob='2000-01-01'))
        self.assertEqual(Debit.objects.get().amount,300)
        self.assertEqual(Bill.objects.get().due_amount,200)
        self.client.post('/member/pay/',dict(memberId='FKM-2',amount='200'))
        self.assertEqual(MetaData.objects.get().funds,500)
        self.assertEqual(Bill.objects.get().due_amount,0)

    def test_attendance(self):
        path='/desk/attendance/'
        self.client.post(path,dict(scan='bad'))
        self.assertFalse(Visit.objects.exists())
        self.client.post(path,dict(scan=signing.dumps(self.m.pk,salt='visit')))
        self.assertEqual(Visit.objects.count(),1)
        self.client.post(path,dict(member=self.m.pk))
        self.assertEqual(Visit.objects.count(),1)
        self.assertContains(self.client.get(path+'1/'),'data:image/png')

    def test_programs(self):
        for kind in ['workout','diet']:
            path='/desk/'+kind+'/'
            data=dict(member=self.m.pk,title='A',instructions='Steps')
            self.client.post(path,data)
            url=path+str(Program.objects.get().pk)+'/'
            self.client.post(url,dict(data,title='B'))
            self.assertContains(self.client.get(path),'B')
            self.client.post(url,dict(remove='1'))
            self.assertFalse(Program.objects.exists())

    def test_profile(self):
        self.client.post('/desk/profile/',dict(name='Sam'))
        self.manager.refresh_from_db()
        self.assertEqual(self.manager.name,'Sam')
        self.assertContains(self.client.post('/desk/bmi/',dict(height_cm=180,weight_kg=81)),'25.00')

    def test_roles(self):
        self.client.force_login(User.objects.create_user('staff'))
        self.assertEqual(self.client.get('/employeeDashboard/').status_code,200)
        for url in ['/managerDashboard/','/reports/','/package/']:
            self.assertEqual(self.client.get(url).status_code,302)

    def test_operations(self):
        from schedule.models import Schedule
        from equipment.models import EquipmentType,EquipmentActivityTrack,Equipment
        from coach.models import CoachActivityTrack
        tomorrow = date.today()+timedelta(days=1)
        slot = dict(day=tomorrow.strftime('%A'),start_time='07:00',end_time='19:00',name='package')
        self.client.post('/schedule/',slot)
        shift=Schedule.objects.get()
        self.plan.schedules.add(shift)
        category=EquipmentType.objects.create(name='Strength')
        self.plan.equipmentType.add(category)
        self.client.post('/equipment/',dict(name='Rack',serial='X',brand='Gym',price=100,eqType=category.pk))
        self.assertTrue(Equipment.objects.exists())
        data=dict(name='Trainer',phone='111222',salary=100,dob='2000-01-01',schedule=shift.pk)
        self.client.post('/coach/',data)
        coach=Coach.objects.get()
        self.client.post('/user/',dict(data,username='sam',password='test-only',name='Sam',phone='222333'))
        staff=User.objects.get(username='sam')
        for url in ['coach/edit/1','equipment/edit/1','member/edit/1','package/edit/1','schedule/edit/1','user/edit/2','coach/activity/','equipment/activity/','transaction/payE/2','transaction/payC/1']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get('/'+url).status_code,200)
        self.client.post('/transaction/payE/2',dict(amount=50))
        self.client.post('/transaction/payC/1',dict(amount=50))
        self.assertEqual(MetaData.objects.get().funds,-200)
        booking=dict(memId=self.m.memberId,date=str(tomorrow)+'T10:00')
        self.client.post('/coach/book/',dict(booking,coachId=coach.coachId,amount=400))
        self.assertTrue(CoachActivityTrack.objects.exists())
        self.client.post('/equipment/book/',dict(booking,serial='X'))
        self.assertTrue(EquipmentActivityTrack.objects.exists())

    def test_expiry_and_plans(self):
        self.client.post('/package/',dict(name='Pass',paymentFreq='daily',price=20))
        plan=Package.objects.get(name='Pass')
        self.client.post('/package/edit/2',dict(name='Day',paymentFreq='daily',price=25))
        plan.refresh_from_db()
        self.assertEqual(plan.price,25)
        self.client.post('/desk/membership/1/',dict(package=plan.pk,status='on',expires=date.today()-timedelta(days=1)))
        self.client.post('/desk/attendance/',dict(member=1))
        self.assertFalse(Visit.objects.exists())
        self.assertEqual(self.client.get('/reports/').context['stats'],[0,1,0])

    def test_member_changes(self):
        self.client.post('/member/edit/1',dict(name='Updated',phone='1234567',package=1))
        self.m.refresh_from_db()
        self.assertEqual(self.m.name,'Updated')
        self.client.get('/package/delete/1')
        self.assertTrue(Member.objects.exists())
        self.client.get('/member/deactivate/1')
        self.m.refresh_from_db()
        self.assertFalse(self.m.status)
        self.client.get('/member/active/1')
        self.m.refresh_from_db()
        self.assertTrue(self.m.status)
        self.client.get('/member/delete/1')
        self.assertFalse(Member.objects.exists())
        self.client.get('/package/delete/1')
        self.assertFalse(Package.objects.exists())

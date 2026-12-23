from datetime import datetime, date, time
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin
from django.db import transaction
from coach.models import Coach
from user.models import User, MetaData
from member.models import Member
from package.models import Package
from schedule.models import DAY_CHOICES, TYPE_CHOICE


class InputChecks(MiddlewareMixin):
    """Validate shared fields before legacy multi-table form submissions."""
    def process_view(self,request,view,args,kwargs):
        match = request.resolver_match
        app, action = match.namespace, match.url_name
        if not request.user.is_authenticated or app not in ('member','coach','equipment','schedule','package','user','transaction'):
            return
        if request.method != 'POST':
            return
        data = request.POST
        try:
            self.validate(app,action,data,kwargs.get('pk'))
        except (ValueError,KeyError,TypeError):
            messages.error(request,'Check required fields, dates, unique contacts and whole amounts.')
            if action == 'book':
                return redirect('/'+app+'/activity/')
            return redirect(request.path)
        with transaction.atomic():
            if not MetaData.objects.exists():
                MetaData.objects.create(lastChecked=date.today())
            return view(request,*args,**kwargs)

    def validate(self,app,action,d,pk):
        if action == 'book':
            if datetime.strptime(d['date'],'%Y-%m-%dT%H:%M') < datetime.now():
                raise ValueError
        if action in ('payC','payE','book') and app != 'equipment':
            if not 0 < int(d['amount']) < 10**10:
                raise ValueError
        if action not in ('index','edit') or app=='transaction':
            return
        if not d['name'].strip() or len(d['name'])>50:
            raise ValueError
        if app=='schedule':
            if d['name'] not in dict(TYPE_CHOICE) or d['day'] not in dict(DAY_CHOICES) or time.fromisoformat(d['start_time'])>=time.fromisoformat(d['end_time']):
                raise ValueError
        if app=='package' and d['paymentFreq'] not in ('monthly','daily'):
            raise ValueError
        if app=='member' and not Package.objects.filter(pk=int(d['package'].split(' ')[0])).exists():
            raise ValueError
        for field in ('salary','price'):
            if field in d and not 0 <= float(d[field]) < 10**10:
                raise ValueError
        if 'price' in d and not d['price'].isdigit():
            raise ValueError
        if app in ('coach','member','user'):
            model = {'coach':Coach,'member':Member,'user':User}[app]
            if not d['phone'].strip() or len(d['phone'])>14 or model.objects.exclude(pk=pk).filter(phone=d['phone']).exists():
                raise ValueError
            if action=='index' and date.fromisoformat(d['dob'])>=date.today():
                raise ValueError
            if app=='user' and action=='index' and (not d['password'] or User.objects.filter(username=d['username']).exists()):
                raise ValueError

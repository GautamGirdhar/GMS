from datetime import date, timedelta
import segno
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db.models import Count, Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404
from member.models import Member, Visit, Program
from transaction.models import Debit
from coach.models import Coach
from user.models import User
from .decorators import manager_access


def metrics():
    today = date.today()
    days = [today - timedelta(days=n) for n in reversed(range(7))]
    visits = dict(Visit.objects.filter(day__gte=days[0]).values_list('day').annotate(n=Count('id')))
    members = Member.objects.all()
    expired = members.filter(expires__lt=today).count()
    active = members.filter(status=True, package__isnull=False).exclude(expires__lt=today).count()
    total = members.count()
    revenue = Debit.objects.filter(date__date__range=(today.replace(day=1),today)).aggregate(s=Sum('amount'))['s'] or 0
    return dict(cards=[('Members',total,'users'),('Active memberships',active,'circle-check'),
        ('Expired memberships',expired,'calendar-xmark'),('Trainers',Coach.objects.count(),'dumbbell'),
        ('Check-ins today',visits.get(today,0),'qrcode'),('Monthly revenue',f'৳ {revenue:,.2f}','wallet')],
        stats=[active,expired,total-active-expired], days=[d.strftime('%a %d') for d in days],
        counts=[visits.get(d,0) for d in days])


@manager_access
def reports(request):
    return render(request,'reports.html',dict(metrics(),rows=Debit.objects.select_related('payed_by').order_by('-date')))


class BMI(forms.Form):
    height_cm = forms.DecimalField(min_value=30,max_value=300,decimal_places=2)
    weight_kg = forms.DecimalField(min_value=1,max_value=800,decimal_places=2)


class CheckIn(forms.Form):
    member = forms.ModelChoiceField(Member.objects.all(), required=False)
    scan = forms.CharField(required=False,label='QR scanner input',max_length=250)

    def clean(self):
        data = super().clean()
        if data.get('scan'):
            try:
                pk = signing.loads(data['scan'],salt='visit')
                data['member'] = Member.objects.get(pk=pk)
            except (signing.BadSignature,Member.DoesNotExist):
                raise forms.ValidationError('Invalid member code.')
        m = data.get('member')
        if not m or not m.status or not m.package_id or (m.expires and m.expires < date.today()):
            raise forms.ValidationError('Select a member with an active membership.')
        return data


@login_required
def desk(request,section,pk=None):
    post = request.POST if request.method == 'POST' else None
    ctx = dict(section=section)
    if section in ('workout','diet'):
        rows = Program.objects.filter(kind=section).select_related('member')
        item = get_object_or_404(rows,pk=pk) if pk else Program(kind=section)
        if post and pk and 'remove' in post:
            item.delete()
            return redirect('desk',section)
        form = forms.modelform_factory(Program,fields=['member','title','instructions'])(post,instance=item)
        ctx.update(rows=rows,program=True)
    elif section == 'profile':
        form = forms.modelform_factory(User,fields=['name','email','phone','address'])(post,instance=request.user)
    elif section == 'membership' and request.user.is_manager:
        rows = Member.objects.select_related('package')
        ctx.update(members=rows)
        form = None
        if pk:
            form = forms.modelform_factory(Member,fields=['package','expires','status'],widgets={'expires':forms.DateInput(format='%Y-%m-%d',attrs={'type':'date'})})(post,instance=get_object_or_404(rows,pk=pk))
    elif section == 'bmi':
        form = BMI(post)
    elif section == 'attendance':
        form = CheckIn(post)
        ctx.update(visits=Visit.objects.select_related('member').order_by('-id')[:50],badges=Member.objects.all())
        if pk:
            ctx['badge'] = get_object_or_404(Member,pk=pk)
            ctx['code'] = signing.dumps(pk,salt='visit')
            ctx['qr'] = segno.make_qr(ctx['code']).png_data_uri(scale=5)
    else:
        raise Http404
    if form and form.is_valid():
        data = form.cleaned_data
        if section == 'bmi':
            ctx['result'] = round(data['weight_kg']/(data['height_cm']/100)**2,2)
        else:
            if section == 'attendance':
                _,created = Visit.objects.get_or_create(member=data['member'],day=date.today())
                messages.info(request,'Checked in.' if created else 'Already checked in today.')
            else:
                form.save()
                messages.success(request,'Changes saved.')
            return redirect('desk',section)
    return render(request,'desk.html',dict(ctx,form=form))

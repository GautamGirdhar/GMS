from django.contrib.auth.management.commands.createsuperuser import Command as CreateSuperuser
from django.db import transaction
from user.models import MetaData, User
from datetime import date


class Command(CreateSuperuser):
    help = "Create a Django administrator with the gym manager role"

    @transaction.atomic
    def handle(self, *args, **options):
        previous = set(User.objects.values_list('pk', flat=True))
        super().handle(*args, **options)
        User.objects.filter(is_superuser=True).exclude(pk__in=previous).update(is_manager=True, is_employee=False)
        if not MetaData.objects.exists():
            MetaData.objects.create(lastChecked=date.today())

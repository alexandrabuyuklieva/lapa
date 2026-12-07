from functools import partial

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from reports.models import PetReport
from sightings.models import Sighting

from .tasks import notify_owner_about_sighting, send_new_report_alert


@receiver(post_save, sender=PetReport, dispatch_uid="alert_on_new_report")
def alert_city_on_new_report(sender, instance: PetReport, created: bool, raw: bool = False, **kwargs):
    if created and not raw and instance.is_active:
        transaction.on_commit(partial(send_new_report_alert.delay, instance.pk))


@receiver(post_save, sender=Sighting, dispatch_uid="notify_on_new_sighting")
def notify_owner_on_new_sighting(sender, instance: Sighting, created: bool, raw: bool = False, **kwargs):
    if created and not raw:
        transaction.on_commit(partial(notify_owner_about_sighting.delay, instance.pk))

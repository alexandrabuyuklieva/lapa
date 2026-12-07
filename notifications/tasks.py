import logging
from datetime import timedelta
from smtplib import SMTPException

from celery import shared_task
from django.utils import timezone

from accounts.models import Profile, User
from reports.models import PetReport
from sightings.models import Sighting

from .emails import absolute_url, send_templated

logger = logging.getLogger(__name__)

EMAIL_TASK_OPTIONS = {
    "autoretry_for": (SMTPException, ConnectionError, TimeoutError),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}


def city_subscribers(city_id: int, exclude_user_id: int | None = None):
    users = User.objects.filter(
        is_active=True, profile__subscribed_cities=city_id
    ).exclude(email="")
    if exclude_user_id:
        users = users.exclude(pk=exclude_user_id)
    return users.distinct()


@shared_task(**EMAIL_TASK_OPTIONS)
def send_new_report_alert(report_id: int) -> int:
    report = (
        PetReport.objects.with_related().filter(pk=report_id, status=PetReport.Status.ACTIVE).first()
    )
    if report is None:
        return 0
    context = {"report": report, "report_url": absolute_url(report.get_absolute_url())}
    recipients = city_subscribers(report.city_id, exclude_user_id=report.owner_id)
    sent = send_templated(
        "new_report_alert",
        ((user.email, {**context, "recipient": user}) for user in recipients),
    )
    logger.info("Report %s: city alert sent to %s subscribers", report_id, sent)
    return sent


@shared_task(**EMAIL_TASK_OPTIONS)
def notify_owner_about_sighting(sighting_id: int) -> int:
    sighting = (
        Sighting.objects.select_related("report__owner", "report__city", "reporter")
        .filter(pk=sighting_id)
        .first()
    )
    if sighting is None:
        return 0
    owner = sighting.report.owner
    if owner.pk == sighting.reporter_id or not owner.email:
        return 0
    context = {
        "sighting": sighting,
        "report": sighting.report,
        "recipient": owner,
        "sighting_url": absolute_url(sighting.get_absolute_url()),
    }
    return send_templated("sighting_added", [(owner.email, context)])


@shared_task(**EMAIL_TASK_OPTIONS)
def send_daily_digest() -> int:
    since = timezone.now() - timedelta(days=1)
    new_reports = PetReport.objects.active().filter(created_at__gte=since)
    if not new_reports.exists():
        return 0
    profiles = (
        Profile.objects.filter(
            receive_daily_digest=True,
            user__is_active=True,
            subscribed_cities__reports__in=new_reports,
        )
        .exclude(user__email="")
        .select_related("user")
        .prefetch_related("subscribed_cities")
        .distinct()
    )
    messages = []
    for profile in profiles:
        reports = list(
            new_reports.filter(city__in=profile.subscribed_cities.all())
            .exclude(owner=profile.user)
            .select_related("city", "species")
            .order_by("city__name", "-created_at")
        )
        if not reports:
            continue
        items = [(report, absolute_url(report.get_absolute_url())) for report in reports]
        messages.append(
            (profile.user.email, {"recipient": profile.user, "items": items, "date": timezone.localdate()})
        )
    sent = send_templated("daily_digest", messages)
    logger.info("Daily digest sent to %s users", sent)
    return sent


@shared_task
def archive_stale_reports() -> int:
    stale = list(PetReport.objects.stale().select_related("owner"))
    messages = []
    for report in stale:
        report.archive()
        messages.append(
            (
                report.owner.email,
                {
                    "report": report,
                    "recipient": report.owner,
                    "report_url": absolute_url(report.get_absolute_url()),
                },
            )
        )
    send_templated("report_archived", messages)
    logger.info("Archived %s stale reports", len(stale))
    return len(stale)

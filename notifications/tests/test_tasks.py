from datetime import timedelta

from django.core import mail
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from locations.models import City
from notifications import tasks
from reports.models import PetReport
from reports.tests.test_models import make_report
from sightings.models import Sighting


def subscriber(username: str, city: City, **profile) -> User:
    user = User.objects.create_user(username, f"{username}@example.com", "pw-12345-xyz")
    user.profile.subscribed_cities.add(city)
    for key, value in profile.items():
        setattr(user.profile, key, value)
    user.profile.save()
    return user


class NotificationTaskTests(TestCase):
    def setUp(self):
        self.sofia = City.objects.get(slug="sofia")
        self.plovdiv = City.objects.get(slug="plovdiv")
        self.owner = subscriber("owner", self.sofia)
        self.neighbour = subscriber("neighbour", self.sofia)
        self.far_away = subscriber("faraway", self.plovdiv)

    def test_new_report_alerts_city_subscribers_except_owner(self):
        with self.captureOnCommitCallbacks(execute=True):
            report = make_report(self.owner)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["neighbour@example.com"])
        self.assertIn(report.title, message.subject)
        self.assertIn(report.get_absolute_url(), message.body)
        self.assertEqual(message.alternatives[0][1], "text/html")

    def test_sighting_notifies_report_owner(self):
        report = make_report(self.owner)
        with self.captureOnCommitCallbacks(execute=True):
            Sighting.objects.create(
                report=report, reporter=self.neighbour, seen_at=timezone.now(),
                note="Near the river", latitude=report.latitude, longitude=report.longitude,
            )
        self.assertEqual([m.to for m in mail.outbox], [["owner@example.com"]])
        self.assertIn("neighbour", mail.outbox[0].body)

    def test_owner_own_sighting_sends_nothing(self):
        report = make_report(self.owner)
        sighting = Sighting.objects.create(
            report=report, reporter=self.owner, seen_at=timezone.now(),
            note="Seen it myself", latitude=report.latitude, longitude=report.longitude,
        )
        self.assertEqual(tasks.notify_owner_about_sighting(sighting.pk), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_daily_digest_respects_cities_and_opt_out(self):
        subscriber("optout", self.sofia, receive_daily_digest=False)
        make_report(self.owner)
        sent = tasks.send_daily_digest()
        self.assertEqual(sent, 1)
        self.assertEqual(mail.outbox[0].to, ["neighbour@example.com"])
        self.assertIn("Rex", mail.outbox[0].body)

    def test_archive_stale_reports(self):
        stale = make_report(self.owner)
        fresh = make_report(self.owner, pet_name="Bella")
        PetReport.objects.filter(pk=stale.pk).update(updated_at=timezone.now() - timedelta(days=90))
        self.assertEqual(tasks.archive_stale_reports(), 1)
        stale.refresh_from_db()
        fresh.refresh_from_db()
        self.assertEqual(stale.status, PetReport.Status.ARCHIVED)
        self.assertIsNotNone(stale.archived_at)
        self.assertEqual(fresh.status, PetReport.Status.ACTIVE)
        self.assertEqual(mail.outbox[0].to, ["owner@example.com"])

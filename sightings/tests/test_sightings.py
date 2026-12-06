from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from reports.tests.test_models import make_report
from sightings.models import Sighting


class SightingViewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "owner@example.com", "pw-12345-xyz")
        self.helper = User.objects.create_user("helper", "helper@example.com", "pw-12345-xyz")
        self.report = make_report(self.owner)
        self.url = reverse("sightings:create", args=[self.report.pk])

    def payload(self, **overrides) -> dict:
        data = {
            "seen_at": (timezone.localtime() - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
            "note": "Running near the bakery",
            "latitude": str(self.report.latitude),
            "longitude": str(self.report.longitude),
        }
        data.update(overrides)
        return data

    def make_sighting(self) -> Sighting:
        return Sighting.objects.create(
            report=self.report, reporter=self.helper, note="Seen at the bus stop",
            seen_at=timezone.now() - timedelta(minutes=30),
            latitude=self.report.latitude, longitude=self.report.longitude,
        )

    def test_logged_in_user_can_add_sighting(self):
        self.client.force_login(self.helper)
        response = self.client.post(self.url, self.payload())
        sighting = Sighting.objects.get()
        self.assertRedirects(response, sighting.get_absolute_url(), fetch_redirect_response=False)
        self.assertEqual(sighting.reporter, self.helper)

    def test_sighting_before_disappearance_is_rejected(self):
        self.client.force_login(self.helper)
        too_early = timezone.localtime(self.report.last_seen_at) - timedelta(days=1)
        response = self.client.post(self.url, self.payload(seen_at=too_early.strftime("%Y-%m-%dT%H:%M")))
        self.assertIn("seen_at", response.context["form"].errors)
        self.assertFalse(Sighting.objects.exists())

    def test_closed_report_does_not_accept_sightings(self):
        self.report.mark_reunited()
        self.client.force_login(self.helper)
        response = self.client.post(self.url, self.payload())
        self.assertRedirects(response, self.report.get_absolute_url())
        self.assertFalse(Sighting.objects.exists())

    def test_report_owner_can_delete_but_not_edit_others_sighting(self):
        sighting = self.make_sighting()
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("sightings:update", args=[sighting.pk])).status_code, 403)
        self.client.post(reverse("sightings:delete", args=[sighting.pk]))
        self.assertFalse(Sighting.objects.exists())

    def test_stranger_cannot_delete_sighting(self):
        sighting = self.make_sighting()
        stranger = User.objects.create_user("stranger", "s@example.com", "pw-12345-xyz")
        self.client.force_login(stranger)
        response = self.client.post(reverse("sightings:delete", args=[sighting.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Sighting.objects.exists())

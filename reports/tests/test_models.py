from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from locations.models import City
from reports.models import PetReport, Species


def make_report(owner, **overrides) -> PetReport:
    city = City.objects.get(slug="sofia")
    data = dict(
        owner=owner, kind=PetReport.Kind.LOST, pet_name="Rex",
        species=Species.objects.get(slug="dog"), color="black",
        description="Friendly dog", city=city,
        latitude=city.latitude, longitude=city.longitude,
        last_seen_at=timezone.now() - timedelta(hours=2),
    )
    data.update(overrides)
    return PetReport.objects.create(**data)


class PetReportModelTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "owner@example.com", "pw-12345-xyz")

    def test_lost_report_requires_pet_name(self):
        report = make_report(self.owner)
        report.pet_name = ""
        with self.assertRaises(ValidationError):
            report.full_clean()

    def test_pin_far_from_city_is_rejected(self):
        report = make_report(self.owner)
        report.latitude = report.city.latitude + 3
        with self.assertRaises(ValidationError):
            report.full_clean()

    def test_last_seen_cannot_be_in_future(self):
        report = make_report(self.owner)
        report.last_seen_at = timezone.now() + timedelta(days=1)
        with self.assertRaises(ValidationError) as ctx:
            report.full_clean()
        self.assertIn("last_seen_at", ctx.exception.message_dict)

    def test_mark_reunited_and_queryset(self):
        report = make_report(self.owner)
        report.mark_reunited("Back home!")
        self.assertIn(report, PetReport.objects.reunited())
        self.assertNotIn(report, PetReport.objects.active())
        with self.assertRaises(ValidationError):
            report.mark_reunited()

    def test_stale_reports_are_detected(self):
        fresh = make_report(self.owner)
        old = make_report(self.owner, pet_name="Old")
        PetReport.objects.filter(pk=old.pk).update(
            updated_at=timezone.now() - timedelta(days=61)
        )
        stale = PetReport.objects.stale(days=60)
        self.assertIn(old, stale)
        self.assertNotIn(fresh, stale)


class ReportListViewTests(TestCase):
    def setUp(self):
        owner = User.objects.create_user("owner", "owner@example.com", "pw-12345-xyz")
        make_report(owner, pet_name="Rex")
        make_report(owner, pet_name="Mira", species=Species.objects.get(slug="cat"))

    def test_filter_by_species(self):
        response = self.client.get(reverse("reports:list"), {"species": "cat"})
        names = [report.pet_name for report in response.context["reports"]]
        self.assertEqual(names, ["Mira"])

    def test_tampered_sort_parameter_is_ignored(self):
        response = self.client.get(reverse("reports:list"), {"sort": "owner__password"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["reports"]), 2)

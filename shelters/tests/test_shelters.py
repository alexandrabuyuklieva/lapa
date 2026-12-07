from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from locations.models import City
from reports.models import PetReport
from reports.tests.test_models import make_report
from shelters.models import Shelter, ShelterIntake


class ShelterViewTests(TestCase):
    def setUp(self):
        self.city = City.objects.get(slug="sofia")
        self.shelter = Shelter.objects.create(
            name="Happy Tails", city=self.city, address="Main 1", phone="+359 2 123 4567"
        )
        self.staff = User.objects.create_user("staff", "staff@example.com", "pw-12345-xyz")
        self.staff.groups.add(Group.objects.get(name=User.SHELTER_STAFF_GROUP))
        self.shelter.staff.add(self.staff)
        self.owner = User.objects.create_user("owner", "owner@example.com", "pw-12345-xyz")
        self.report = make_report(self.owner, kind=PetReport.Kind.FOUND, pet_name="")

    def test_public_list_and_detail(self):
        self.assertContains(self.client.get(reverse("shelters:list")), "Happy Tails")
        self.assertContains(self.client.get(self.shelter.get_absolute_url()), "+359 2 123 4567")

    def test_staff_can_register_intake_with_preselected_report(self):
        self.client.force_login(self.staff)
        url = reverse("shelters:intake_create", kwargs={"slug": self.shelter.slug})
        response = self.client.post(f"{url}?report={self.report.pk}", {
            "received_at": timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
            "notes": "Healthy",
        })
        self.assertRedirects(response, self.shelter.get_absolute_url())
        intake = ShelterIntake.objects.get()
        self.assertEqual((intake.report, intake.received_by), (self.report, self.staff))

    def test_regular_user_cannot_register_intake(self):
        self.client.force_login(self.owner)
        url = reverse("shelters:intake_create", kwargs={"slug": self.shelter.slug})
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_duplicate_intake_is_rejected(self):
        ShelterIntake.objects.create(shelter=self.shelter, report=self.report, received_at=timezone.now())
        self.client.force_login(self.staff)
        url = reverse("shelters:intake_create", kwargs={"slug": self.shelter.slug})
        response = self.client.post(url, {
            "report": self.report.pk,
            "received_at": timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ShelterIntake.objects.count(), 1)

    def test_verify_requires_permission(self):
        url = reverse("shelters:verify", kwargs={"pk": self.report.pk})
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.force_login(self.staff)
        self.assertRedirects(self.client.post(url), self.report.get_absolute_url())
        self.report.refresh_from_db()
        self.assertTrue(self.report.is_verified)
        self.assertEqual(self.report.verified_by, self.staff)

    def test_dashboard_lists_unverified_reports(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("shelters:dashboard"))
        self.assertContains(response, self.report.title)

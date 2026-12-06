import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import User
from locations.models import City
from reports.models import PetReport, ReportPhoto, Species

from .test_models import make_report

TEMP_MEDIA = tempfile.mkdtemp()


def image_file(name: str = "pet.png") -> SimpleUploadedFile:
    buffer = BytesIO()
    Image.new("RGB", (10, 10), "orange").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def report_payload(**overrides) -> dict:
    city = City.objects.get(slug="sofia")
    data = {
        "kind": "lost", "pet_name": "rex", "species": Species.objects.get(slug="dog").pk,
        "breed": "", "color": "black", "sex": "male", "size": "medium",
        "description": "Ran away in the park.", "features_details": "",
        "city": city.pk, "address_hint": "South Park",
        "last_seen_at": (timezone.localtime() - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M"),
        "latitude": str(city.latitude), "longitude": str(city.longitude),
        "contact_phone": "",
    }
    data.update(overrides)
    return data


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ReportCrudTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.owner = User.objects.create_user("owner", "owner@example.com", "pw-12345-xyz")
        self.stranger = User.objects.create_user("stranger", "s@example.com", "pw-12345-xyz")

    def test_create_requires_login(self):
        response = self.client.get(reverse("reports:create"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('reports:create')}")

    def test_create_report_with_photo(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("reports:create"), report_payload(photo=image_file())
        )
        report = PetReport.objects.get()
        self.assertRedirects(response, report.get_absolute_url())
        self.assertEqual(report.owner, self.owner)
        self.assertEqual(report.pet_name, "Rex")
        self.assertEqual(report.photos.count(), 1)

    def test_create_without_map_pin_shows_error(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("reports:create"), report_payload(latitude="", longitude="")
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("latitude", response.context["form"].errors)
        self.assertFalse(PetReport.objects.exists())

    def test_kind_cannot_be_changed_on_update(self):
        report = make_report(self.owner)
        self.client.force_login(self.owner)
        payload = report_payload(kind="found", color="brown")
        response = self.client.post(reverse("reports:update", args=[report.pk]), payload)
        self.assertRedirects(response, report.get_absolute_url())
        report.refresh_from_db()
        self.assertEqual(report.kind, PetReport.Kind.LOST)
        self.assertEqual(report.color, "brown")

    def test_stranger_cannot_edit_or_delete(self):
        report = make_report(self.owner)
        self.client.force_login(self.stranger)
        self.assertEqual(self.client.get(reverse("reports:update", args=[report.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("reports:delete", args=[report.pk])).status_code, 403)
        self.assertTrue(PetReport.objects.filter(pk=report.pk).exists())

    def test_moderator_can_edit_any_report(self):
        report = make_report(self.owner)
        self.stranger.groups.add(Group.objects.get(name="Moderators"))
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("reports:update", args=[report.pk]))
        self.assertEqual(response.status_code, 200)

    def test_delete_needs_confirmation(self):
        report = make_report(self.owner)
        self.client.force_login(self.owner)
        response = self.client.get(reverse("reports:delete", args=[report.pk]))
        self.assertContains(response, "Delete this report?")
        self.assertTrue(PetReport.objects.filter(pk=report.pk).exists())
        self.client.post(reverse("reports:delete", args=[report.pk]))
        self.assertFalse(PetReport.objects.filter(pk=report.pk).exists())

    def test_mark_reunited(self):
        report = make_report(self.owner)
        self.client.force_login(self.owner)
        url = reverse("reports:reunited", args=[report.pk])
        response = self.client.post(url, {"reunion_story": "Found him!"})
        self.assertIn("confirm", response.context["form"].errors)
        self.client.post(url, {"reunion_story": "Found him!", "confirm": "on"})
        report.refresh_from_db()
        self.assertEqual(report.status, PetReport.Status.REUNITED)
        self.assertEqual(report.reunion_story, "Found him!")

    def test_photo_limit_is_enforced(self):
        report = make_report(self.owner)
        for _ in range(PetReport.MAX_PHOTOS):
            ReportPhoto.objects.create(report=report, image=image_file())
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("reports:photos", args=[report.pk]), {"image": image_file(), "caption": ""}
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertEqual(report.photos.count(), PetReport.MAX_PHOTOS)

    def test_my_reports_shows_only_own_reports(self):
        make_report(self.owner, pet_name="Mine")
        make_report(self.stranger, pet_name="Theirs")
        self.client.force_login(self.owner)
        response = self.client.get(reverse("reports:mine"))
        self.assertEqual([r.pet_name for r in response.context["reports"]], ["Mine"])

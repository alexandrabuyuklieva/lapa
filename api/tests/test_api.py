from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from locations.models import City
from reports.models import PetReport
from reports.tests.test_models import make_report


class ReportApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "owner@example.com", "pw-12345-xyz")
        self.stranger = User.objects.create_user("stranger", "s@example.com", "pw-12345-xyz")
        self.report = make_report(self.owner)
        self.city = City.objects.get(slug="sofia")

    def payload(self, **overrides) -> dict:
        data = {
            "kind": "lost", "pet_name": "Bella", "species": "cat", "city": "sofia",
            "color": "white", "description": "Very shy cat",
            "latitude": str(self.city.latitude), "longitude": str(self.city.longitude),
            "last_seen_at": (timezone.now() - timezone.timedelta(hours=1)).isoformat(),
        }
        data.update(overrides)
        return data

    def test_anonymous_can_list_active_reports(self):
        reunited = make_report(self.owner, pet_name="Luna")
        reunited.mark_reunited()
        response = self.client.get("/api/reports/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.data["results"]]
        self.assertEqual(ids, [self.report.pk])
        response = self.client.get("/api/reports/", {"status": "reunited"})
        self.assertEqual([item["id"] for item in response.data["results"]], [reunited.pk])

    def test_anonymous_cannot_create(self):
        response = self.client.post("/api/reports/", self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_sets_owner_and_validates_model_rules(self):
        self.client.force_authenticate(self.stranger)
        response = self.client.post("/api/reports/", self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(PetReport.objects.get(pk=response.data["id"]).owner, self.stranger)
        response = self.client.post("/api/reports/", self.payload(pet_name=""), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("pet_name", response.data)

    def test_only_owner_can_update_or_delete(self):
        url = f"/api/reports/{self.report.pk}/"
        self.client.force_authenticate(self.stranger)
        self.assertEqual(self.client.patch(url, {"color": "red"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.client.force_authenticate(self.owner)
        response = self.client.patch(url, {"color": "red"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["color"], "red")

    def test_add_sighting_and_mark_reunited(self):
        self.client.force_authenticate(self.stranger)
        response = self.client.post(f"/api/reports/{self.report.pk}/sightings/", {
            "seen_at": timezone.now().isoformat(), "note": "Running near the river",
            "latitude": str(self.report.latitude), "longitude": str(self.report.longitude),
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["reporter"], "stranger")
        self.assertEqual(self.client.post(f"/api/reports/{self.report.pk}/reunited/").status_code, 403)
        self.client.force_authenticate(self.owner)
        response = self.client.post(f"/api/reports/{self.report.pk}/reunited/", {"reunion_story": "Home!"})
        self.assertEqual(response.data["status"], "reunited")

    def test_stats_endpoint(self):
        response = self.client.get("/api/stats/")
        self.assertEqual(response.data["active"], 1)

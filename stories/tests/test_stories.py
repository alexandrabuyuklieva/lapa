from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from reports.models import PetReport
from reports.tests.test_models import make_report
from stories.stats import platform_stats


class StoriesTests(TestCase):
    def setUp(self):
        owner = User.objects.create_user("owner", "owner@example.com", "pw-12345-xyz")
        self.active = make_report(owner)
        self.happy = make_report(owner, pet_name="Luna")
        self.happy.mark_reunited("Found her in the basement!")
        PetReport.objects.filter(pk=self.happy.pk).update(
            created_at=timezone.now() - timedelta(days=4)
        )

    def test_story_list_shows_only_reunited(self):
        response = self.client.get(reverse("stories:list"))
        self.assertContains(response, "Found her in the basement!")
        self.assertNotIn(self.active, response.context["stories"])

    def test_platform_stats(self):
        stats = platform_stats()
        self.assertEqual((stats["total"], stats["active"], stats["reunited"]), (2, 1, 1))
        self.assertEqual(stats["reunion_rate"], 100)
        self.assertAlmostEqual(stats["median_days_to_reunion"], 4, delta=0.1)
        self.assertEqual(stats["by_city"][0]["slug"], "sofia")

    def test_stats_page_renders(self):
        self.assertContains(self.client.get(reverse("stories:stats")), "Lapa in numbers")

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from accounts.forms import RegistrationForm
from accounts.models import Profile, User
from locations.models import City


class UserProfileTests(TestCase):
    def test_profile_is_created_automatically(self):
        user = User.objects.create_user("anna", "anna@example.com", "pw-12345-xyz")
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_groups_are_created_with_permissions(self):
        staff = Group.objects.get(name=User.SHELTER_STAFF_GROUP)
        moderators = Group.objects.get(name=User.MODERATORS_GROUP)
        self.assertTrue(staff.permissions.filter(codename="verify_petreport").exists())
        self.assertTrue(moderators.permissions.filter(codename="delete_petreport").exists())
        self.assertFalse(staff.permissions.filter(codename="delete_petreport").exists())

    def test_role_helpers(self):
        user = User.objects.create_user("eli", "eli@example.com", "pw-12345-xyz")
        self.assertFalse(user.is_shelter_staff)
        user.groups.add(Group.objects.get(name=User.SHELTER_STAFF_GROUP))
        self.assertTrue(user.is_shelter_staff)


class RegistrationTests(TestCase):
    def setUp(self):
        self.city = City.objects.get(slug="sofia")
        self.data = {
            "username": "newbie",
            "email": "NewBie@Example.com",
            "first_name": "New",
            "last_name": "Bie",
            "home_city": self.city.pk,
            "password1": "Sup3r-secret-pw",
            "password2": "Sup3r-secret-pw",
        }

    def test_register_logs_in_and_subscribes_to_city(self):
        response = self.client.post(reverse("accounts:register"), self.data)
        self.assertRedirects(response, reverse("accounts:profile_edit"))
        user = User.objects.get(username="newbie")
        self.assertEqual(user.email, "newbie@example.com")
        self.assertIn(self.city, user.profile.subscribed_cities.all())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_duplicate_email_is_rejected_case_insensitively(self):
        User.objects.create_user("other", "newbie@example.com", "pw-12345-xyz")
        form = RegistrationForm(data=self.data)
        self.assertFalse(form.is_valid())
        self.assertIn("already exists", form.errors["email"][0])

    def test_reserved_username_is_rejected(self):
        form = RegistrationForm(data={**self.data, "username": "Login"})
        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)


class ProfileViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("maria", "maria@example.com", "pw-12345-xyz")

    def test_edit_requires_login(self):
        response = self.client.get(reverse("accounts:profile_edit"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])

    def test_username_cannot_be_changed_through_the_form(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("accounts:profile_edit"), {
            "user-username": "hacker",
            "user-email": "maria@example.com",
            "receive_daily_digest": "on",
        })
        self.assertRedirects(response, self.user.get_absolute_url())
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "maria")

    def test_delete_account_requires_correct_password(self):
        self.client.force_login(self.user)
        url = reverse("accounts:delete")
        self.client.post(url, {"password": "wrong"})
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        self.client.post(url, {"password": "pw-12345-xyz"})
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())

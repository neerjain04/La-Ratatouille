"""One Django test for each account feature."""
from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Profile


User = get_user_model()


class AccountFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "Cookbook-test-592!"
        cls.user = User.objects.create_user("homecook", "cook@example.com", cls.password)

    def test_login_accepts_valid_credentials(self):
        response = self.client.post(reverse("login"), {
            "username": self.user.username, "password": self.password,
        })
        self.assertRedirects(response, reverse("index"))
        self.assertEqual(self.client.session[SESSION_KEY], str(self.user.pk))

    def test_logout_post_clears_session(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("index"))
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_signup_creates_user_and_logs_them_in(self):
        response = self.client.post(reverse("signup"), {
            "username": "newcook", "email": "new@example.com",
            "password1": self.password, "password2": self.password,
        })
        self.assertRedirects(response, reverse("index"))
        user = User.objects.get(username="newcook")
        self.assertEqual(user.email, "new@example.com")
        self.assertTrue(user.check_password(self.password))
        self.assertEqual(self.client.session[SESSION_KEY], str(user.pk))

    def test_delete_account_post_removes_user_profile_and_session(self):
        Profile.objects.create(user=self.user)
        self.client.force_login(self.user)
        response = self.client.post(reverse("delete_account"))
        self.assertRedirects(response, reverse("index"))
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(Profile.objects.filter(user_id=self.user.pk).exists())
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_edit_profile_saves_username_and_email_without_photo(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("edit_profile"), {
            "username": "updatedcook", "email": "updated@example.com",
        })
        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "updatedcook")
        self.assertEqual(self.user.email, "updated@example.com")
        self.assertFalse(Profile.objects.filter(user=self.user).exists())

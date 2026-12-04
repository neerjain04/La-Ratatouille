"""Basis-path cases for the account views, exercised through Django's test client."""
from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import SESSION_KEY, get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Profile


User = get_user_model()


class AccountFeatureTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "Cookbook-test-592!"
        cls.user = User.objects.create_user("homecook", "cook@example.com", cls.password)

    def test_login_get_displays_form(self):
        response = self.client.get(reverse("login"))
        self.assertTemplateUsed(response, "la_ratatouille_app/login.html")
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_accepts_valid_credentials(self):
        response = self.client.post(reverse("login"), {
            "username": self.user.username, "password": self.password,
        })
        self.assertRedirects(response, reverse("index"))
        self.assertEqual(self.client.session[SESSION_KEY], str(self.user.pk))

    def test_login_rejects_invalid_credentials(self):
        response = self.client.post(reverse("login"), {
            "username": self.user.username, "password": "wrong-password",
        })
        self.assertContains(response, "Invalid username or password.")
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_logout_post_clears_session(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("index"))
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_logout_get_leaves_session_active(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.client.session[SESSION_KEY], str(self.user.pk))

    def test_signup_get_displays_form(self):
        response = self.client.get(reverse("signup"))
        self.assertTemplateUsed(response, "la_ratatouille_app/signup.html")
        self.assertFalse(response.context["form"].is_bound)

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

    def test_signup_rejects_duplicate_email(self):
        response = self.client.post(reverse("signup"), {
            "username": "newcook", "email": self.user.email.upper(),
            "password1": self.password, "password2": self.password,
        })
        self.assertFormError(response.context["form"], "email", "This email is already registered.")
        self.assertFalse(User.objects.filter(username="newcook").exists())
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_delete_account_requires_login(self):
        url = reverse("delete_account")
        self.assertRedirects(self.client.post(url), f"{reverse('login')}?next={url}")
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_delete_account_get_only_displays_confirmation(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("delete_account"))
        self.assertTemplateUsed(response, "la_ratatouille_app/account_confirm_delete.html")
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_delete_account_post_removes_user_profile_and_session(self):
        Profile.objects.create(user=self.user)
        self.client.force_login(self.user)
        response = self.client.post(reverse("delete_account"))
        self.assertRedirects(response, reverse("index"))
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(Profile.objects.filter(user_id=self.user.pk).exists())
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_edit_profile_requires_login(self):
        url = reverse("edit_profile")
        self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")

    def test_edit_profile_get_displays_current_details(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("edit_profile"))
        self.assertTemplateUsed(response, "la_ratatouille_app/edit_profile.html")
        form = response.context["form"]
        self.assertEqual(form.initial["username"], self.user.username)
        self.assertEqual(form.initial["email"], self.user.email)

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

    def test_edit_profile_rejects_invalid_email_without_saving(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("edit_profile"), {
            "username": "updatedcook", "email": "invalid-email",
        })
        self.assertFormError(response.context["form"], "email", "Enter a valid email address.")
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "homecook")
        self.assertEqual(self.user.email, "cook@example.com")

    def test_edit_profile_uploads_and_replaces_photo(self):
        self.client.force_login(self.user)
        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            first = self.upload_photo("red")
            self.assertRedirects(first, reverse("profile"))
            original = Profile.objects.get(user=self.user).photo
            self.assertTrue(original.storage.exists(original.name))

            with self.captureOnCommitCallbacks(execute=True):
                replacement = self.upload_photo("green")
            self.assertRedirects(replacement, reverse("profile"))
            current = Profile.objects.get(user=self.user).photo
            self.assertNotEqual(original.name, current.name)
            self.assertFalse(original.storage.exists(original.name))
            self.assertTrue(current.storage.exists(current.name))
            self.assertContains(self.client.get(reverse("profile")), current.url)

    def upload_photo(self, color):
        with BytesIO() as data:
            Image.new("RGB", (2, 2), color).save(data, format="PNG")
            photo = SimpleUploadedFile("avatar.png", data.getvalue(), content_type="image/png")
        return self.client.post(reverse("edit_profile"), {
            "username": self.user.username, "email": self.user.email, "photo": photo,
        })

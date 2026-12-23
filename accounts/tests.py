from django.contrib.auth.models import User
from django.contrib.staticfiles.finders import find
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Appearance, DEFAULT_COLORS


class AccountTests(TestCase):
    def setUp(self):
        self.url = reverse("appearance-settings")
        self.colors = {**DEFAULT_COLORS, "accent": "#36aa99"}

    def test_guest_and_asset(self):
        self.assertTrue(find("js/appearance.js"))
        self.assertContains(self.client.get(self.url), "js/appearance.js")
        self.assertRedirects(self.client.post(self.url, self.colors), self.url)
        self.assertEqual(self.client.session["guest_colors"], self.colors)
        self.assertEqual(Appearance.objects.count(), 0)
        self.assertContains(self.client.get("/"), "#36aa99")

    def test_user_theme_and_reset(self):
        user = User.objects.create_user(username="tester")
        self.client.force_login(user)
        self.client.post(self.url, self.colors)
        self.client.logout()
        self.assertNotContains(self.client.get("/"), "#36aa99")
        self.client.force_login(user)
        self.assertContains(self.client.get("/games/"), "#36aa99")
        self.client.post(self.url, {"action": "reset"})
        self.assertEqual(Appearance.objects.get(user=user).palette(), DEFAULT_COLORS)

    def test_invalid_theme_rejected_by_form_and_database(self):
        user = User.objects.create(username="tester")
        self.client.force_login(user)
        self.client.post(self.url, {**self.colors, "text": "invalid"})
        self.assertFalse(Appearance.objects.exists())
        with self.assertRaises(IntegrityError), transaction.atomic():
            Appearance.objects.create(user=user, accent="x")

    def test_signup(self):
        password = "Sаmple!99-value"
        response = self.client.post(reverse("signup"),
                                    {"username": "student", "password1": password, "password2": password})
        self.assertRedirects(response, reverse("game-catalog"))
        self.assertFalse(User.objects.get().is_staff)
        self.assertEqual(self.client.get(reverse("my-library")).status_code, 200)

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from games.models import Game, Platform
from .models import UserGame


class LibraryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="one")
        self.other = User.objects.create(username="two")
        self.game = Game.objects.create(title="Orbit")
        self.platform = Platform.objects.create(name="Steam")
        self.row = UserGame.objects.create(game=self.game, user=self.user, platform=self.platform)
        self.edit = reverse("edit-game", args=[self.row.pk])
        self.client.force_login(self.user)

    def test_edit_filter_and_remove(self):
        self.client.post(self.edit, {"status": "playing", "notes": "private", "favorite": "on"})
        self.assertContains(self.client.get("/library/?status=favorite"), "Orbit")
        self.client.post("/library/", {"user_game_id": self.row.pk, "status": "completed"})
        response = self.client.get("/library/?status=completed", HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(response.json()["statistics"]["percent"], 100)
        self.row.refresh_from_db()
        self.assertEqual(self.row.notes, "private")
        self.client.post(self.edit, {"action": "remove"})
        self.assertFalse(UserGame.objects.exists())
        self.assertTrue(Game.objects.exists())

    def test_duplicate_add_and_database_constraints(self):
        self.client.post(reverse("add-game", args=[self.game.pk]), {"platform": self.platform.pk})
        self.assertEqual(UserGame.objects.count(), 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            UserGame.objects.create(game=self.game, user=self.user, platform=self.platform)
        with self.assertRaises(IntegrityError), transaction.atomic():
            UserGame.objects.update(status="unknown")
        with self.assertRaises(ProtectedError):
            self.platform.delete()

    def test_user_isolation(self):
        self.row.notes = "private-note"
        self.row.save()
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get("/library/"), "Orbit")
        self.assertNotContains(self.client.get(reverse("game-detail", args=[self.game.pk])), "private-note")
        self.assertEqual(self.client.post(self.edit, {"action": "remove"}).status_code, 404)
        response = self.client.post("/library/", {"user_game_id": self.row.pk, "status": "playing"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(UserGame.objects.get().status, "planned")

    def test_library_access(self):
        self.client.logout()
        response = self.client.get("/library/")
        self.assertRedirects(response, "/accounts/login/?next=/library/")

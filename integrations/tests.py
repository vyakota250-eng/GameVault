from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase

from games.models import Game
from library.models import UserGame
from .models import ConnectedAccount
from .services.steam import sync_steam_library


class SteamTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="player")

    @patch("integrations.services.steam.get_owned_games")
    @patch("integrations.services.steam.enrich_steam_game")
    def test_repeated_sync_keeps_progress(self, enrich, fetch):
        fetch.return_value = [{"appid": 42, "name": "Orbit"}]
        self.assertEqual(sync_steam_library(self.user, "123")["imported"], 1)
        UserGame.objects.update(status="playing", favorite=True, notes="test")
        self.assertEqual(sync_steam_library(self.user, "123")["imported"], 0)
        self.assertEqual(Game.objects.count(), 1)
        enrich.assert_called_once()
        self.assertTrue(UserGame.objects.get().favorite)
        self.assertEqual(UserGame.objects.get().status, "playing")

    @patch("integrations.services.steam.get_owned_games")
    def test_invalid_import_rolls_back(self, fetch):
        fetch.return_value = [{"appid": 42, "name": "Orbit"}, {"name": "Incomplete"}]
        with self.assertRaises(KeyError):
            sync_steam_library(self.user, "123")
        self.assertFalse(ConnectedAccount.objects.exists())
        self.assertFalse(UserGame.objects.exists())

    def test_unmatched_callback(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/integrations/steam/callback/?state=bad").status_code, 400)
        self.assertFalse(ConnectedAccount.objects.exists())

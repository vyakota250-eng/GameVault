from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import Game, Genre, Review


class GameTests(TestCase):
    def setUp(self):
        self.game = Game.objects.create(title="Космос")
        self.user = User.objects.create_user(username="player")
        self.url = reverse("review", args=[self.game.pk])

    def test_filters_and_pagination(self):
        genre = Genre.objects.create(name="Adventure")
        self.game.genres.add(genre)
        Game.objects.bulk_create(Game(title=f"Other{i}") for i in range(20))
        page = self.client.get("/games/", {"search": "косМ", "genres": [genre.pk, "bad"]})
        self.assertEqual(page.context["page"].paginator.count, 1)
        self.assertContains(page, self.game.title)
        self.assertEqual(len(self.client.get("/games/?page=2").context["page"]), 5)

    def test_review_crud(self):
        self.client.force_login(self.user)
        self.client.post(self.url, {"rating": "15"})
        self.assertFalse(Review.objects.exists())
        self.client.post(self.url, {"rating": "5", "text": "First"})
        self.client.post(self.url, {"rating": "9", "text": "New"})
        self.assertEqual(Review.objects.get().rating, 9)
        self.client.post(self.url, {"action": "delete"})
        self.assertFalse(Review.objects.exists())

    def test_review_constraints_and_history(self):
        for rating in [0, 11]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Review.objects.create(user=self.user, game=self.game, rating=rating)
        Review.objects.create(user=self.user, game=self.game, rating=8)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(user=self.user, game=self.game, rating=8)
        with self.assertRaises(ProtectedError):
            self.game.delete()
        with self.assertRaises(ProtectedError):
            self.user.delete()

    def test_public_views_and_anonymous_access(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/games/").status_code, 200)
        self.assertEqual(self.client.get(self.url).status_code, 302)

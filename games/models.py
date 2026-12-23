
from django.conf import settings
from django.db import models


class Genre(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Platform(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Game(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    release_date = models.DateField(null=True, blank=True)
    cover_url = models.URLField(blank=True)

    genres = models.ManyToManyField(
        Genre,
        related_name="games"
    )

    def __str__(self):
        return self.title


class Review(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reviews"
    )

    game = models.ForeignKey(
        "Game",
        on_delete=models.PROTECT,
        related_name="reviews"
    )

    rating = models.PositiveSmallIntegerField()
    text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) &
                          models.Q(rating__lte=10),
                name="review_rating_range"
            ),
            models.UniqueConstraint(
                fields=["user", "game"],
                name="unique_user_game_review"
            )
        ]

        indexes = [
            models.Index(
                fields=["game", "-created_at"],
                name="game_review_date_idx"
            ),
            models.Index(
                fields=["game", "-rating"],
                name="game_review_rating_idx"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.game}: {self.rating}/10"

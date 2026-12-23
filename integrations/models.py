
from django.db import models
from django.db.models import F, Q
from django.conf import settings


class ConnectedAccount(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="connected_accounts"
    )

    platform = models.ForeignKey(
        "games.Platform",
        on_delete=models.PROTECT,
        related_name="connected_accounts"
    )

    external_user_id = models.CharField(max_length=100)

    display_name = models.CharField(max_length=150)

    profile_url = models.URLField(blank=True)

    is_active = models.BooleanField(default=True)

    connected_at = models.DateTimeField(auto_now_add=True)

    last_synced_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "platform"],
                name="unique_user_platform_account"
            ),
            models.UniqueConstraint(
                fields=["platform", "external_user_id"],
                name="unique_external_platform_account"
            )
        ]

        ordering = ["-connected_at"]

    def __str__(self):
        return f"{self.user} - {self.platform}: {self.display_name}"


class ExternalGame(models.Model):

    game = models.ForeignKey(
        "games.Game",
        on_delete=models.PROTECT,
        related_name="external_ids"
    )

    platform = models.ForeignKey(
        "games.Platform",
        on_delete=models.PROTECT,
        related_name="external_games"
    )

    external_game_id = models.CharField(max_length=100)

    external_url = models.URLField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["platform", "external_game_id"],
                name="unique_external_game_id"
            )
        ]

    def __str__(self):
        return f"{self.game} ({self.platform})"


class ExternalReviewStats(models.Model):

    external_game = models.OneToOneField(
        ExternalGame,
        on_delete=models.PROTECT,
        related_name="review_stats"
    )

    positive_reviews = models.PositiveBigIntegerField(default=0)

    negative_reviews = models.PositiveBigIntegerField(default=0)

    total_reviews = models.PositiveBigIntegerField(default=0)

    platform_rating = models.CharField(
        max_length=100,
        blank=True
    )

    fetched_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    total_reviews__gte=(
                        F("positive_reviews") + F("negative_reviews")
                    )
                ),
                name="external_reviews_total_valid"
            )
        ]

        indexes = [
            models.Index(
                fields=["-fetched_at"],
                name="external_review_date_idx"
            )
        ]

    @property
    def community_score(self):
        if self.total_reviews == 0:
            return None

        return round(
            self.positive_reviews / self.total_reviews * 10,
            1
        )

    def __str__(self):
        return (
            f"{self.external_game.game} - "
            f"{self.external_game.platform} "
            f"({self.community_score}/10)"
        )

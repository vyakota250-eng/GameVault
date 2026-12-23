from django.db import models
from django.conf import settings


class UserGame(models.Model):

    STATUS_CHOICES = [
        ("planned", "В планах"),
        ("playing", "Прохожу"),
        ("completed", "Пройдена"),
        ("dropped", "Заброшена"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="library_games"
    )

    game = models.ForeignKey(
        "games.Game",
        on_delete=models.PROTECT,
        related_name="user_libraries"
    )

    platform = models.ForeignKey(
        "games.Platform",
        on_delete=models.PROTECT,
        related_name="user_games"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="planned"
    )

    added_at = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(blank=True)
    favorite = models.BooleanField("В избранном", default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "game", "platform"],
                name="unique_user_game_platform"
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[
                        "planned",
                        "playing",
                        "completed",
                        "dropped"
                    ]
                ),
                name="valid_game_status"
            )
        ]

        indexes = [
            models.Index(fields=["user", "favorite", "-added_at"], name="user_fav_date_idx"),
            models.Index(
                fields=["user", "status"],
                name="user_status_idx"
            ),
            models.Index(
                fields=["user", "added_at"],
                name="user_added_idx"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.game}"
from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import ConnectedAccount, ExternalGame, ExternalReviewStats

@admin.register(ExternalReviewStats)
class StatsAdmin(ModelAdmin):
    list_display = ("external_game", "positive_reviews", "negative_reviews", "total_reviews", "fetched_at")
    search_fields = ("external_game__game__title",)
    list_select_related = ("external_game__game", "external_game__platform")


@admin.register(ConnectedAccount)
class ConnectedAccountAdmin(ModelAdmin):
    list_display = (
        "user",
        "platform",
        "display_name",
        "is_active",
        "connected_at"
    )

    search_fields = (
        "user__username",
        "display_name",
        "external_user_id"
    )

    list_filter = ("platform", "is_active", "connected_at")
    ordering = ("-connected_at",)


@admin.register(ExternalGame)
class ExternalGameAdmin(ModelAdmin):
    list_display = (
        "game",
        "platform",
        "external_game_id"
    )

    search_fields = (
        "game__title",
        "external_game_id"
    )

    list_filter = ("platform",)
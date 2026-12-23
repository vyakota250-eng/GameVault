from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Genre, Platform, Game, Review


@admin.register(Genre)
class GenreAdmin(ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Platform)
class PlatformAdmin(ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Game)
class GameAdmin(ModelAdmin):
    list_display = ("title", "release_date")
    search_fields = ("title", "description")
    list_filter = ("genres",)
    filter_horizontal = ("genres",)
    ordering = ("title",)


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    list_display = ("game", "user", "rating", "created_at")
    search_fields = ("game__title", "user__username", "text")
    list_filter = ("rating", "created_at")
    ordering = ("-created_at",)

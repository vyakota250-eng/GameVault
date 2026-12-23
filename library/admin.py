from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import UserGame


@admin.register(UserGame)
class UserGameAdmin(ModelAdmin):
    list_display = ("user", "game", "platform", "status", "favorite", "added_at")
    search_fields = ("user__username", "game__title")
    list_filter = ("status", "favorite", "platform", "added_at")
    ordering = ("-added_at",)

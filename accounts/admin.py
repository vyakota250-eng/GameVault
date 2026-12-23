from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Appearance


@admin.register(Appearance)
class AppearanceAdmin(ModelAdmin):
    list_display = ("user", "accent", "background", "panel", "border", "text")
    search_fields = ("user__username",)

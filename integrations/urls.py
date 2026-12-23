
from django.urls import path
from . import views


urlpatterns = [
    path(
        "accounts/",
        views.connected_accounts,
        name="connected-accounts"
    ),
    path(
        "steam/connect/",
        views.connect_steam,
        name="steam-connect"
    ),
    path(
        "steam/callback/",
        views.steam_callback,
        name="steam-callback"
    ),
    path(
        "steam/sync/",
        views.sync_steam,
        name="steam-sync"
    ),
]

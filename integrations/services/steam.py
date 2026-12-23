
import logging

import requests

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from games.models import Game, Platform
from library.models import UserGame
from integrations.models import ConnectedAccount, ExternalGame
from integrations.services.steam_metadata import enrich_steam_game

logger = logging.getLogger("gamevault")


STEAM_API_URL = (
    "https://api.steampowered.com/"
    "IPlayerService/GetOwnedGames/v1/"
)


def get_owned_games(steam_id):
    api_key = settings.STEAM_API_KEY

    if not api_key:
        raise ValueError("Steam API Key не найден")

    params = {
        "key": api_key,
        "steamid": steam_id,
        "include_appinfo": 1,
        "include_played_free_games": 1,
    }

    response = requests.get(
        STEAM_API_URL,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    result = data.get("response", {})
    if "games" not in result and result.get("game_count") != 0:
        raise ValueError("Библиотека недоступна")
    return result.get("games", [])


def sync_steam_library(user, steam_id):
    games = get_owned_games(steam_id)

    result, missing = import_games(user, steam_id, games)
    # Large imports should not block an HTTP request for many minutes.
    if len(missing) <= 3:
        for external in missing:
            try:
                enrich_steam_game(external)
            except (requests.RequestException, ValueError, KeyError, TypeError):
                logger.warning("Steam metadata unavailable for game %s", external.game_id)
    else:
        logger.info("For new Steam descriptions run manage.py enrich_steam_games")
    return result


@transaction.atomic
def import_games(user, steam_id, games):
    platform, _ = Platform.objects.get_or_create(
        name="Steam"
    )

    ConnectedAccount.objects.update_or_create(
        user=user,
        platform=platform,
        defaults={
            "external_user_id": steam_id,
            "display_name": steam_id,
            "profile_url": (
                f"https://steamcommunity.com/profiles/{steam_id}/"
            ),
            "is_active": True,
            "last_synced_at": timezone.now(),
        }
    )

    imported = 0
    missing = []

    for steam_game in games:
        app_id = str(steam_game["appid"])
        title = steam_game.get("name")

        if not title:
            continue

        with transaction.atomic():
            external_game, created = ExternalGame.objects.get_or_create(
                platform=platform,
                external_game_id=app_id,
                defaults={
                    "game": lambda: Game.objects.create(title=title),
                    "external_url": (
                        f"https://store.steampowered.com/app/{app_id}/"
                    ),
                }
            )

            if created:
                missing.append(external_game)

            _, user_game_created = UserGame.objects.get_or_create(
                user=user,
                game=external_game.game,
                platform=platform
            )

            if user_game_created:
                imported += 1

    return {"received": len(games), "imported": imported}, missing


import time
from datetime import datetime

import requests
from django.utils.html import strip_tags
from django.utils.dateparse import parse_date

from games.models import Genre
from integrations.models import ExternalGame


STEAM_DETAILS_URL = "https://store.steampowered.com/api/appdetails/"


def parse_release_date(value):
    if not value:
        return None

    parsed = parse_date(value)

    if parsed:
        return parsed

    formats = [
        "%d %b, %Y",
        "%b %d, %Y",
        "%d %B, %Y",
        "%B %d, %Y",
    ]

    for date_format in formats:
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue

    return None


def enrich_steam_game(external_game):
    app_id = external_game.external_game_id

    response = requests.get(
        STEAM_DETAILS_URL,
        params={
            "appids": app_id,
            "l": "english",
        },
        timeout=20
    )

    response.raise_for_status()

    result = response.json().get(str(app_id), {})

    if not result.get("success"):
        return False

    data = result.get("data", {})

    if not data:
        return False

    game = external_game.game
    changed_fields = []

    description_html = (
        data.get("about_the_game")
        or data.get("short_description")
        or ""
    )

    description = strip_tags(description_html).strip()

    if description and not game.description:
        game.description = description
        changed_fields.append("description")

    release_info = data.get("release_date", {})
    release_date = parse_release_date(
        release_info.get("date", "")
    )

    if release_date and not game.release_date:
        game.release_date = release_date
        changed_fields.append("release_date")

    cover_url = data.get("header_image", "")

    if cover_url and not game.cover_url:
        game.cover_url = cover_url
        changed_fields.append("cover_url")

    if changed_fields:
        game.save(update_fields=changed_fields)

    for genre_data in data.get("genres", []):
        genre_name = genre_data.get("description", "").strip()

        if genre_name:
            genre, _ = Genre.objects.get_or_create(
                name=genre_name
            )
            game.genres.add(genre)

    return True


def enrich_all_steam_games():
    external_games = (
        ExternalGame.objects
        .filter(platform__name="Steam")
        .select_related("game", "platform")
        .order_by("id")
    )

    total = external_games.count()
    successful = 0
    failed = 0
    failed_games = []

    for index, external_game in enumerate(external_games, start=1):
        print(
            f"[{index}/{total}] "
            f"{external_game.game.title} "
            f"(App ID: {external_game.external_game_id})"
        )

        try:
            result = enrich_steam_game(external_game)

            if result:
                successful += 1
                print("  Данные получены")
            else:
                failed += 1
                failed_games.append(external_game)
                print("  Данные недоступны")

        except requests.RequestException as error:
            failed += 1
            failed_games.append(external_game)
            print(f"  Ошибка запроса: {error}")

        except (ValueError, KeyError, TypeError) as error:
            failed += 1
            failed_games.append(external_game)
            print(f"  Ошибка обработки данных: {error}")

        if index < total:
            time.sleep(2)

    print("\n========== ИТОГ ==========")
    print(f"Всего игр: {total}")
    print(f"Успешно: {successful}")
    print(f"Проблемных: {failed}")

    if failed_games:
        print("\nИгры, которые не удалось обработать:")

        for game in failed_games:
            print(
                f"- {game.game.title} "
                f"(App ID: {game.external_game_id})"
            )

    return {
        "total": total,
        "successful": successful,
        "failed": failed,
    }

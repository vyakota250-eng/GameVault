
import json
import requests

from django.utils import timezone

from integrations.models import (
    ExternalGame,
    ExternalReviewStats,
)


STEAM_REVIEWS_API_URL = (
    "https://api.steampowered.com/"
    "IUserReviewsService/GetAppReviews/v1/"
)


def get_steam_review_stats(app_id):
    params = {
        "input_json": json.dumps({
            "appid": int(app_id),
            "filter": 0,
            "languages": ["all"],
            "review_type": 0,
            "day_range": 0,
            "num_per_page": 1,
        })
    }

    response = requests.get(
        STEAM_REVIEWS_API_URL,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    summary = data.get(
        "response", {}
    ).get("query_summary")

    if not summary:
        raise ValueError(
            f"Steam не вернул статистику для App ID {app_id}"
        )

    positive = summary.get("total_positive")
    negative = summary.get("total_negative")
    total = summary.get("total_reviews")

    if not all(
        isinstance(value, int) and value >= 0
        for value in (positive, negative, total)
    ):
        raise ValueError(
            f"Некорректные данные Steam для App ID {app_id}"
        )

    if total < positive + negative:
        raise ValueError(
            f"Количество обзоров не совпадает для App ID {app_id}"
        )

    return {
        "positive_reviews": positive,
        "negative_reviews": negative,
        "total_reviews": total,
        "platform_rating": summary.get(
            "review_score_desc", ""
        ),
    }


def sync_steam_review_stats(external_game):
    if external_game.platform.name != "Steam":
        raise ValueError("Игра не относится к Steam")

    stats = get_steam_review_stats(
        external_game.external_game_id
    )

    review_stats, created = (
        ExternalReviewStats.objects.update_or_create(
            external_game=external_game,
            defaults={
                **stats,
                "fetched_at": timezone.now(),
            }
        )
    )

    return review_stats


def sync_all_steam_review_stats():
    steam_games = ExternalGame.objects.filter(
        platform__name="Steam"
    ).select_related(
        "game",
        "platform"
    )

    successful = 0
    failed = []

    for index, external_game in enumerate(steam_games):
        try:
            stats = sync_steam_review_stats(external_game)

            successful += 1

            print(
                f"[Steam Reviews] {external_game.game.title}: "
                f"{stats.community_score}/10 "
                f"({stats.total_reviews} обзоров)"
            )

        except (
            requests.RequestException,
            ValueError,
            KeyError,
            TypeError,
        ) as error:
            failed.append(external_game.game.title)

            print(
                f"[Steam Reviews] Ошибка "
                f"{external_game.game.title}: {error}"
            )

    print(
        f"[Steam Reviews] Завершено. "
        f"Успешно: {successful}, "
        f"ошибок: {len(failed)}"
    )

    return {
        "successful": successful,
        "failed": failed,
    }

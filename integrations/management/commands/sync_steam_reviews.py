
import time

import requests

from django.core.management.base import (
    BaseCommand,
    CommandError,
)

from integrations.models import ExternalGame
from integrations.services.steam_reviews import (
    sync_steam_review_stats,
)


class Command(BaseCommand):
    help = "Синхронизация статистики обзоров Steam"

    def add_arguments(self, parser):
        parser.add_argument(
            "--game-id",
            type=str,
            help="Синхронизировать одну игру по Steam App ID"
        )

    def handle(self, *args, **options):
        game_id = options["game_id"]

        games = ExternalGame.objects.filter(
            platform__name="Steam"
        ).select_related(
            "game",
            "platform"
        )

        if game_id:
            games = games.filter(
                external_game_id=game_id
            )

            if not games.exists():
                raise CommandError(
                    f"Игра с Steam App ID {game_id} не найдена"
                )

        total = games.count()
        successful = 0
        failed = 0

        self.stdout.write(
            f"Найдено игр для синхронизации: {total}"
        )

        for index, external_game in enumerate(games):
            try:
                stats = sync_steam_review_stats(
                    external_game
                )

                successful += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"[{index + 1}/{total}] "
                        f"{external_game.game.title}: "
                        f"{stats.community_score}/10"
                    )
                )

            except (
                requests.RequestException,
                ValueError,
                KeyError,
                TypeError,
            ) as error:
                failed += 1

                self.stdout.write(
                    self.style.ERROR(
                        f"[{index + 1}/{total}] "
                        f"{external_game.game.title}: {error}"
                    )
                )

            if index < total - 1:
                time.sleep(1)

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Синхронизация завершена. "
                f"Успешно: {successful}, ошибок: {failed}"
            )
        )

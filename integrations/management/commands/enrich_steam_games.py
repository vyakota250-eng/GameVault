
from django.core.management.base import BaseCommand

from integrations.services.steam_metadata import (
    enrich_all_steam_games,
)


class Command(BaseCommand):
    help = "Получает описания, жанры, даты выхода и обложки Steam-игр"

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.WARNING(
                "Начинаем получение информации об играх Steam..."
            )
        )

        result = enrich_all_steam_games()

        self.stdout.write("")

        self.stdout.write(
            self.style.SUCCESS(
                f"Всего игр: {result['total']}"
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Успешно обработано: {result['successful']}"
            )
        )

        self.stdout.write(
            self.style.ERROR(
                f"Ошибок или отсутствующих данных: {result['failed']}"
            )
        )

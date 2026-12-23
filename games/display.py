from html import unescape

from django.conf import settings
from django.templatetags.static import static

from library.models import UserGame
from .models import Game


FEATURED = {
    "275850": "Исследуй далёкие планеты, строй базы и отправляйся к центру галактики в одиночку или с друзьями.",
    "1091500": "Примерь роль наёмника Ви и раскрой секрет бессмертия в неоновых кварталах Найт-Сити.",
    "1293830": "Собери гараж мечты и пронесись по дорогам Великобритании сквозь четыре сезона.",
    "1237970": "Стань пилотом и отправляйся в бой вместе с боевым титаном БТ на далёкой планете Тайфон.",
    "412020": "Отправляйся на восток в поисках нового дома вместе с экипажем паровоза «Аврора».",
    "239140": "Освой паркур на крышах Харрана и найди убежище до заката, когда охотники выходят на улицы.",
}
GENRES = {
    "Action": "Экшен", "Adventure": "Приключения", "Survival": "Выживание",
    "Horror": "Хоррор", "Shooter": "Шутер", "Strategy": "Стратегия",
    "Indie": "Инди", "Simulation": "Симулятор", "Racing": "Гонки",
    "Casual": "Казуальные", "Free To Play": "Бесплатные", "Sports": "Спорт",
    "Massively Multiplayer": "ММО", "Early Access": "Ранний доступ",
    "Animation & Modeling": "3D и анимация", "Audio Production": "Звук",
    "Utilities": "Утилиты", "Education": "Обучение", "Photo Editing": "Обработка фото",
    "Design & Illustration": "Дизайн", "Software Training": "Тренажёры",
    "Violent": "Насилие", "Gore": "Жестокость",
}


def catalogue():
    return Game.objects.prefetch_related("genres", "external_ids__platform",
                                         "external_ids__review_stats")


def decorate(games, user=None):
    games = list(games)
    owned = set()
    if user and user.is_authenticated:
        owned = set(UserGame.objects.filter(user=user, game_id__in=[g.pk for g in games])
                    .values_list("game_id", flat=True))
    for game in games:
        game.owned = game.pk in owned
        game.labels = [GENRES.get(g.name, g.name) for g in game.genres.all()]
        game.platform_stats = []
        game.total = game.positive = game.negative = 0
        game.steam_id = None
        for external in game.external_ids.all():
            if external.platform.name == "Steam" and external.external_game_id.isdecimal():
                game.steam_id = external.external_game_id
            stats = getattr(external, "review_stats", None)
            if stats and stats.total_reviews:
                game.platform_stats.append((external.platform.name, stats))
                game.total += stats.total_reviews
                game.positive += stats.positive_reviews
                game.negative += stats.negative_reviews
        game.score = round(10 * game.positive / game.total, 1) if game.total else None
        game.percent = round(100 * game.positive / game.total) if game.total else None
        game.summary = FEATURED.get(game.steam_id, "")
        game.description = unescape(game.description).strip()
        game.art = game.cover_url
        game.hero = None
        if game.steam_id:
            art = f"art/{game.steam_id}.jpg"
            if (settings.BASE_DIR / "static" / art).is_file():
                game.art = static(art)
            elif not game.art and game.description:
                game.art = f"https://cdn.akamai.steamstatic.com/steam/apps/{game.steam_id}/header.jpg"
            if game.steam_id in FEATURED and (settings.BASE_DIR / "static" / f"art/{game.steam_id}-hero.jpg").is_file():
                game.hero = static(f"art/{game.steam_id}-hero.jpg")
    return games


def popular(game):
    return -game.total, game.title.casefold()

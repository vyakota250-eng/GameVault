from django.shortcuts import render

from games.display import FEATURED, catalogue, decorate, popular
from library.models import UserGame


def home(request):
    games = decorate(catalogue(), request.user)
    by_app = {game.steam_id: game for game in games}
    featured = [by_app[key] for key in FEATURED if key in by_app]
    popular_games = sorted((g for g in games if g.total), key=popular)
    playing = []
    if request.user.is_authenticated:
        ids = set(UserGame.objects.filter(user=request.user, status="playing").values_list("game_id", flat=True))
        playing = [g for g in games if g.pk in ids][:4]
    ranked = sorted((g for g in games if g.total and g not in popular_games[:4]),
                    key=lambda g: (-g.score, -g.total))
    return render(request, "home.html", {
        "featured": featured or games[:1], "popular": popular_games[:4] or games[:4],
        "playing": playing, "ranked": ranked[:4],
    })

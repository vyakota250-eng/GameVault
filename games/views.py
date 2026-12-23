from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from library.models import UserGame
from .display import GENRES, catalogue, decorate, popular
from .models import Game, Genre, Platform, Review


def catalog(request):
    query = request.GET.get("search", "").strip()[:200]
    sort = request.GET.get("sort", "popular")
    genres = sorted(((str(g.id), GENRES.get(g.name, g.name)) for g in Genre.objects.all()),
                    key=lambda option: option[1])
    selected = [k for k, _ in genres if k in request.GET.getlist("genres")]
    games = catalogue()
    if selected:
        games = games.filter(genres__in=selected).distinct()
    # SQLite's default LIKE is case sensitive for Cyrillic.
    if query:
        games = [g for g in games if query.casefold() in g.title.casefold()]
    games = decorate(games, request.user)
    options = {
        "popular": ("По популярности", popular),
        "title_asc": ("По алфавиту", lambda g: g.title.casefold()),
        "score_desc": ("Сначала лучшие", lambda g: (g.score is None, -(g.score or 0), -g.total)),
        "score_asc": ("Сначала низкие оценки", lambda g: (g.score is None, g.score, -g.total)),
        "new": ("Сначала новые", lambda g: (g.release_date is not None, g.release_date)),
    }
    if sort not in options:
        sort = "popular"
    games.sort(key=options[sort][1], reverse=sort == "new")
    page = Paginator(games, 16).get_page(request.GET.get("page"))
    return render(request, "games/catalog.html", {
        "page": page, "search_query": query, "genres": genres, "selected": selected,
        "sort": sort, "sort_options": [(key, option[0]) for key, option in options.items()],
    })


class ReviewForm(forms.Form):
    rating = forms.IntegerField(min_value=1, max_value=10)
    text = forms.CharField(max_length=3000, required=False)


def game_detail(request, game_id, form=None):
    game = get_object_or_404(catalogue(), pk=game_id)
    decorate([game], request.user)
    reviews = game.reviews.select_related("user").order_by("-created_at")
    copies = []
    own = None
    if request.user.is_authenticated:
        copies = list(game.user_libraries.filter(user=request.user).select_related("platform"))
        own = reviews.filter(user=request.user).first()
    platforms = Platform.objects.exclude(pk__in=[row.platform_id for row in copies]).order_by("id")
    if form is None:
        form = ReviewForm(initial={"rating": own.rating, "text": own.text} if own else {})
    return render(request, "games/detail.html", {
        "game": game, "copies": copies, "platforms": platforms,
        "status_choices": UserGame.STATUS_CHOICES, "own": own, "form": form,
        "reviews": reviews, "mean": reviews.aggregate(mean=Avg("rating"))["mean"],
        "scores": range(1, 11),
    })


@login_required
@require_POST
def review(request, game_id):
    game = get_object_or_404(Game, pk=game_id)
    if request.POST.get("action") == "delete":
        Review.objects.filter(user=request.user, game=game).delete()
        messages.success(request, "Отзыв удалён")
    else:
        form = ReviewForm(request.POST)
        if not form.is_valid():
            return game_detail(request, game_id, form)
        Review.objects.update_or_create(user=request.user, game=game, defaults=form.cleaned_data)
        messages.success(request, "Оценка сохранена")
    return redirect("game-detail", game_id=game_id)

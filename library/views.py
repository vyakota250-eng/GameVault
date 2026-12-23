from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q, prefetch_related_objects
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from games.display import decorate
from games.models import Game, Platform
from .models import UserGame


STATUSES = dict(UserGame.STATUS_CHOICES)


def valid_id(value):
    return value and value.isascii() and value.isdecimal() and len(value) < 19


@login_required
@require_POST
def add(request, game_id):
    game = get_object_or_404(Game, pk=game_id)
    platform_id = request.POST.get("platform")
    status = request.POST.get("status", "planned")
    if status not in STATUSES:
        return HttpResponseBadRequest("Неизвестный статус")
    if platform_id is not None:
        if not valid_id(platform_id):
            return HttpResponseBadRequest("Неизвестная платформа")
        platform = get_object_or_404(Platform, pk=platform_id)
    else:
        platform = Platform.objects.filter(external_games__game=game).order_by("id").first()
        if not platform:
            platform, _ = Platform.objects.get_or_create(name="Other")
    _, created = UserGame.objects.get_or_create(user=request.user, game=game, platform=platform,
                                               defaults={"status": status})
    messages.success(request, "Игра добавлена в библиотеку" if created else "Игра уже в библиотеке")
    return redirect("game-detail", game_id=game.pk)


@login_required
@require_POST
def edit(request, pk):
    entry = get_object_or_404(UserGame, pk=pk, user=request.user)
    game_id = entry.game_id
    if request.POST.get("action") == "remove":
        entry.delete()
        messages.success(request, "Игра удалена из твоей библиотеки")
    else:
        status = request.POST.get("status")
        notes = request.POST.get("notes", "").strip()
        if status not in STATUSES or len(notes) > 4000:
            return HttpResponseBadRequest("Проверь статус и длину заметки")
        entry.status = status
        entry.notes = notes
        entry.favorite = request.POST.get("favorite") == "on"
        entry.save(update_fields=["notes", "status", "favorite"])
        messages.success(request, "Изменения сохранены")
    return redirect("game-detail", game_id=game_id)


@login_required
def my_library(request):
    ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"
    if request.method == "POST":
        pk = request.POST.get("user_game_id")
        if not valid_id(pk):
            return JsonResponse({"success": False}, status=400)
        item = get_object_or_404(UserGame, pk=pk, user=request.user)
        if request.POST.get("action") == "favorite":
            item.favorite = request.POST.get("value") == "1"
            item.save(update_fields=["favorite"])
        else:
            status = request.POST.get("status")
            if status not in STATUSES:
                return JsonResponse({"success": False, "error": "Недопустимый статус"}, status=400)
            item.status = status
            item.save(update_fields=["status"])
        if ajax:
            return JsonResponse({"success": True, "status": item.status, "label": item.get_status_display()})
        return redirect(request.get_full_path())

    rows = UserGame.objects.filter(user=request.user)
    stats = rows.aggregate(total=Count("pk"), favorite=Count("pk", filter=Q(favorite=True)),
                           **{key: Count("pk", filter=Q(status=key)) for key in STATUSES})
    stats["percent"] = round(stats["completed"] * 100 / stats["total"]) if stats["total"] else 0
    tabs = [("", "Все игры", stats["total"])]
    tabs.extend((k, v, stats[k]) for k, v in STATUSES.items())
    tabs.append(("favorite", "Избранное", stats["favorite"]))
    selected = request.GET.get("status", "")
    if selected == "favorite":
        rows = rows.filter(favorite=True)
    elif selected in STATUSES:
        rows = rows.filter(status=selected)
    else:
        selected = ""
    query = request.GET.get("search", "").strip()[:200]
    rows = rows.select_related("game", "platform").order_by("-added_at", "-pk")
    if query:
        rows = [r for r in rows if query.casefold() in r.game.title.casefold()]
    page = Paginator(rows, 16).get_page(request.GET.get("page"))
    prefetch_related_objects(list(page), "game__genres", "game__external_ids__platform",
                             "game__external_ids__review_stats")
    decorate([r.game for r in page])
    context = {"page": page, "stats": stats, "tabs": tabs, "selected": selected,
               "search_query": query, "status_choices": UserGame.STATUS_CHOICES}
    if ajax:
        html = render_to_string("library/_game_cards.html", context, request=request)
        return JsonResponse({"success": True, "html": html, "count": page.paginator.count,
                             "statistics": stats})
    return render(request, "library/my_library.html", context)

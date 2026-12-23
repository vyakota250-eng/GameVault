from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import PaletteForm, SignUpForm
from .models import Appearance, DEFAULT_COLORS


def theme(request):
    if request.user.is_authenticated:
        saved = getattr(request.user, "appearance", None)
        colors = saved.palette() if saved else None
    else:
        colors = request.session.get("guest_colors")
    return {"theme_config": {"defaults": DEFAULT_COLORS, "saved": colors,
                             "guest": not request.user.is_authenticated}}


@require_http_methods(["GET", "POST"])
def appearance(request):
    form = PaletteForm(request.POST if request.method == "POST" else None,
                       initial=theme(request)["theme_config"]["saved"] or DEFAULT_COLORS)
    if request.method == "POST":
        reset = request.POST.get("action") == "reset"
        if reset or form.is_valid():
            colors = DEFAULT_COLORS if reset else form.cleaned_data
            if request.user.is_authenticated:
                Appearance.objects.update_or_create(user=request.user, defaults=colors)
            else:
                request.session["guest_colors"] = colors
            messages.success(request, "Возвращены исходные цвета" if reset else "Цветовая схема сохранена")
            return redirect("appearance-settings")
    return render(request, "games/appearance.html", {"form": form})


def signup(request):
    if request.user.is_authenticated:
        return redirect("my-library")
    form = SignUpForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Аккаунт создан. Выбери первую игру в каталоге.")
        return redirect("game-catalog")
    return render(request, "accounts/auth.html", {"form": form, "signup": True})


import re
import secrets
import requests

from urllib.parse import urlencode

from django.contrib import messages
from django.conf import settings
from django.db import IntegrityError
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import ConnectedAccount
from .services.steam import sync_steam_library


STEAM_OPENID_URL = "https://steamcommunity.com/openid/login"


@login_required
def connected_accounts(request):
    accounts = ConnectedAccount.objects.filter(
        user=request.user
    ).select_related("platform")

    return render(
        request,
        "integrations/connected_accounts.html",
        {"accounts": accounts, "steam_ready": bool(settings.STEAM_API_KEY)}
    )


@login_required
def connect_steam(request):
    if not settings.STEAM_API_KEY:
        messages.error(request, "Для подключения Steam укажи STEAM_API_KEY в .env.")
        return redirect("connected-accounts")
    callback_url = request.build_absolute_uri(reverse("steam-callback"))
    state = secrets.token_urlsafe(32)
    request.session["steam_openid_state"] = state

    return_to = f"{callback_url}?state={state}"

    params = {
        "openid.ns": "http://specs.openid.net/auth/2.0",
        "openid.mode": "checkid_setup",
        "openid.return_to": return_to,
        "openid.realm": (
            f"{request.scheme}://{request.get_host()}/"
        ),
        "openid.identity": (
            "http://specs.openid.net/auth/2.0/identifier_select"
        ),
        "openid.claimed_id": (
            "http://specs.openid.net/auth/2.0/identifier_select"
        ),
    }

    return redirect(
        f"{STEAM_OPENID_URL}?{urlencode(params)}"
    )


@login_required
def steam_callback(request):
    state = request.GET.get("state")
    saved_state = request.session.pop(
        "steam_openid_state", None
    )

    if not state or state != saved_state:
        return HttpResponseBadRequest("Invalid state")

    if request.GET.get("openid.mode") != "id_res":
        return HttpResponseBadRequest(
            "Steam authorization cancelled"
        )

    claimed_id = request.GET.get("openid.claimed_id", "")
    identity = request.GET.get("openid.identity", "")

    match = re.fullmatch(
        r"https?://steamcommunity\.com/openid/id/(\d+)",
        claimed_id
    )

    if not match or identity != claimed_id:
        return HttpResponseBadRequest("Invalid SteamID")

    steam_id = match.group(1)

    callback_url = request.build_absolute_uri(
        reverse("steam-callback")
    )

    expected_return_to = f"{callback_url}?state={state}"

    if request.GET.get("openid.return_to") != expected_return_to:
        return HttpResponseBadRequest("Invalid return URL")

    if request.GET.get("openid.op_endpoint") != STEAM_OPENID_URL:
        return HttpResponseBadRequest("Invalid OpenID endpoint")

    verification_data = request.GET.copy()
    verification_data["openid.mode"] = "check_authentication"

    try:
        response = requests.post(
            STEAM_OPENID_URL,
            data=verification_data,
            timeout=15
        )
        response.raise_for_status()
    except requests.RequestException:
        return HttpResponse(
            "Could not verify Steam account",
            status=502
        )

    if "is_valid:true" not in response.text.lower():
        return HttpResponseBadRequest(
            "Steam identity verification failed"
        )

    try:
        sync_steam_library(request.user, steam_id)
    except (requests.RequestException, ValueError, KeyError, IntegrityError):
        messages.error(request, "Не удалось импортировать библиотеку. Проверь доступ к играм и привязку Steam.")
        return redirect("connected-accounts")

    messages.success(request, "Библиотека Steam подключена")
    return redirect("connected-accounts")


@login_required
@require_POST
def sync_steam(request):
    account = get_object_or_404(
        ConnectedAccount,
        user=request.user,
        platform__name="Steam",
        is_active=True
    )

    try:
        result = sync_steam_library(
            request.user,
            account.external_user_id
        )
    except (requests.RequestException, ValueError, KeyError, IntegrityError):
        messages.error(request, "Не удалось синхронизировать Steam")
        return redirect("connected-accounts")

    messages.success(
        request,
        f"Синхронизация завершена. Получено: {result['received']}, "
        f"добавлено новых игр: {result['imported']}"
    )

    return redirect("connected-accounts")

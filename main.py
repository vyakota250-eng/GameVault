"""Local development and classroom demonstration launcher."""
from pathlib import Path
import os
import sys
import threading
import webbrowser

from django.core.management import call_command
import django


def start():
    base = Path(__file__).resolve().parent
    os.chdir(base)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()
    from games.models import Game

    call_command("migrate", interactive=False)
    if not Game.objects.exists() and (base / "catalog.json").exists():
        call_command("loaddata", "catalog.json")
    if "--check" in sys.argv:
        call_command("check")
        return
    url = "http://127.0.0.1:8000/"
    print(f"GameVault — {url}   |   Ctrl+C для остановки")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.5, webbrowser.open, args=[url]).start()
    call_command("runserver", "127.0.0.1:8000", use_reloader=False)


if __name__ == "__main__":
    start()

"""Запуск Django в памяти вкладки с сохранением данных в IndexedDB."""
import os, sys, json, base64
sys.path.insert(0, os.getcwd())
# Один выделенный worker выполняет запросы строго последовательно.
os.environ.update(DJANGO_ALLOW_ASYNC_UNSAFE="true", DJANGO_SETTINGS_MODULE="config.settings", ALLOWED_HOSTS="testserver")
import django

from django.core.management import call_command
from django.test import Client
from django.core.files.uploadedfile import SimpleUploadedFile
from django.conf import settings
settings.MIDDLEWARE.remove("whitenoise.middleware.WhiteNoiseMiddleware")
settings.DATABASES["default"]["NAME"] = "/store/db.sqlite3"
django.setup()
from pathlib import Path
settings.XML_DIR = Path("/store/xml")
call_command("migrate", interactive=False, verbosity=0)
client = Client(enforce_csrf_checks=True)

def request_page(payload):
    item = json.loads(payload)
    values = item.get("data", {})
    if "file" in item:
        values["file"] = SimpleUploadedFile(item["file"], base64.b64decode(item["content"]))
    if item["method"] == "POST":
        response = client.post(item["path"], values, follow=True)
    else:
        response = client.get(item["path"], follow=True)
    if response.status_code != 200:
        raise ValueError(f"HTTP {response.status_code}")
    if response.streaming:
        return json.dumps({"file": b"".join(response.streaming_content).decode("utf-8")})
    path = response.redirect_chain[-1][0] if response.redirect_chain else item["path"]
    return json.dumps({"html": response.content.decode("utf-8"), "path":path})

"""Однократная локальная подготовка настроек Compose."""
from pathlib import Path
import secrets

text = Path(".env.example").read_text(encoding="utf-8")
for field in ("POSTGRES_PASSWORD", "DJANGO_SECRET_KEY"):
    text = text.replace(field + "=\n", field + "=" + secrets.token_urlsafe(55) + "\n")
with Path(".env").open("x", encoding="utf-8") as file:
    file.write(text)
print("Настройки сохранены в .env")

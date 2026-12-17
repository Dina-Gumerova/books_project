import sqlite3
from contextlib import closing
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from recipes.forms import RecipeForm
from recipes.models import Recipe, title_key


class Command(BaseCommand):
    help = "Перенос рецептов из SQLite работы № 4 без перезаписи существующих"

    def add_arguments(self, parser):
        parser.add_argument("file", type=Path)

    @transaction.atomic
    def handle(self, file, **options):
        if not file.is_file():
            raise CommandError("Файл базы не найден.")
        added = skipped = 0
        try:
            with closing(sqlite3.connect(file.resolve().as_uri() + "?mode=ro", uri=True)) as src:
                src.row_factory = sqlite3.Row
                for row in src.execute("SELECT id, title, minutes, ingredients, steps FROM recipes_recipe"):
                    form = RecipeForm(dict(row))
                    if not form.is_valid():
                        raise CommandError(f"Ошибка в рецепте № {row['id']}. Перенос отменён.")
                    values = form.cleaned_data
                    _, created = Recipe.objects.get_or_create(
                        key=title_key(values["title"]), defaults=values
                    )
                    if created:
                        added += 1
                    else:
                        skipped += 1
        except sqlite3.Error as error:
            raise CommandError(f"Не удалось прочитать базу SQLite. {error}")
        self.stdout.write(f"Перенесено {added}, пропущено {skipped}.")

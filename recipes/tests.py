import tempfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from . import xml_store

DATA = {"title": "Суп", "minutes": 20, "ingredients": "Вода & овощи", "steps": "Сварить"}


class XmlTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.enterContext(self.settings(XML_DIR=self.folder))

    def test_form_roundtrip(self):
        self.assertContains(self.client.get("/"), "Рецептов пока нет")
        self.client.post("/", DATA)
        path, = self.folder.glob("*.xml")
        self.assertEqual(xml_store.parse(path.read_bytes()), DATA)
        self.assertContains(self.client.get("/"), "Вода &amp; овощи")
        download = self.client.get("/files/" + path.name + "/")
        self.assertEqual(b"".join(download.streaming_content), path.read_bytes())

    def test_upload_and_list(self):
        example = b"".join(self.client.get("/example/").streaming_content)
        self.client.post("/", {"action": "upload", "file": SimpleUploadedFile("test.xml", example)})
        xml_store.save(DATA)
        (self.folder / "empty.xml").write_bytes(b"")
        page = self.client.get("/")
        self.assertContains(page, "Сырники")
        self.assertContains(page, "Суп")
        self.assertContains(page, "повреждённых")

    def test_invalid_not_saved(self):
        for name, body in [("a.xml", b"<recipe>"), ("a.xml", b"<item/>"), ("a.txt", b"test")]:
            page = self.client.post("/", {"action": "upload", "file": SimpleUploadedFile(name, body)})
            self.assertTrue(page.context["upload"].errors)
        page = self.client.post("/", dict(DATA, minutes=-1))
        self.assertIn("minutes", page.context["form"].errors)
        self.assertFalse(list(self.folder.iterdir()))


class DatabaseTests(TestCase):
    def test_create_search_edit_delete(self):
        from .models import Recipe
        self.client.post("/?source=db", DATA)
        record = Recipe.objects.get()
        for term in ("сУп", "ОВОЩИ", "варить"):
            self.assertContains(self.client.get("/search/", {"source": "db", "q": term}), "Суп")
        self.assertNotContains(self.client.get("/search/?source=db&q=zzz"), "Суп")
        url = f"/edit/{record.pk}/"
        self.assertContains(self.client.get(url), "Суп")
        self.client.post(url, dict(DATA, minutes=0))
        record.refresh_from_db()
        self.assertEqual(record.minutes, 20)
        self.client.post(url, dict(DATA, title="Борщ"))
        self.assertContains(self.client.get("/?source=db"), "Борщ")
        self.assertEqual(self.client.get(f"/delete/{record.pk}/").status_code, 405)
        self.client.post(f"/delete/{record.pk}/")
        self.assertFalse(Recipe.objects.exists())

    def test_duplicates(self):
        from .models import Recipe
        with tempfile.TemporaryDirectory() as tmp, self.settings(XML_DIR=Path(tmp)):
            for url in ("/", "/?source=db"):
                self.client.post(url, DATA)
                self.assertContains(self.client.post(url, dict(DATA, title="  сУП ")), "уже есть")
            self.assertEqual(Recipe.objects.count(), 1)
            self.assertEqual(len(xml_store.read_all()[0]), 1)


class ImportTests(TestCase):
    def test_import_twice(self):
        import sqlite3
        from contextlib import closing
        from django.core.management import call_command, CommandError
        from .models import Recipe
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "old.sqlite3"
            with closing(sqlite3.connect(file)) as db:
                db.execute("CREATE TABLE recipes_recipe (id, title, minutes, ingredients, steps)")
                db.execute("INSERT INTO recipes_recipe VALUES (1, ?, ?, ?, ?)", tuple(DATA.values()))
                db.execute("INSERT INTO recipes_recipe VALUES (2, 'Ошибка', 0, 'a', 'b')")
                db.commit()
                with self.assertRaises(CommandError):
                    call_command("import_sqlite", str(file))
                self.assertEqual(Recipe.objects.count(), 0)
                db.execute("DELETE FROM recipes_recipe WHERE id = 2")
                db.commit()
            for _ in range(2):
                call_command("import_sqlite", str(file))
            self.assertEqual(Recipe.objects.get().title, DATA["title"])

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

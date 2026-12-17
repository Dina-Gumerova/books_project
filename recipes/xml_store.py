from uuid import uuid4
from xml.etree import ElementTree as ET

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException
from django.conf import settings
from django.core.exceptions import ValidationError

from .forms import RecipeForm

FIELDS = tuple(RecipeForm.base_fields)


def parse(content):
    try:
        root = fromstring(content, forbid_dtd=True)
    except (ET.ParseError, DefusedXmlException, LookupError, ValueError, UnicodeError):
        raise ValidationError("Не удалось прочитать XML. Проверьте формат файла.")
    if (root.tag != "recipe" or root.attrib or (root.text or "").strip()
            or sorted(node.tag for node in root) != sorted(FIELDS)
            or any(len(node) or node.attrib or (node.tail or "").strip() for node in root)):
        raise ValidationError("Структура XML не соответствует образцу.")
    form = RecipeForm({node.tag: node.text or "" for node in root})
    if not form.is_valid():
        raise ValidationError([f"{form.fields[key].label} — {error}"
                               for key, errors in form.errors.items() for error in errors])
    return form.cleaned_data


def save(data):
    root = ET.Element("recipe")
    for field in FIELDS:
        ET.SubElement(root, field).text = str(data[field])
    ET.indent(root)
    folder = settings.XML_DIR
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{uuid4().hex}.xml"
    temp = target.with_suffix(".tmp")
    ET.ElementTree(root).write(temp, encoding="utf-8", xml_declaration=True)
    temp.replace(target)
    return target


def read_all():
    rows, skipped = [], 0
    for path in settings.XML_DIR.glob("*.xml"):
        try:
            if path.stat().st_size > 1024 * 1024:
                raise ValidationError("Слишком большой файл.")
            rows.append(dict(parse(path.read_bytes()), filename=path.name))
        except (ValidationError, OSError):
            skipped += 1
    rows.sort(key=lambda row: row["title"].casefold())
    return rows, skipped

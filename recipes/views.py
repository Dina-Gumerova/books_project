from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from . import xml_store
from .forms import RecipeForm, UploadForm


from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Recipe, title_key

DUPLICATE = "Рецепт с таким названием уже есть."


def source_for(request):
    return "db" if request.GET.get("source") == "db" else "xml"


def home(source):
    return redirect(reverse("index") + "?source=" + source)


def listing(request):
    source = source_for(request)
    q = request.GET.get("q", "").strip()[:150]
    if source == "db":
        rows = Recipe.objects.filter(search_text__contains=q.casefold())
        skipped = 0
    else:
        rows, skipped = xml_store.read_all()
        if q:
            rows = [r for r in rows if any(q.casefold() in r[k].casefold()
                    for k in ("title", "ingredients", "steps"))]
    return {"rows": rows, "skipped": skipped, "source": source, "q": q}


def save_recipe(data, source, instance=None):
    if source == "xml":
        rows, _ = xml_store.read_all()
        if any(title_key(r["title"]) == title_key(data["title"]) for r in rows):
            raise ValidationError(DUPLICATE)
        xml_store.save(data)
        return
    recipe = instance or Recipe()
    for field, value in data.items():
        setattr(recipe, field, value)
    try:
        with transaction.atomic():
            recipe.save()
    except IntegrityError:
        raise ValidationError(DUPLICATE)


@require_http_methods(["GET", "POST"])
def index(request):
    form, upload = RecipeForm(), UploadForm()
    source = source_for(request)
    if request.method == "POST":
        if request.POST.get("action") == "upload":
            upload = UploadForm(request.POST, request.FILES)
            if upload.is_valid():
                try:
                    save_recipe(xml_store.parse(upload.cleaned_data["file"].read()), source)
                except ValidationError as error:
                    upload.add_error("file", error)
                else:
                    messages.success(request, "Файл загружен.")
                    return home(source)
        else:
            form = RecipeForm(request.POST)
            if form.is_valid():
                try:
                    save_recipe(form.cleaned_data, source)
                except ValidationError as error:
                    form.add_error("title", error)
                else:
                    messages.success(request, "Рецепт добавлен.")
                    return home(source)
    return render(request, "index.html", {"form": form, "upload": upload, **listing(request)})


def search(request):
    return render(request, "rows.html", listing(request))


@require_http_methods(["GET", "POST"])
def edit(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    form = RecipeForm(request.POST if request.method == "POST" else None,
                      initial={key: getattr(recipe, key) for key in xml_store.FIELDS})
    if request.method == "POST" and form.is_valid():
        try:
            save_recipe(form.cleaned_data, "db", recipe)
        except ValidationError as error:
            form.add_error("title", error)
        else:
            messages.success(request, "Изменения сохранены.")
            return home("db")
    return render(request, "edit.html", {"form": form})


@require_POST
def delete(request, pk):
    get_object_or_404(Recipe, pk=pk).delete()
    messages.success(request, "Рецепт удалён.")
    return home("db")


def download(request, name=None):
    if name:
        path = settings.XML_DIR / name
        if not name.endswith(".xml") or not path.is_file() or path.resolve().parent != settings.XML_DIR.resolve():
            raise Http404
    else:
        path = settings.BASE_DIR / "examples" / "recipe.xml"
    return FileResponse(path.open("rb"), as_attachment=True, filename=path.name)

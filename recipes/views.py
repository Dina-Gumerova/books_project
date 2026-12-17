from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from . import xml_store
from .forms import RecipeForm, UploadForm


@require_http_methods(["GET", "POST"])
def index(request):
    form, upload = RecipeForm(), UploadForm()
    if request.method == "POST":
        if request.POST.get("action") == "upload":
            upload = UploadForm(request.POST, request.FILES)
            if upload.is_valid():
                try:
                    xml_store.save(xml_store.parse(upload.cleaned_data["file"].read()))
                except ValidationError as error:
                    upload.add_error("file", error)
                else:
                    messages.success(request, "Файл загружен.")
                    return redirect("index")
        else:
            form = RecipeForm(request.POST)
            if form.is_valid():
                xml_store.save(form.cleaned_data)
                messages.success(request, "Рецепт добавлен.")
                return redirect("index")
    rows, skipped = xml_store.read_all()
    return render(request, "index.html", {
        "form": form, "upload": upload, "rows": rows, "skipped": skipped,
    })


def download(request, name=None):
    if name:
        path = settings.XML_DIR / name
        if not name.endswith(".xml") or not path.is_file() or path.resolve().parent != settings.XML_DIR.resolve():
            raise Http404
    else:
        path = settings.BASE_DIR / "examples" / "recipe.xml"
    return FileResponse(path.open("rb"), as_attachment=True, filename=path.name)

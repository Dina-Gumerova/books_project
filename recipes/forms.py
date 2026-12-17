from django import forms
from django.core.exceptions import ValidationError


class RecipeForm(forms.Form):
    title = forms.CharField(label="Название", max_length=120)
    minutes = forms.IntegerField(label="Время, мин", min_value=1, max_value=1440)
    ingredients = forms.CharField(label="Ингредиенты", max_length=2000,
                                  widget=forms.Textarea(attrs={"rows": 2}))
    steps = forms.CharField(label="Приготовление", max_length=5000,
                            widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean(self):
        data = super().clean()
        for name, value in list(data.items()):
            if isinstance(value, str) and any(
                (ord(ch) < 32 and ch not in "\r\n\t") or ch in "\ufffe\uffff" for ch in value
            ):
                self.add_error(name, "Недопустимый символ в тексте.")
        return data


class UploadForm(forms.Form):
    file = forms.FileField(label="Файл XML", widget=forms.FileInput(attrs={
        "accept": ".xml", "class": "form-control",
    }))

    def clean_file(self):
        file = self.cleaned_data["file"]
        if not file.name.lower().endswith(".xml"):
            raise ValidationError("Выберите файл с расширением .xml.")
        if file.size > 1024 * 1024:
            raise ValidationError("Размер файла не должен превышать 1 МБ.")
        return file

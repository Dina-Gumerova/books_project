from django.db import models


def title_key(value):
    return " ".join(value.casefold().split())


class Recipe(models.Model):
    title = models.CharField(max_length=120)
    key = models.CharField(max_length=360, unique=True, editable=False)
    minutes = models.PositiveSmallIntegerField()
    ingredients = models.TextField()
    steps = models.TextField()
    search_text = models.TextField(editable=False)

    class Meta:
        ordering = ["key"]

    def save(self, *args, **kwargs):
        self.key = title_key(self.title)
        self.search_text = "\n".join([self.title, self.ingredients, self.steps]).casefold()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

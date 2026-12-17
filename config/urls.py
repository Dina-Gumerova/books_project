from django.urls import path
from recipes import views

urlpatterns = [
    path("", views.index, name="index"),
    path("example/", views.download, name="example"),
    path("files/<str:name>/", views.download, name="download"),
    path("search/", views.search, name="search"),
    path("edit/<int:pk>/", views.edit, name="edit"),
    path("delete/<int:pk>/", views.delete, name="delete"),
]

from django.urls import path
from recipes import views

urlpatterns = [
    path("", views.index, name="index"),
    path("example/", views.download, name="example"),
    path("files/<str:name>/", views.download, name="download"),
]

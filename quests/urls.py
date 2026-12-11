from django.urls import path

from . import views

app_name = "quests"
urlpatterns = [
    path("", views.index, name="index"),
    path("archive/", views.archive, name="archive"),
    path("archive/<slug:slug>/", views.detail, {"archived": True}, name="archive_detail"),
    path("<slug:slug>/", views.detail, name="detail"),
]

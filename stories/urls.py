from django.urls import path

from . import views

app_name = "stories"

urlpatterns = [
    path("", views.SuccessStoryListView.as_view(), name="list"),
    path("stats/", views.StatsView.as_view(), name="stats"),
]

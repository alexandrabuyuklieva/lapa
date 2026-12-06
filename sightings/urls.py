from django.urls import path

from . import views

app_name = "sightings"

urlpatterns = [
    path("report/<int:report_pk>/add/", views.SightingCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.SightingUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", views.SightingDeleteView.as_view(), name="delete"),
]

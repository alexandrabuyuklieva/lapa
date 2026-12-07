from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

app_name = "api"

router = DefaultRouter()
router.register("reports", views.PetReportViewSet, basename="report")
router.register("cities", views.CityViewSet, basename="city")
router.register("species", views.SpeciesViewSet, basename="species")
router.register("sightings", views.SightingViewSet, basename="sighting")

urlpatterns = [
    path("stats/", views.StatsView.as_view(), name="stats"),
    path("", include(router.urls)),
]

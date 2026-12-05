from django.urls import path

from . import views

app_name = "locations"

urlpatterns = [
    path("", views.CityListView.as_view(), name="city_list"),
    path("<slug:slug>/", views.CityDetailView.as_view(), name="city_detail"),
]

from django.urls import path

from . import views

app_name = "shelters"

urlpatterns = [
    path("", views.ShelterListView.as_view(), name="list"),
    path("dashboard/", views.StaffDashboardView.as_view(), name="dashboard"),
    path("verify/<int:pk>/", views.ReportVerifyView.as_view(), name="verify"),
    path("intakes/<int:pk>/edit/", views.ShelterIntakeUpdateView.as_view(), name="intake_update"),
    path("intakes/<int:pk>/delete/", views.ShelterIntakeDeleteView.as_view(), name="intake_delete"),
    path("<slug:slug>/", views.ShelterDetailView.as_view(), name="detail"),
    path("<slug:slug>/edit/", views.ShelterUpdateView.as_view(), name="update"),
    path("<slug:slug>/intakes/new/", views.ShelterIntakeCreateView.as_view(), name="intake_create"),
]

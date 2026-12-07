from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.ReportListView.as_view(), name="list"),
    path("new/", views.ReportCreateView.as_view(), name="create"),
    path("mine/", views.MyReportsView.as_view(), name="mine"),
    path("<int:pk>/", views.ReportDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.ReportUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", views.ReportDeleteView.as_view(), name="delete"),
    path("<int:pk>/reunited/", views.ReportReunitedView.as_view(), name="reunited"),
    path("<int:pk>/poster.pdf", views.ReportPosterView.as_view(), name="poster"),
    path("<int:pk>/photos/", views.ReportPhotoManageView.as_view(), name="photos"),
    path("photos/<int:pk>/delete/", views.ReportPhotoDeleteView.as_view(), name="photo_delete"),
]

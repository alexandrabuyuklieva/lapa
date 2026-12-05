from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("me/edit/", views.ProfileUpdateView.as_view(), name="profile_edit"),
    path("me/password/", views.PasswordChangeView.as_view(), name="password_change"),
    path("me/delete/", views.AccountDeleteView.as_view(), name="delete"),
    path("<str:username>/", views.ProfileDetailView.as_view(), name="profile"),
]

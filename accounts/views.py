from django.contrib import messages
from django.contrib.auth import login, logout, views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views import generic

from reports.models import PetReport

from .forms import (
    AccountDeleteForm,
    LoginForm,
    ProfileForm,
    RegistrationForm,
    StyledPasswordChangeForm,
    UserUpdateForm,
)
from .models import User


class AnonymousRequiredMixin:
    authenticated_redirect_url = reverse_lazy("core:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.authenticated_redirect_url)
        return super().dispatch(request, *args, **kwargs)


class RegisterView(AnonymousRequiredMixin, generic.CreateView):
    form_class = RegistrationForm
    template_name = "accounts/register.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(self.request, f"Welcome to Lapa, {self.object.username}! 🐾")
        return response

    def get_success_url(self) -> str:
        return reverse("accounts:profile_edit")


class LoginView(auth_views.LoginView):
    form_class = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f"Welcome back, {form.get_user().username}!")
        return super().form_valid(form)


class LogoutView(auth_views.LogoutView):
    def post(self, request, *args, **kwargs):
        messages.info(request, "You have been logged out. See you soon!")
        return super().post(request, *args, **kwargs)


class ProfileDetailView(generic.DetailView):
    model = User
    slug_field = "username"
    slug_url_kwarg = "username"
    context_object_name = "profile_user"
    template_name = "accounts/profile_detail.html"

    def get_queryset(self):
        return User.objects.filter(is_active=True).select_related(
            "profile", "profile__home_city"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.object
        is_own = user == self.request.user
        reports = PetReport.objects.filter(owner=user).with_related()
        if not is_own:
            reports = reports.exclude(status=PetReport.Status.ARCHIVED)
        context.update(
            is_own_profile=is_own,
            reports=reports,
            sightings=user.sightings.select_related("report")[:10],
            subscribed_cities=user.profile.subscribed_cities.all(),
        )
        return context


class ProfileUpdateView(LoginRequiredMixin, generic.UpdateView):
    form_class = ProfileForm
    template_name = "accounts/profile_form.html"

    def get_object(self, queryset=None):
        return self.request.user.profile

    def get_user_form(self):
        data = self.request.POST if self.request.method == "POST" else None
        return UserUpdateForm(data=data, instance=self.request.user, prefix="user")

    def get_context_data(self, **kwargs):
        kwargs.setdefault("user_form", self.get_user_form())
        return super().get_context_data(**kwargs)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.get_form()
        user_form = self.get_user_form()
        if form.is_valid() and user_form.is_valid():
            with transaction.atomic():
                user_form.save()
                return self.form_valid(form)
        messages.error(request, "Please correct the errors below.")
        return self.render_to_response(
            self.get_context_data(form=form, user_form=user_form)
        )

    def form_valid(self, form):
        messages.success(self.request, "Your profile has been updated.")
        return super().form_valid(form)

    def get_success_url(self) -> str:
        return self.request.user.get_absolute_url()


class PasswordChangeView(auth_views.PasswordChangeView):
    form_class = StyledPasswordChangeForm
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile_edit")

    def form_valid(self, form):
        messages.success(self.request, "Your password has been changed.")
        return super().form_valid(form)


class AccountDeleteView(LoginRequiredMixin, generic.DeleteView):
    form_class = AccountDeleteForm
    template_name = "accounts/account_confirm_delete.html"
    success_url = reverse_lazy("core:home")

    def get_object(self, queryset=None):
        return self.request.user

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = self.get_object()
        logout(self.request)
        user.delete()
        messages.info(self.request, "Your account has been deleted. Take care!")
        return redirect(self.success_url)

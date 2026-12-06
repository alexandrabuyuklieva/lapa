from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class OwnerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    owner_field = "owner"
    permission_denied_message = "You can only manage your own content."

    def get_owner(self):
        return getattr(self.get_object(), self.owner_field, None)

    def test_func(self) -> bool:
        return self.get_owner() == self.request.user


class SuccessMessageOnDeleteMixin:
    success_message = ""

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.success_message:
            messages.success(self.request, self.success_message)
        return response


class OwnerOrPermissionRequiredMixin(OwnerRequiredMixin):
    moderator_permission: str | None = None

    def test_func(self) -> bool:
        if self.moderator_permission and self.request.user.has_perm(self.moderator_permission):
            return True
        return super().test_func()

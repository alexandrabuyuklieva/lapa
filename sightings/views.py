from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.utils.functional import cached_property
from django.views import generic

from core.mixins import SuccessMessageOnDeleteMixin
from reports.models import PetReport

from .forms import SightingForm
from .models import Sighting


class SightingCreateView(LoginRequiredMixin, generic.CreateView):
    model = Sighting
    form_class = SightingForm
    template_name = "sightings/sighting_form.html"

    @cached_property
    def report(self) -> PetReport:
        return get_object_or_404(PetReport.objects.select_related("city"), pk=self.kwargs["report_pk"])

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not self.report.is_active:
            messages.info(request, "This report is closed, so no new sightings can be added.")
            return redirect(self.report)
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["report"] = self.report
        return kwargs

    def get_context_data(self, **kwargs):
        kwargs["report"] = self.report
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        form.instance.reporter = self.request.user
        with transaction.atomic():
            response = super().form_valid(form)
            self.report.save(update_fields=["updated_at"])
        messages.success(self.request, "Thank you! Your sighting was added to the trail.")
        return response


class SightingPermissionMixin(LoginRequiredMixin, UserPassesTestMixin):
    model = Sighting
    permission_check = "can_be_edited_by"

    def get_queryset(self):
        return Sighting.objects.select_related("report", "reporter")

    def get_object(self, queryset=None):
        if not hasattr(self, "_object"):
            self._object = super().get_object(queryset)
        return self._object

    def test_func(self) -> bool:
        return getattr(self.get_object(), self.permission_check)(self.request.user)

    def get_context_data(self, **kwargs):
        kwargs["report"] = self.get_object().report
        return super().get_context_data(**kwargs)


class SightingUpdateView(SightingPermissionMixin, generic.UpdateView):
    form_class = SightingForm
    template_name = "sightings/sighting_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["report"] = self.object.report
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "The sighting has been updated.")
        return super().form_valid(form)


class SightingDeleteView(SightingPermissionMixin, SuccessMessageOnDeleteMixin, generic.DeleteView):
    template_name = "sightings/sighting_confirm_delete.html"
    context_object_name = "sighting"
    permission_check = "can_be_deleted_by"
    success_message = "The sighting has been removed."

    def get_success_url(self) -> str:
        return self.object.report.get_absolute_url()

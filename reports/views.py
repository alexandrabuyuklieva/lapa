from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.functional import cached_property
from django.views import generic

from core.mixins import OwnerOrPermissionRequiredMixin, SuccessMessageOnDeleteMixin

from .forms import (
    PetReportForm,
    PetReportUpdateForm,
    ReportFilterForm,
    ReportPhotoForm,
    ReunitedForm,
)
from .models import PetReport, ReportPhoto
from .posters import build_poster


class ReportListView(generic.ListView):
    template_name = "reports/report_list.html"
    context_object_name = "reports"
    paginate_by = 12

    def get_filter_form(self) -> ReportFilterForm:
        if not hasattr(self, "_filter_form"):
            self._filter_form = ReportFilterForm(self.request.GET or None)
        return self._filter_form

    def get_queryset(self):
        queryset = PetReport.objects.active().with_related()
        return self.get_filter_form().filter_queryset(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.get_filter_form()
        return context


class ReportDetailView(generic.DetailView):
    template_name = "reports/report_detail.html"
    context_object_name = "report"

    def get_queryset(self):
        return PetReport.objects.with_related().select_related("verified_by")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        report = self.object
        user = self.request.user
        sightings = report.sightings.select_related("reporter")
        context.update(
            sightings=sightings,
            map_markers=[report.as_marker()] + [s.as_marker() for s in sightings],
            intakes=report.intakes.current().select_related("shelter"),
            is_owner=report.owner_id == user.pk,
            can_edit=report.can_be_edited_by(user),
            can_delete=report.can_be_deleted_by(user),
            can_verify=not report.is_verified and user.has_perm("reports.verify_petreport"),
            managed_shelters=(
                user.shelters.exclude(intakes__report=report)
                if user.has_perm("shelters.add_shelterintake")
                else []
            ),
        )
        return context


class ReportPosterView(generic.DetailView):
    def get_queryset(self):
        return PetReport.objects.with_related().exclude(status=PetReport.Status.ARCHIVED)

    def render_to_response(self, context, **response_kwargs):
        response = HttpResponse(build_poster(self.object), content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="lapa-poster-{self.object.pk}.pdf"'
        return response


class ReportCreateView(LoginRequiredMixin, generic.CreateView):
    model = PetReport
    form_class = PetReportForm
    template_name = "reports/report_form.html"

    def get_initial(self):
        profile = self.request.user.profile
        kind = self.request.GET.get("kind")
        return {
            "kind": kind if kind in PetReport.Kind.values else PetReport.Kind.LOST,
            "city": profile.home_city,
            "contact_phone": profile.phone,
        }

    def form_valid(self, form):
        form.instance.owner = self.request.user
        with transaction.atomic():
            response = super().form_valid(form)
        messages.success(
            self.request,
            "Your report is live. Share it and keep an eye on new sightings! 🐾",
        )
        return response


class ReportUpdateView(OwnerOrPermissionRequiredMixin, generic.UpdateView):
    model = PetReport
    form_class = PetReportUpdateForm
    template_name = "reports/report_form.html"
    moderator_permission = "reports.change_petreport"

    def form_valid(self, form):
        messages.success(self.request, "The report has been updated.")
        return super().form_valid(form)


class ReportDeleteView(
    OwnerOrPermissionRequiredMixin, SuccessMessageOnDeleteMixin, generic.DeleteView
):
    model = PetReport
    template_name = "reports/report_confirm_delete.html"
    moderator_permission = "reports.delete_petreport"
    success_message = "The report has been deleted."

    def get_success_url(self) -> str:
        return self.request.user.get_absolute_url()


class ReportReunitedView(OwnerOrPermissionRequiredMixin, generic.FormView):
    form_class = ReunitedForm
    template_name = "reports/report_reunited.html"
    moderator_permission = "reports.change_petreport"

    @cached_property
    def report(self) -> PetReport:
        return get_object_or_404(PetReport, pk=self.kwargs["pk"])

    def get_object(self):
        return self.report

    def get(self, request, *args, **kwargs):
        if not self.report.is_active:
            messages.info(request, "This report is already closed.")
            return redirect(self.report)
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if not self.report.is_active:
            messages.info(request, "This report is already closed.")
            return redirect(self.report)
        return super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        kwargs["report"] = self.report
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        self.report.mark_reunited(form.cleaned_data["reunion_story"])
        messages.success(self.request, "Wonderful news! The report is now marked as reunited ❤️")
        return redirect(self.report)


class ReportPhotoManageView(LoginRequiredMixin, UserPassesTestMixin, generic.CreateView):
    model = ReportPhoto
    form_class = ReportPhotoForm
    template_name = "reports/photo_manage.html"

    @cached_property
    def report(self) -> PetReport:
        return get_object_or_404(PetReport, pk=self.kwargs["pk"])

    def test_func(self) -> bool:
        return self.report.can_be_edited_by(self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["report"] = self.report
        return kwargs

    def get_context_data(self, **kwargs):
        kwargs.update(report=self.report, photos=self.report.photos.all())
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Photo uploaded.")
        return redirect(self.get_success_url())

    def get_success_url(self) -> str:
        return reverse("reports:photos", kwargs={"pk": self.report.pk})


class ReportPhotoDeleteView(
    OwnerOrPermissionRequiredMixin, SuccessMessageOnDeleteMixin, generic.DeleteView
):
    model = ReportPhoto
    template_name = "reports/photo_confirm_delete.html"
    context_object_name = "photo"
    moderator_permission = "reports.delete_reportphoto"
    success_message = "The photo has been deleted."

    def get_queryset(self):
        return ReportPhoto.objects.select_related("report")

    def get_owner(self):
        return self.get_object().report.owner

    def get_success_url(self) -> str:
        return reverse("reports:photos", kwargs={"pk": self.object.report_id})


class MyReportsView(LoginRequiredMixin, generic.ListView):
    template_name = "reports/my_reports.html"
    context_object_name = "reports"
    paginate_by = 12

    def get_status(self) -> str:
        status = self.request.GET.get("status", "")
        return status if status in PetReport.Status.values else ""

    def get_queryset(self):
        queryset = PetReport.objects.filter(owner=self.request.user).with_related()
        status = self.get_status()
        return queryset.filter(status=status) if status else queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            current_status=self.get_status(),
            status_choices=PetReport.Status.choices,
        )
        return context

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.functional import cached_property
from django.views import View, generic

from core.mixins import SuccessMessageOnDeleteMixin
from locations.models import City
from reports.models import PetReport

from .forms import ShelterForm, ShelterIntakeForm, ShelterIntakeUpdateForm
from .models import Shelter, ShelterIntake


class ShelterListView(generic.ListView):
    template_name = "shelters/shelter_list.html"
    context_object_name = "shelters"
    paginate_by = 12

    def get_city(self) -> City | None:
        slug = self.request.GET.get("city")
        return City.objects.filter(slug=slug).first() if slug else None

    def get_queryset(self):
        queryset = Shelter.objects.select_related("city").annotate(
            current_count=Count("intakes", filter=Q(intakes__released=False))
        ).order_by("name")
        city = self.get_city()
        return queryset.filter(city=city) if city else queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(cities=City.objects.filter(shelters__isnull=False).distinct(), current_city=self.get_city())
        return context


class ShelterDetailView(generic.DetailView):
    template_name = "shelters/shelter_detail.html"
    context_object_name = "shelter"

    def get_queryset(self):
        return Shelter.objects.select_related("city")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        shelter = self.object
        user = self.request.user
        intakes = shelter.intakes.select_related("report__species", "report__city", "received_by")
        context.update(
            current_intakes=intakes.current(),
            released_intakes=intakes.filter(released=True)[:10],
            can_edit=shelter.can_be_edited_by(user),
            can_manage_intakes=shelter.can_manage_intakes(user),
        )
        return context


class ShelterUpdateView(LoginRequiredMixin, UserPassesTestMixin, generic.UpdateView):
    model = Shelter
    form_class = ShelterForm
    template_name = "shelters/shelter_form.html"

    def test_func(self) -> bool:
        return self.get_object().can_be_edited_by(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "The shelter details have been updated.")
        return super().form_valid(form)


class ShelterIntakeCreateView(LoginRequiredMixin, UserPassesTestMixin, generic.CreateView):
    model = ShelterIntake
    form_class = ShelterIntakeForm
    template_name = "shelters/intake_form.html"

    @cached_property
    def shelter(self) -> Shelter:
        return get_object_or_404(Shelter, slug=self.kwargs["slug"])

    @cached_property
    def preselected_report(self) -> PetReport | None:
        report_id = self.request.GET.get("report")
        if not report_id or not report_id.isdigit():
            return None
        return PetReport.objects.active().filter(pk=report_id).first()

    def test_func(self) -> bool:
        return self.shelter.can_manage_intakes(self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update(shelter=self.shelter, report=self.preselected_report)
        return kwargs

    def get_context_data(self, **kwargs):
        kwargs["shelter"] = self.shelter
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        form.instance.received_by = self.request.user
        messages.success(self.request, f"{form.instance.report.title} is now registered at {self.shelter}.")
        return super().form_valid(form)


class IntakeManageMixin(LoginRequiredMixin, UserPassesTestMixin):
    model = ShelterIntake
    context_object_name = "intake"

    def get_queryset(self):
        return ShelterIntake.objects.select_related("shelter", "report")

    def test_func(self) -> bool:
        return self.get_object().shelter.can_manage_intakes(self.request.user)

    def get_success_url(self) -> str:
        return self.object.shelter.get_absolute_url()


class ShelterIntakeUpdateView(IntakeManageMixin, generic.UpdateView):
    form_class = ShelterIntakeUpdateForm
    template_name = "shelters/intake_form.html"

    def get_context_data(self, **kwargs):
        kwargs["shelter"] = self.object.shelter
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        messages.success(self.request, "The intake has been updated.")
        return super().form_valid(form)


class ShelterIntakeDeleteView(IntakeManageMixin, SuccessMessageOnDeleteMixin, generic.DeleteView):
    template_name = "shelters/intake_confirm_delete.html"
    success_message = "The intake record has been removed."


class ReportVerifyView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "reports.verify_petreport"
    http_method_names = ["post"]

    def post(self, request, pk: int):
        report = get_object_or_404(PetReport, pk=pk)
        if report.is_verified:
            messages.info(request, "This report is already verified.")
        else:
            report.verify(request.user)
            messages.success(request, f"“{report.title}” is now marked as verified.")
        next_url = request.POST.get("next")
        if next_url == reverse("shelters:dashboard"):
            return redirect(next_url)
        return redirect(report)


class StaffDashboardView(LoginRequiredMixin, PermissionRequiredMixin, generic.TemplateView):
    permission_required = "reports.verify_petreport"
    template_name = "shelters/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        shelters = user.shelters.select_related("city")
        cities = [shelter.city_id for shelter in shelters] or list(City.objects.values_list("pk", flat=True))
        context.update(
            shelters=shelters,
            unverified=PetReport.objects.active()
            .filter(is_verified=False, city__in=cities)
            .with_related()
            .order_by("-created_at")[:20],
            current_intakes=ShelterIntake.objects.current()
            .filter(shelter__in=shelters)
            .select_related("shelter", "report__species"),
        )
        return context

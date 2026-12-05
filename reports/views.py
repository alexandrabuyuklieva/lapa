from django.views import generic

from .forms import ReportFilterForm
from .models import PetReport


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
        sightings = report.sightings.select_related("reporter")
        context.update(
            sightings=sightings,
            map_markers=[report.as_marker()] + [s.as_marker() for s in sightings],
            intakes=report.intakes.select_related("shelter"),
            is_owner=report.owner == self.request.user,
        )
        return context

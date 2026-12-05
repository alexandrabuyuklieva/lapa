from django.db.models import Count, Q
from django.views import generic

from reports.models import PetReport

from .models import City


class CityQuerysetMixin:
    def get_queryset(self):
        active = Q(reports__status=PetReport.Status.ACTIVE)
        return City.objects.annotate(
            active_count=Count("reports", filter=active, distinct=True),
            subscriber_count=Count("subscribers", distinct=True),
        )


class CityListView(CityQuerysetMixin, generic.ListView):
    context_object_name = "cities"
    template_name = "locations/city_list.html"


class CityDetailView(CityQuerysetMixin, generic.DetailView):
    context_object_name = "city"
    template_name = "locations/city_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        reports = self.object.reports.active().with_related()
        context.update(
            reports=reports,
            map_markers=[report.as_marker() for report in reports],
            shelters=self.object.shelters.all(),
            is_subscribed=(
                user.is_authenticated
                and user.profile.subscribed_cities.filter(pk=self.object.pk).exists()
            ),
        )
        return context

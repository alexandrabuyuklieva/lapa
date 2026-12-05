from django.db.models import Count, Q
from django.views import generic

from locations.models import City
from reports.models import PetReport


class HomeView(generic.TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        reports = PetReport.objects.all()
        context.update(
            latest_lost=reports.active().lost().with_related()[:6],
            latest_found=reports.active().found().with_related()[:3],
            stats=reports.aggregate(
                active=Count("pk", filter=Q(status=PetReport.Status.ACTIVE)),
                reunited=Count("pk", filter=Q(status=PetReport.Status.REUNITED)),
                total=Count("pk"),
            ),
            top_cities=City.objects.annotate(
                active_count=Count(
                    "reports", filter=Q(reports__status=PetReport.Status.ACTIVE)
                )
            ).order_by("-active_count", "name")[:6],
        )
        return context


class AboutView(generic.TemplateView):
    template_name = "core/about.html"

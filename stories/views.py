from django.views import generic

from reports.models import PetReport

from .stats import platform_stats


class SuccessStoryListView(generic.ListView):
    template_name = "stories/story_list.html"
    context_object_name = "stories"
    paginate_by = 9

    def get_queryset(self):
        return (
            PetReport.objects.reunited()
            .with_related()
            .order_by("-reunited_at", "-updated_at")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["reunited_total"] = self.object_list.count()
        return context


class StatsView(generic.TemplateView):
    template_name = "stories/stats.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["stats"] = platform_stats()
        return context

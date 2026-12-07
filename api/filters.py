import django_filters

from reports.models import PetReport


class PetReportFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=PetReport.Status.choices, empty_label=None)
    species = django_filters.CharFilter(field_name="species__slug")
    city = django_filters.CharFilter(field_name="city__slug")
    feature = django_filters.CharFilter(field_name="features__slug", distinct=True)
    owner = django_filters.CharFilter(field_name="owner__username")
    seen_after = django_filters.IsoDateTimeFilter(field_name="last_seen_at", lookup_expr="gte")

    class Meta:
        model = PetReport
        fields = ("kind", "status", "species", "city", "feature", "owner", "is_verified", "seen_after")

    def filter_queryset(self, queryset):
        if not self.form.cleaned_data.get("status"):
            queryset = queryset.filter(status=PetReport.Status.ACTIVE)
        return super().filter_queryset(queryset)

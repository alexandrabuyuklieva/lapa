from django import forms
from django.db.models import Q

from core.forms import BootstrapFormMixin
from locations.models import City

from .models import DistinctiveFeature, PetReport, Species


class ReportFilterForm(BootstrapFormMixin, forms.Form):
    SORT_CHOICES = (
        ("-created_at", "Newest first"),
        ("created_at", "Oldest first"),
        ("-last_seen_at", "Recently seen"),
        ("pet_name", "Name A–Z"),
    )

    q = forms.CharField(
        required=False, label="Search",
        widget=forms.SearchInput(attrs={"placeholder": "Name, breed, colour…"}),
    )
    kind = forms.ChoiceField(
        required=False, choices=(("", "Lost & found"), *PetReport.Kind.choices), label="Type"
    )
    species = forms.ModelChoiceField(
        required=False, queryset=Species.objects.all(), empty_label="All species",
        to_field_name="slug",
    )
    city = forms.ModelChoiceField(
        required=False, queryset=City.objects.all(), empty_label="All cities",
        to_field_name="slug",
    )
    feature = forms.ModelChoiceField(
        required=False, queryset=DistinctiveFeature.objects.all(),
        empty_label="Any feature", to_field_name="slug", label="Distinctive feature",
    )
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES, label="Sort by")

    @staticmethod
    def search_q(term: str) -> Q:
        return (
            Q(pet_name__icontains=term)
            | Q(breed__icontains=term)
            | Q(color__icontains=term)
            | Q(description__icontains=term)
            | Q(features_details__icontains=term)
        )

    def filter_queryset(self, queryset):
        if not self.is_valid():
            return queryset
        data = self.cleaned_data
        if data["q"]:
            queryset = queryset.filter(self.search_q(data["q"]))
        for field in ("kind", "species", "city"):
            if data[field]:
                queryset = queryset.filter(**{field: data[field]})
        if data["feature"]:
            queryset = queryset.filter(features=data["feature"])
        return queryset.order_by(data["sort"] or "-created_at").distinct()


from django import forms
from django.db.models import Q
from django.utils import timezone

from accounts.models import phone_validator
from core.forms import BootstrapFormMixin, DateTimeLocalInput, LocationPickerFormMixin
from core.validators import validate_image_size
from locations.models import City

from .models import DistinctiveFeature, PetReport, ReportPhoto, Species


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


class PetReportForm(LocationPickerFormMixin, BootstrapFormMixin, forms.ModelForm):
    photo = forms.ImageField(
        required=False,
        validators=[validate_image_size],
        widget=forms.ClearableFileInput(attrs={"accept": "image/*"}),
        help_text="A clear photo helps a lot. You can add more photos later.",
    )

    class Meta:
        model = PetReport
        fields = (
            "kind", "pet_name", "species", "breed", "color", "sex", "size",
            "description", "features", "features_details",
            "city", "address_hint", "last_seen_at", "latitude", "longitude",
            "contact_phone",
        )
        labels = {
            "kind": "I want to report a pet that is",
            "pet_name": "Pet's name",
            "color": "Colour",
            "last_seen_at": "Last seen / found at",
            "features": "Distinctive features",
            "features_details": "More details",
        }
        help_texts = {
            "pet_name": "Required for lost pets. Leave empty if you found a pet.",
            "contact_phone": "Optional. Shown publicly on the report.",
        }
        widgets = {
            "kind": forms.RadioSelect,
            "features": forms.CheckboxSelectMultiple,
            "description": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Behaviour, collar, chip, where exactly it happened…",
            }),
            "breed": forms.TextInput(attrs={"placeholder": "e.g. Labrador, mixed"}),
            "color": forms.TextInput(attrs={"placeholder": "e.g. black with white paws"}),
            "address_hint": forms.TextInput(attrs={"placeholder": "e.g. near the South Park entrance"}),
            "contact_phone": forms.TextInput(attrs={"placeholder": "+359 888 123 456"}),
            "last_seen_at": DateTimeLocalInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["last_seen_at"].widget.attrs["max"] = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
        self.fields["species"].empty_label = "— choose —"
        self.fields["city"].empty_label = "— choose —"

    def clean_contact_phone(self):
        phone = self.cleaned_data["contact_phone"].strip()
        if phone:
            phone_validator(phone)
        return phone

    def clean_pet_name(self):
        name = self.cleaned_data["pet_name"].strip()
        return name[:1].upper() + name[1:]

    def save(self, commit: bool = True) -> PetReport:
        report = super().save(commit=commit)
        photo = self.cleaned_data.get("photo")
        if commit and photo:
            ReportPhoto.objects.create(report=report, image=photo)
        return report


class PetReportUpdateForm(PetReportForm):
    status = forms.ChoiceField(
        choices=PetReport.Status.choices, required=False, disabled=True,
        help_text="Use “Mark as reunited” on the report page when the story ends well.",
    )

    class Meta(PetReportForm.Meta):
        help_texts = {
            **PetReportForm.Meta.help_texts,
            "kind": "Lost / found cannot be changed – create a new report instead.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["photo"]
        self.fields["kind"].disabled = True
        self.fields["status"].initial = self.instance.status


class ReportPhotoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ReportPhoto
        fields = ("image", "caption")
        widgets = {
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "caption": forms.TextInput(attrs={"placeholder": "e.g. The white spot on her back"}),
        }

    def __init__(self, *args, report: PetReport, **kwargs):
        self.report = report
        super().__init__(*args, **kwargs)
        self.instance.report = report

    def clean(self):
        cleaned = super().clean()
        if not self.report.can_add_photo:
            raise forms.ValidationError(
                f"A report can have at most {PetReport.MAX_PHOTOS} photos. "
                "Delete one before uploading another."
            )
        return cleaned


class ReunitedForm(BootstrapFormMixin, forms.Form):
    reunion_story = forms.CharField(
        label="Share your story (optional)",
        required=False,
        max_length=2000,
        widget=forms.Textarea(attrs={
            "rows": 4, "placeholder": "How did you find each other? Who helped?",
        }),
        help_text="Shown on the report and on the success stories page.",
    )
    confirm = forms.BooleanField(
        label="Yes, the pet is back home / with its family",
        error_messages={"required": "Please confirm before closing the report."},
    )

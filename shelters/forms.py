from django import forms
from django.utils import timezone

from core.forms import BootstrapFormMixin, DateTimeLocalInput
from reports.models import PetReport

from .models import Shelter, ShelterIntake


class ShelterForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Shelter
        fields = ("name", "city", "address", "phone", "email", "website", "description")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "phone": forms.TextInput(attrs={"placeholder": "+359 2 123 4567"}),
            "website": forms.URLInput(attrs={"placeholder": "https://"}),
        }
        help_texts = {"name": "The shelter name cannot be changed here – contact a moderator."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].disabled = True
        self.fields["city"].disabled = True


class ShelterIntakeForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ShelterIntake
        fields = ("report", "received_at", "notes")
        labels = {"report": "Animal (report)", "received_at": "Received at"}
        widgets = {
            "received_at": DateTimeLocalInput(),
            "notes": forms.TextInput(attrs={"placeholder": "e.g. Chipped, healthy, in cage 4"}),
        }

    def __init__(self, *args, shelter: Shelter, report: PetReport | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.shelter = shelter
        self.fields["report"].queryset = (
            PetReport.objects.active().exclude(intakes__shelter=shelter).select_related("species", "city")
        )
        self.fields["report"].empty_label = "— choose an active report —"
        if report is not None:
            self.fields["report"].queryset = PetReport.objects.filter(pk=report.pk)
            self.fields["report"].initial = report
            self.fields["report"].disabled = True
        self.initial.setdefault("received_at", timezone.localtime().replace(second=0, microsecond=0))
        self.fields["received_at"].widget.attrs["max"] = timezone.localtime().strftime("%Y-%m-%dT%H:%M")


class ShelterIntakeUpdateForm(BootstrapFormMixin, forms.ModelForm):
    animal = forms.CharField(required=False, disabled=True, label="Animal")

    class Meta:
        model = ShelterIntake
        fields = ("animal", "received_at", "notes", "released")
        widgets = {"received_at": DateTimeLocalInput()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["animal"].initial = str(self.instance.report)
        self.fields["received_at"].widget.attrs["readonly"] = True
        self.fields["received_at"].help_text = "Registered intakes keep their original date."

    def clean_received_at(self):
        return self.instance.received_at

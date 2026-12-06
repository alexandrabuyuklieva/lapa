from django import forms
from django.utils import timezone

from core.forms import BootstrapFormMixin, DateTimeLocalInput, LocationPickerFormMixin

from .models import Sighting


class SightingForm(LocationPickerFormMixin, BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Sighting
        fields = ("seen_at", "note", "photo", "latitude", "longitude")
        labels = {"seen_at": "When did you see it?", "note": "What did you see?"}
        widgets = {
            "seen_at": DateTimeLocalInput(),
            "note": forms.Textarea(attrs={
                "rows": 3, "maxlength": 300,
                "placeholder": "e.g. Running towards the river, looked scared but healthy.",
            }),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }
        help_texts = {"photo": "Optional, but very helpful to confirm it is the same pet."}

    def __init__(self, *args, report, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.report = report
        self.report = report
        if not self.instance.pk:
            self.initial.setdefault("seen_at", timezone.localtime().replace(second=0, microsecond=0))
        self.fields["seen_at"].widget.attrs.update(
            min=timezone.localtime(report.last_seen_at).strftime("%Y-%m-%dT%H:%M"),
            max=timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
        )

    def clean_note(self):
        note = self.cleaned_data["note"].strip()
        if len(note) < 5:
            raise forms.ValidationError("Please describe the sighting in a few words.")
        return note

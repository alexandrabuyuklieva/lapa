from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from core.models import LocationMixin, TimeStampedModel
from core.validators import validate_image_size, validate_not_in_future


class Sighting(TimeStampedModel, LocationMixin):
    report = models.ForeignKey(
        "reports.PetReport", on_delete=models.CASCADE, related_name="sightings"
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sightings"
    )
    seen_at = models.DateTimeField(validators=[validate_not_in_future])
    note = models.CharField(max_length=300)
    photo = models.ImageField(
        upload_to="sightings/%Y/%m/", blank=True, validators=[validate_image_size]
    )

    class Meta:
        ordering = ("seen_at",)

    def __str__(self) -> str:
        return f"Sighting of {self.report.title} at {self.seen_at:%d.%m.%Y %H:%M}"

    def get_absolute_url(self) -> str:
        return f"{self.report.get_absolute_url()}#sighting-{self.pk}"

    def can_be_edited_by(self, user) -> bool:
        return user.is_authenticated and (
            user.pk == self.reporter_id or user.has_perm("sightings.change_sighting")
        )

    def can_be_deleted_by(self, user) -> bool:
        return user.is_authenticated and (
            user.pk in (self.reporter_id, self.report.owner_id)
            or user.has_perm("sightings.delete_sighting")
        )

    def as_marker(self) -> dict:
        return {
            "lat": float(self.latitude),
            "lng": float(self.longitude),
            "title": f"Seen {self.seen_at:%d.%m %H:%M}",
            "kind": "sighting",
            "url": self.get_absolute_url(),
        }

    def clean(self):
        super().clean()
        if not self.report_id:
            return
        report = self.report
        if not report.is_active:
            raise ValidationError("Sightings can only be added to active reports.")
        if self.seen_at and self.seen_at < report.last_seen_at:
            raise ValidationError(
                {"seen_at": "A sighting cannot be earlier than when the pet went missing."}
            )

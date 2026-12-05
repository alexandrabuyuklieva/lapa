from django.db import models

from core.validators import validate_latitude, validate_longitude


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False)

    class Meta:
        abstract = True
        ordering = ("-created_at",)


class LocationMixin(models.Model):
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[validate_latitude],
        help_text="Pick the spot on the map – the field is filled in automatically.",
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[validate_longitude],
        help_text="Pick the spot on the map – the field is filled in automatically.",
    )

    class Meta:
        abstract = True

    @property
    def coordinates(self) -> tuple[float, float]:
        return float(self.latitude), float(self.longitude)

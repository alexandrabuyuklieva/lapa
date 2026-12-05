from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from core.validators import validate_latitude, validate_longitude


class City(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, validators=[validate_latitude],
        help_text="Map centre latitude for this city.",
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, validators=[validate_longitude],
        help_text="Map centre longitude for this city.",
    )
    default_zoom = models.PositiveSmallIntegerField(default=12)

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "cities"

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        return reverse("locations:city_detail", kwargs={"slug": self.slug})

    @property
    def center(self) -> tuple[float, float]:
        return float(self.latitude), float(self.longitude)

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from core.models import LocationMixin, TimeStampedModel
from core.validators import validate_image_size, validate_not_in_future


class NamedLookup(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True, blank=True)

    class Meta:
        abstract = True
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Species(NamedLookup):
    icon = models.CharField(
        max_length=40, default="bi-heart",
        help_text="Bootstrap Icons class used in lists, e.g. 'bi-github'.",
    )

    class Meta(NamedLookup.Meta):
        verbose_name_plural = "species"


class DistinctiveFeature(NamedLookup):
    class Meta(NamedLookup.Meta):
        pass


class PetReportQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=PetReport.Status.ACTIVE)

    def reunited(self):
        return self.filter(status=PetReport.Status.REUNITED)

    def lost(self):
        return self.filter(kind=PetReport.Kind.LOST)

    def found(self):
        return self.filter(kind=PetReport.Kind.FOUND)

    def stale(self, days: int | None = None):
        days = days or settings.REPORT_ARCHIVE_AFTER_DAYS
        return self.active().filter(updated_at__lt=timezone.now() - timedelta(days=days))

    def with_related(self):
        return self.select_related("owner", "city", "species").prefetch_related(
            "features", "photos"
        )


class PetReport(TimeStampedModel, LocationMixin):
    class Kind(models.TextChoices):
        LOST = "lost", "Lost"
        FOUND = "found", "Found"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        REUNITED = "reunited", "Reunited ❤️"
        ARCHIVED = "archived", "Archived"

    class Sex(models.TextChoices):
        UNKNOWN = "unknown", "Unknown"
        MALE = "male", "Male"
        FEMALE = "female", "Female"

    class Size(models.TextChoices):
        SMALL = "small", "Small"
        MEDIUM = "medium", "Medium"
        LARGE = "large", "Large"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports"
    )
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.LOST)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    pet_name = models.CharField(max_length=60, blank=True)
    species = models.ForeignKey(
        Species, on_delete=models.PROTECT, related_name="reports"
    )
    breed = models.CharField(max_length=80, blank=True)
    color = models.CharField(max_length=80)
    sex = models.CharField(max_length=10, choices=Sex.choices, default=Sex.UNKNOWN)
    size = models.CharField(max_length=10, choices=Size.choices, default=Size.MEDIUM)
    description = models.TextField(max_length=2000)
    features = models.ManyToManyField(
        DistinctiveFeature, blank=True, related_name="reports"
    )
    features_details = models.CharField(
        max_length=255, blank=True,
        help_text="Anything that helps recognise the pet: collar colour, scar, limp…",
    )
    city = models.ForeignKey(
        "locations.City", on_delete=models.PROTECT, related_name="reports"
    )
    address_hint = models.CharField(
        "nearby address or landmark", max_length=200, blank=True
    )
    last_seen_at = models.DateTimeField(validators=[validate_not_in_future])
    contact_phone = models.CharField(max_length=20, blank=True)

    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_reports",
    )
    reunited_at = models.DateTimeField(null=True, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    reunion_story = models.TextField(max_length=2000, blank=True)

    MAX_PHOTOS = 5

    objects = PetReportQuerySet.as_manager()

    class Meta(TimeStampedModel.Meta):
        permissions = [("verify_petreport", "Can verify pet reports")]
        indexes = [models.Index(fields=["city", "status", "kind"])]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.species}: {self.title}"

    def get_absolute_url(self) -> str:
        return reverse("reports:detail", kwargs={"pk": self.pk})

    def clean(self):
        super().clean()
        if self.kind == self.Kind.LOST and not self.pet_name:
            raise ValidationError(
                {"pet_name": "Please tell us the name of your lost pet."}
            )
        if self.city_id and self.latitude is not None and self.longitude is not None:
            lat_delta = abs(float(self.latitude) - float(self.city.latitude))
            lng_delta = abs(float(self.longitude) - float(self.city.longitude))
            if lat_delta > 0.5 or lng_delta > 0.5:
                raise ValidationError(
                    "The pin on the map is too far from the selected city. "
                    "Please check the city or move the pin."
                )

    @property
    def title(self) -> str:
        return self.pet_name or f"{self.color} {self.species}".strip().capitalize()

    @property
    def is_active(self) -> bool:
        return self.status == self.Status.ACTIVE

    def can_be_edited_by(self, user) -> bool:
        return user.is_authenticated and (
            user.pk == self.owner_id or user.has_perm("reports.change_petreport")
        )

    def can_be_deleted_by(self, user) -> bool:
        return user.is_authenticated and (
            user.pk == self.owner_id or user.has_perm("reports.delete_petreport")
        )

    @property
    def can_add_photo(self) -> bool:
        return self.photos.count() < self.MAX_PHOTOS

    @property
    def primary_photo(self):
        photos = list(self.photos.all())
        return photos[0] if photos else None

    def as_marker(self) -> dict:
        return {
            "lat": float(self.latitude),
            "lng": float(self.longitude),
            "title": self.title,
            "kind": self.kind,
            "url": self.get_absolute_url(),
        }

    def mark_reunited(self, story: str = "") -> None:
        if self.status == self.Status.REUNITED:
            raise ValidationError("This report is already marked as reunited.")
        self.status = self.Status.REUNITED
        self.reunited_at = timezone.now()
        if story:
            self.reunion_story = story
        self.save(update_fields=["status", "reunited_at", "reunion_story", "updated_at"])

    def archive(self) -> None:
        if not self.is_active:
            return
        self.status = self.Status.ARCHIVED
        self.archived_at = timezone.now()
        self.save(update_fields=["status", "archived_at", "updated_at"])

    def verify(self, user) -> None:
        self.is_verified = True
        self.verified_by = user
        self.save(update_fields=["is_verified", "verified_by", "updated_at"])


class ReportPhoto(TimeStampedModel):
    report = models.ForeignKey(
        PetReport, on_delete=models.CASCADE, related_name="photos"
    )
    image = models.ImageField(
        upload_to="reports/%Y/%m/", validators=[validate_image_size]
    )
    caption = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self) -> str:
        return f"Photo #{self.pk} of {self.report}"

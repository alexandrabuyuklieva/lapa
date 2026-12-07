from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import phone_validator
from core.models import TimeStampedModel


class Shelter(TimeStampedModel):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=130, unique=True, blank=True)
    city = models.ForeignKey(
        "locations.City", on_delete=models.PROTECT, related_name="shelters"
    )
    address = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, validators=[phone_validator])
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    description = models.TextField(max_length=1000, blank=True)
    staff = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="shelters"
    )

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        return reverse("shelters:detail", kwargs={"slug": self.slug})

    def is_staff_member(self, user) -> bool:
        return user.is_authenticated and self.staff.filter(pk=user.pk).exists()

    def can_be_edited_by(self, user) -> bool:
        if not user.is_authenticated:
            return False
        if user.is_moderator:
            return True
        return self.is_staff_member(user) and user.has_perm("shelters.change_shelter")

    def can_manage_intakes(self, user) -> bool:
        return self.is_staff_member(user) and user.has_perm("shelters.add_shelterintake")


class ShelterIntakeQuerySet(models.QuerySet):
    def current(self):
        return self.filter(released=False)


class ShelterIntake(TimeStampedModel):
    shelter = models.ForeignKey(
        Shelter, on_delete=models.CASCADE, related_name="intakes"
    )
    report = models.ForeignKey(
        "reports.PetReport", on_delete=models.CASCADE, related_name="intakes"
    )
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="registered_intakes",
    )
    received_at = models.DateTimeField()
    notes = models.CharField(max_length=300, blank=True)
    released = models.BooleanField(
        default=False, help_text="Tick when the animal has left the shelter."
    )

    objects = ShelterIntakeQuerySet.as_manager()

    class Meta:
        ordering = ("-received_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("shelter", "report"), name="unique_intake_per_shelter_report"
            )
        ]

    def __str__(self) -> str:
        return f"{self.report.title} at {self.shelter}"

    def get_absolute_url(self) -> str:
        return self.shelter.get_absolute_url()

    def clean(self):
        super().clean()
        if self.received_at and self.received_at > timezone.now():
            raise ValidationError({"received_at": "The intake date cannot be in the future."})
        if self.shelter_id and self.report_id:
            duplicates = ShelterIntake.objects.filter(shelter_id=self.shelter_id, report_id=self.report_id)
            if self.pk:
                duplicates = duplicates.exclude(pk=self.pk)
            if duplicates.exists():
                raise ValidationError("This animal is already registered at this shelter.")

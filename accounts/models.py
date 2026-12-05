from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse

from core.validators import validate_image_size


class User(AbstractUser):
    SHELTER_STAFF_GROUP = "Shelter Staff"
    MODERATORS_GROUP = "Moderators"

    email = models.EmailField(
        "email address",
        unique=True,
        error_messages={"unique": "An account with this e-mail address already exists."},
    )

    class Meta(AbstractUser.Meta):
        ordering = ("username",)

    def __str__(self) -> str:
        return self.get_full_name() or self.username

    def get_absolute_url(self) -> str:
        return reverse("accounts:profile", kwargs={"username": self.username})

    def _in_group(self, group_name: str) -> bool:
        return self.groups.filter(name=group_name).exists()

    @property
    def is_shelter_staff(self) -> bool:
        return self._in_group(self.SHELTER_STAFF_GROUP)

    @property
    def is_moderator(self) -> bool:
        return self.is_superuser or self._in_group(self.MODERATORS_GROUP)


phone_validator = RegexValidator(
    regex=r"^\+?[0-9 ]{7,20}$",
    message="Enter a valid phone number, e.g. +359 888 123 456.",
)


class Profile(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile"
    )
    bio = models.TextField(max_length=500, blank=True)
    phone = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    show_phone = models.BooleanField(
        default=False,
        help_text="Show your phone number on your reports so people can call you.",
    )
    avatar = models.ImageField(
        upload_to="avatars/%Y/%m/", blank=True, validators=[validate_image_size]
    )
    home_city = models.ForeignKey(
        "locations.City",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="residents",
    )
    subscribed_cities = models.ManyToManyField(
        "locations.City",
        blank=True,
        related_name="subscribers",
        help_text="You will get an e-mail when a pet is reported in these cities.",
    )
    receive_daily_digest = models.BooleanField(
        default=True,
        help_text="A daily summary of new reports in your subscribed cities.",
    )

    def __str__(self) -> str:
        return f"Profile of {self.user.username}"

    def get_absolute_url(self) -> str:
        return self.user.get_absolute_url()

    @property
    def display_phone(self) -> str:
        return self.phone if self.show_phone else ""

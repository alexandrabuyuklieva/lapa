from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.deconstruct import deconstructible


def validate_latitude(value: Decimal) -> None:
    if value is None or not (-90 <= value <= 90):
        raise ValidationError(
            "Latitude must be between -90 and 90 degrees.", code="invalid_latitude"
        )


def validate_longitude(value: Decimal) -> None:
    if value is None or not (-180 <= value <= 180):
        raise ValidationError(
            "Longitude must be between -180 and 180 degrees.", code="invalid_longitude"
        )


def validate_not_in_future(value) -> None:
    if value and value > timezone.now():
        raise ValidationError(
            "This date and time cannot be in the future.", code="future_datetime"
        )


@deconstructible
class MaxFileSizeValidator:
    def __init__(self, max_mb: int | None = None):
        self.max_mb = max_mb

    @property
    def limit_mb(self) -> int:
        return self.max_mb or settings.MAX_UPLOAD_SIZE_MB

    def __call__(self, file) -> None:
        if file and file.size > self.limit_mb * 1024 * 1024:
            raise ValidationError(
                f"The file is too large. Please upload an image up to {self.limit_mb} MB.",
                code="file_too_large",
            )

    def __eq__(self, other) -> bool:
        return isinstance(other, MaxFileSizeValidator) and self.max_mb == other.max_mb


validate_image_size = MaxFileSizeValidator()

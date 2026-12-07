from django.core.exceptions import ValidationError as DjangoValidationError
from django.urls import reverse
from rest_framework import serializers

from locations.models import City
from reports.models import DistinctiveFeature, PetReport, ReportPhoto, Species
from sightings.models import Sighting


def run_model_clean(instance) -> None:
    try:
        instance.clean()
    except DjangoValidationError as error:
        raise serializers.ValidationError(
            error.message_dict if hasattr(error, "error_dict") else {"non_field_errors": error.messages}
        )


class CitySerializer(serializers.ModelSerializer):
    active_reports = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = City
        fields = ("id", "name", "slug", "latitude", "longitude", "default_zoom", "active_reports")


class SpeciesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Species
        fields = ("id", "name", "slug", "icon")


class ReportPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportPhoto
        fields = ("id", "image", "caption", "created_at")


class SightingSerializer(serializers.ModelSerializer):
    reporter = serializers.SlugRelatedField(slug_field="username", read_only=True)
    report = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Sighting
        fields = (
            "id", "report", "reporter", "seen_at", "note", "photo",
            "latitude", "longitude", "created_at",
        )
        read_only_fields = ("created_at",)

    def validate_note(self, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError("Please describe the sighting in a few words.")
        return value

    def validate(self, attrs):
        report = self.context.get("report") or self.instance.report
        values = {
            name: attrs.get(name, getattr(self.instance, name, None))
            for name in ("seen_at", "latitude", "longitude")
        }
        run_model_clean(Sighting(report=report, **values))
        return attrs


class PetReportListSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="api:report-detail")
    web_url = serializers.CharField(source="get_absolute_url", read_only=True)
    owner = serializers.SlugRelatedField(slug_field="username", read_only=True)
    species = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    city = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    title = serializers.CharField(read_only=True)
    photo = serializers.SerializerMethodField()

    class Meta:
        model = PetReport
        fields = (
            "id", "url", "web_url", "kind", "status", "title", "species", "city",
            "owner", "latitude", "longitude", "last_seen_at", "is_verified", "photo", "created_at",
        )

    def get_photo(self, obj: PetReport) -> str | None:
        photo = obj.primary_photo
        if not photo:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(photo.image.url) if request else photo.image.url


class PetReportDetailSerializer(PetReportListSerializer):
    species = serializers.SlugRelatedField(slug_field="slug", queryset=Species.objects.all())
    city = serializers.SlugRelatedField(slug_field="slug", queryset=City.objects.all())
    features = serializers.SlugRelatedField(
        slug_field="slug", queryset=DistinctiveFeature.objects.all(), many=True, required=False
    )
    photos = ReportPhotoSerializer(many=True, read_only=True)
    sightings_count = serializers.IntegerField(source="sightings.count", read_only=True)
    poster_url = serializers.SerializerMethodField()

    class Meta(PetReportListSerializer.Meta):
        fields = PetReportListSerializer.Meta.fields + (
            "pet_name", "breed", "color", "sex", "size", "description", "features",
            "features_details", "address_hint", "contact_phone", "reunited_at",
            "reunion_story", "photos", "sightings_count", "poster_url", "updated_at",
        )
        read_only_fields = ("status", "is_verified", "reunited_at", "reunion_story", "created_at", "updated_at")

    def get_poster_url(self, obj: PetReport) -> str:
        path = reverse("reports:poster", kwargs={"pk": obj.pk})
        request = self.context.get("request")
        return request.build_absolute_uri(path) if request else path

    def validate_kind(self, value):
        if self.instance and value != self.instance.kind:
            raise serializers.ValidationError("Lost / found cannot be changed – create a new report instead.")
        return value

    def validate(self, attrs):
        fields = ("kind", "pet_name", "city", "latitude", "longitude")
        values = {name: attrs.get(name, getattr(self.instance, name, None)) for name in fields}
        values["pet_name"] = (values["pet_name"] or "").strip()
        run_model_clean(PetReport(**values))
        return attrs

    def create(self, validated_data):
        features = validated_data.pop("features", [])
        report = PetReport.objects.create(**validated_data)
        report.features.set(features)
        return report


class ReunitedSerializer(serializers.Serializer):
    reunion_story = serializers.CharField(max_length=2000, required=False, allow_blank=True)

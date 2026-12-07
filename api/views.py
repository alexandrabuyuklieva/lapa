from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from locations.models import City
from reports.models import PetReport, Species
from sightings.models import Sighting
from stories.stats import platform_stats

from .filters import PetReportFilter
from .permissions import CanVerifyReports, IsOwnerOrModeratorOrReadOnly
from .serializers import (
    CitySerializer,
    PetReportDetailSerializer,
    PetReportListSerializer,
    ReunitedSerializer,
    SightingSerializer,
    SpeciesSerializer,
)


class CityViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CitySerializer
    lookup_field = "slug"
    pagination_class = None
    search_fields = ("name",)
    ordering_fields = ("name", "active_reports")

    def get_queryset(self):
        return City.objects.annotate(
            active_reports=Count("reports", filter=Q(reports__status=PetReport.Status.ACTIVE))
        )


class SpeciesViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Species.objects.all()
    serializer_class = SpeciesSerializer
    lookup_field = "slug"
    pagination_class = None


class PetReportViewSet(viewsets.ModelViewSet):
    permission_classes = (permissions.IsAuthenticatedOrReadOnly, IsOwnerOrModeratorOrReadOnly)
    filterset_class = PetReportFilter
    search_fields = ("pet_name", "breed", "color", "description", "features_details")
    ordering_fields = ("created_at", "last_seen_at", "pet_name")
    ordering = ("-created_at",)

    def get_queryset(self):
        return PetReport.objects.with_related()

    def filter_queryset(self, queryset):
        if self.action != "list":
            return queryset
        return super().filter_queryset(queryset)

    def get_serializer_class(self):
        return PetReportListSerializer if self.action == "list" else PetReportDetailSerializer

    def perform_create(self, serializer):
        with transaction.atomic():
            serializer.save(owner=self.request.user)

    @action(detail=True, methods=["get", "post"], permission_classes=(permissions.IsAuthenticatedOrReadOnly,))
    def sightings(self, request, pk=None):
        report = self.get_object()
        if request.method == "GET":
            serializer = SightingSerializer(
                report.sightings.select_related("reporter"), many=True, context={"request": request}
            )
            return Response(serializer.data)
        serializer = SightingSerializer(data=request.data, context={"request": request, "report": report})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            serializer.save(report=report, reporter=request.user)
            report.save(update_fields=["updated_at"])
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], serializer_class=ReunitedSerializer)
    def reunited(self, request, pk=None):
        report = self.get_object()
        if not report.is_active:
            return Response({"detail": "This report is already closed."}, status=status.HTTP_409_CONFLICT)
        serializer = ReunitedSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report.mark_reunited(serializer.validated_data.get("reunion_story", ""))
        return Response(PetReportDetailSerializer(report, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=(CanVerifyReports,))
    def verify(self, request, pk=None):
        report = get_object_or_404(PetReport, pk=pk)
        if not report.is_verified:
            report.verify(request.user)
        return Response({"id": report.pk, "is_verified": True})


class SightingViewSet(
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = SightingSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly, IsOwnerOrModeratorOrReadOnly)

    def get_queryset(self):
        return Sighting.objects.select_related("report", "reporter")


class StatsView(APIView):
    permission_classes = (permissions.AllowAny,)

    def get(self, request, format=None):
        return Response(platform_stats())

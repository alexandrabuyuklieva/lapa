from statistics import median

from django.db.models import Count, Q

from accounts.models import User
from locations.models import City
from reports.models import PetReport, Species
from sightings.models import Sighting


def reunion_days() -> list[float]:
    pairs = PetReport.objects.reunited().exclude(reunited_at=None).values_list("created_at", "reunited_at")
    return [max((reunited - created).total_seconds(), 0) / 86400 for created, reunited in pairs]


def platform_stats() -> dict:
    totals = PetReport.objects.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(status=PetReport.Status.ACTIVE)),
        reunited=Count("pk", filter=Q(status=PetReport.Status.REUNITED)),
        archived=Count("pk", filter=Q(status=PetReport.Status.ARCHIVED)),
        lost=Count("pk", filter=Q(kind=PetReport.Kind.LOST)),
        found=Count("pk", filter=Q(kind=PetReport.Kind.FOUND)),
    )
    closed = totals["reunited"] + totals["archived"]
    days = reunion_days()
    reunited_filter = Q(reports__status=PetReport.Status.REUNITED)
    return {
        **totals,
        "sightings": Sighting.objects.count(),
        "reunion_rate": round(100 * totals["reunited"] / closed) if closed else None,
        "median_days_to_reunion": round(median(days), 1) if days else None,
        "by_species": list(
            Species.objects.annotate(
                total=Count("reports", distinct=True),
                reunited=Count("reports", filter=reunited_filter, distinct=True),
            )
            .filter(total__gt=0)
            .order_by("-total", "name")
            .values("name", "slug", "icon", "total", "reunited")
        ),
        "by_city": list(
            City.objects.annotate(
                total=Count("reports", distinct=True),
                active=Count("reports", filter=Q(reports__status=PetReport.Status.ACTIVE), distinct=True),
                reunited=Count("reports", filter=reunited_filter, distinct=True),
            )
            .filter(total__gt=0)
            .order_by("-total", "name")
            .values("name", "slug", "total", "active", "reunited")
        ),
        "top_helpers": list(
            User.objects.filter(is_active=True)
            .annotate(sighting_count=Count("sightings"))
            .filter(sighting_count__gt=0)
            .order_by("-sighting_count", "username")
            .values("username", "sighting_count")[:5]
        ),
    }

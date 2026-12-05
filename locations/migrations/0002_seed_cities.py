from decimal import Decimal

from django.db import migrations
from django.utils.text import slugify

CITIES = [
    ("Sofia", "42.697708", "23.321868"),
    ("Plovdiv", "42.135408", "24.745290"),
    ("Varna", "43.214050", "27.914733"),
    ("Burgas", "42.504793", "27.462636"),
    ("Ruse", "43.835571", "25.965654"),
    ("Stara Zagora", "42.425777", "25.634464"),
    ("Pleven", "43.417100", "24.606700"),
    ("Veliko Tarnovo", "43.075674", "25.617151"),
    ("Blagoevgrad", "42.020000", "23.094400"),
    ("Shumen", "43.270600", "26.922900"),
]


def seed(apps, schema_editor):
    City = apps.get_model("locations", "City")
    for name, lat, lng in CITIES:
        City.objects.get_or_create(
            name=name,
            defaults={"slug": slugify(name), "latitude": Decimal(lat), "longitude": Decimal(lng)},
        )


def unseed(apps, schema_editor):
    apps.get_model("locations", "City").objects.filter(
        name__in=[name for name, *_ in CITIES], reports__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("locations", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]

from django.db import migrations
from django.utils.text import slugify

SPECIES = [
    ("Dog", "bi-heart-fill"),
    ("Cat", "bi-heart"),
    ("Bird", "bi-feather"),
    ("Rabbit", "bi-flower1"),
    ("Other", "bi-question-circle"),
]

FEATURES = [
    "Collar", "Harness", "Microchip", "Tag with phone", "Limp", "Scar",
    "Spots / markings", "Missing eye", "Cropped ear", "Long fur", "Short tail",
    "Shy / scared", "Friendly", "Needs medication",
]


def seed(apps, schema_editor):
    Species = apps.get_model("reports", "Species")
    Feature = apps.get_model("reports", "DistinctiveFeature")
    for name, icon in SPECIES:
        Species.objects.get_or_create(name=name, defaults={"slug": slugify(name), "icon": icon})
    for name in FEATURES:
        Feature.objects.get_or_create(name=name, defaults={"slug": slugify(name)})


def unseed(apps, schema_editor):
    apps.get_model("reports", "DistinctiveFeature").objects.filter(name__in=FEATURES).delete()
    apps.get_model("reports", "Species").objects.filter(
        name__in=[name for name, _ in SPECIES], reports__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("reports", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]

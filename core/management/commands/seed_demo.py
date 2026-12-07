import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from locations.models import City
from reports.models import DistinctiveFeature, PetReport, Species
from shelters.models import Shelter, ShelterIntake
from sightings.models import Sighting

DEMO_PASSWORD = "LapaDemo123!"

PETS = [
    ("lost", "Rex", "Dog", "German Shepherd", "black and tan", "Very friendly, answers to his name. Ran away during fireworks."),
    ("lost", "Mira", "Cat", "", "white with grey spots", "Indoor cat, scared of people. Has a pink collar with a bell."),
    ("lost", "Kiwi", "Bird", "Budgerigar", "green and yellow", "Flew out of the balcony window. Can say 'hello'."),
    ("found", "", "Dog", "Mixed breed", "brown", "Found near the park, very calm, no collar. Looks well cared for."),
    ("lost", "Bobby", "Dog", "Jack Russell", "white and brown", "Small and energetic, limps on the back left leg."),
    ("found", "", "Cat", "", "ginger", "Young ginger cat sitting by the entrance of our block for two days."),
    ("lost", "Luna", "Cat", "British Shorthair", "grey", "Slipped out of the door while we were moving house."),
]

REUNION_STORY = (
    "A neighbour saw Luna's poster at the bus stop and spotted her in the basement two days later. "
    "Thank you, Lapa community!"
)


class Command(BaseCommand):
    help = f"Seed demo data (users share the password '{DEMO_PASSWORD}')."

    def add_arguments(self, parser):
        parser.add_argument("--flush", action="store_true", help="Delete existing demo reports first.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            PetReport.objects.filter(owner__username__startswith="demo_").delete()

        sofia = City.objects.get(slug="sofia")
        owners = [self._user("demo_maria", "Maria", "Petrova", sofia),
                  self._user("demo_ivan", "Ivan", "Georgiev", sofia)]
        staff = self._user("demo_shelter", "Elena", "Dimitrova", sofia)
        staff.groups.add(Group.objects.get(name=User.SHELTER_STAFF_GROUP))
        moderator = self._user("demo_moderator", "Petar", "Nikolov", sofia)
        moderator.is_staff = True
        moderator.save(update_fields=["is_staff"])
        moderator.groups.add(Group.objects.get(name=User.MODERATORS_GROUP))

        shelter, _ = Shelter.objects.get_or_create(
            name="Sofia Animal Shelter",
            defaults={"city": sofia, "address": "Bogrov str. 1, Sofia", "phone": "+359 2 123 4567",
                      "description": "Municipal shelter accepting lost and stray animals."},
        )
        shelter.staff.add(staff)

        features = list(DistinctiveFeature.objects.all())
        rng = random.Random(42)
        now = timezone.now()
        for index, (kind, name, species, breed, color, description) in enumerate(PETS):
            lat = sofia.latitude + Decimal(rng.uniform(-0.04, 0.04)).quantize(Decimal("0.000001"))
            lng = sofia.longitude + Decimal(rng.uniform(-0.06, 0.06)).quantize(Decimal("0.000001"))
            report, created = PetReport.objects.get_or_create(
                owner=owners[index % 2], pet_name=name, color=color,
                defaults=dict(
                    kind=kind, species=Species.objects.get(name=species), breed=breed,
                    description=description, city=sofia, latitude=lat, longitude=lng,
                    last_seen_at=now - timedelta(days=index + 1, hours=rng.randint(0, 12)),
                ),
            )
            if not created:
                continue
            report.features.set(rng.sample(features, 2))
            for step in range(rng.randint(0, 3)):
                Sighting.objects.create(
                    report=report, reporter=owners[(index + 1) % 2],
                    latitude=lat + Decimal(0.003 * (step + 1)).quantize(Decimal("0.000001")),
                    longitude=lng + Decimal(0.004 * (step + 1)).quantize(Decimal("0.000001")),
                    seen_at=report.last_seen_at + timedelta(hours=6 * (step + 1)),
                    note=f"Saw it near the bus stop (#{step + 1}).",
                )
        self._happy_endings(staff, shelter)
        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready. Log in as demo_maria / demo_shelter / demo_moderator with '{DEMO_PASSWORD}'."
        ))

    @staticmethod
    def _happy_endings(staff: User, shelter: Shelter) -> None:
        luna = PetReport.objects.filter(owner__username__startswith="demo_", pet_name="Luna").first()
        if luna and luna.is_active:
            luna.mark_reunited(REUNION_STORY)
        found_dog = PetReport.objects.filter(
            owner__username__startswith="demo_", kind=PetReport.Kind.FOUND, species__name="Dog"
        ).first()
        if found_dog:
            found_dog.verify(staff)
            ShelterIntake.objects.get_or_create(
                shelter=shelter, report=found_dog,
                defaults={"received_by": staff, "received_at": timezone.now() - timedelta(hours=5),
                          "notes": "Healthy, no microchip."},
            )

    @staticmethod
    def _user(username, first, last, city) -> User:
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"first_name": first, "last_name": last, "email": f"{username}@example.com"},
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
            user.profile.home_city = city
            user.profile.save()
            user.profile.subscribed_cities.add(city)
        return user

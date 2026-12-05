from django.core.management.base import BaseCommand

from accounts.roles import GROUP_PERMISSIONS, sync_groups


class Command(BaseCommand):
    help = "Create or update the 'Shelter Staff' and 'Moderators' groups and their permissions."

    def handle(self, *args, **options):
        sync_groups(verbosity=options["verbosity"])
        for name, perms in GROUP_PERMISSIONS.items():
            self.stdout.write(self.style.SUCCESS(f"✓ {name}: {len(perms)} permissions"))

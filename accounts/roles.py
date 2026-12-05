from django.apps import apps as global_apps
from django.contrib.auth.management import create_permissions

GROUP_PERMISSIONS: dict[str, list[str]] = {
    "Shelter Staff": [
        "reports.view_petreport",
        "reports.verify_petreport",
        "sightings.view_sighting",
        "shelters.view_shelter",
        "shelters.change_shelter",
        "shelters.view_shelterintake",
        "shelters.add_shelterintake",
        "shelters.change_shelterintake",
        "shelters.delete_shelterintake",
    ],
    "Moderators": [
        "accounts.view_user",
        "accounts.view_profile",
        "locations.view_city",
        "locations.add_city",
        "locations.change_city",
        "reports.view_petreport",
        "reports.change_petreport",
        "reports.delete_petreport",
        "reports.verify_petreport",
        "reports.view_reportphoto",
        "reports.delete_reportphoto",
        "reports.view_species",
        "reports.add_species",
        "reports.change_species",
        "reports.view_distinctivefeature",
        "reports.add_distinctivefeature",
        "reports.change_distinctivefeature",
        "sightings.view_sighting",
        "sightings.change_sighting",
        "sightings.delete_sighting",
        "shelters.view_shelter",
        "shelters.add_shelter",
        "shelters.change_shelter",
        "shelters.view_shelterintake",
    ],
}


def sync_groups(apps=global_apps, verbosity: int = 0) -> None:
    for app_config in apps.get_app_configs():
        create_permissions(app_config, verbosity=verbosity)

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    for group_name, perm_labels in GROUP_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        permissions = []
        for label in perm_labels:
            app_label, codename = label.split(".", 1)
            try:
                permissions.append(
                    Permission.objects.get(
                        content_type__app_label=app_label, codename=codename
                    )
                )
            except Permission.DoesNotExist:
                if verbosity:
                    print(f"  ! permission {label} not found – skipped")
        group.permissions.set(permissions)

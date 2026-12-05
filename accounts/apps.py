from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _sync_groups_after_migrate(sender, **kwargs):
    from .roles import sync_groups

    sync_groups()


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Accounts & profiles"

    def ready(self):
        from . import signals

        post_migrate.connect(
            _sync_groups_after_migrate,
            sender=self,
            dispatch_uid="accounts_sync_groups",
        )

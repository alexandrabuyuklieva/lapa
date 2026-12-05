from django.contrib import admin

from .models import Sighting


@admin.register(Sighting)
class SightingAdmin(admin.ModelAdmin):
    list_display = ("report", "reporter", "seen_at", "created_at")
    list_filter = ("report__city",)
    search_fields = ("note", "report__pet_name", "reporter__username")
    autocomplete_fields = ("report", "reporter")

from django.contrib import admin

from .models import City


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "latitude", "longitude", "default_zoom")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}

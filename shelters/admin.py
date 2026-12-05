from django.contrib import admin

from .models import Shelter, ShelterIntake


class ShelterIntakeInline(admin.TabularInline):
    model = ShelterIntake
    extra = 0
    autocomplete_fields = ("report", "received_by")


@admin.register(Shelter)
class ShelterAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "phone", "staff_count")
    list_filter = ("city",)
    search_fields = ("name", "address")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("staff",)
    inlines = (ShelterIntakeInline,)

    @admin.display(description="Staff")
    def staff_count(self, obj: Shelter) -> int:
        return obj.staff.count()


@admin.register(ShelterIntake)
class ShelterIntakeAdmin(admin.ModelAdmin):
    list_display = ("report", "shelter", "received_at", "released")
    list_filter = ("shelter", "released")
    autocomplete_fields = ("report", "shelter", "received_by")

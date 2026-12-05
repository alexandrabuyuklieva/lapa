from django.contrib import admin, messages

from .models import DistinctiveFeature, PetReport, ReportPhoto, Species


class ReportPhotoInline(admin.TabularInline):
    model = ReportPhoto
    extra = 0


@admin.register(Species)
class SpeciesAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(DistinctiveFeature)
class DistinctiveFeatureAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(PetReport)
class PetReportAdmin(admin.ModelAdmin):
    list_display = (
        "title", "kind", "species", "city", "status", "is_verified", "owner", "created_at",
    )
    list_filter = ("kind", "status", "is_verified", "species", "city")
    search_fields = ("pet_name", "breed", "color", "description", "owner__username")
    date_hierarchy = "created_at"
    filter_horizontal = ("features",)
    readonly_fields = ("created_at", "updated_at", "verified_by", "reunited_at", "archived_at")
    autocomplete_fields = ("owner",)
    inlines = (ReportPhotoInline,)
    actions = ("verify_reports", "archive_reports")

    @admin.action(description="Verify selected reports", permissions=["verify"])
    def verify_reports(self, request, queryset):
        for report in queryset:
            report.verify(request.user)
        self.message_user(request, f"{queryset.count()} report(s) verified.", messages.SUCCESS)

    @admin.action(description="Archive selected active reports", permissions=["change"])
    def archive_reports(self, request, queryset):
        count = 0
        for report in queryset.active():
            report.archive()
            count += 1
        self.message_user(request, f"{count} report(s) archived.", messages.SUCCESS)

    def has_verify_permission(self, request) -> bool:
        return request.user.has_perm("reports.verify_petreport")

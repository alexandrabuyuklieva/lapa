from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Profile, User


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    filter_horizontal = ("subscribed_cities",)
    extra = 0


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "role_list")
    list_filter = BaseUserAdmin.list_filter + ("groups",)

    @admin.display(description="Groups")
    def role_list(self, obj: User) -> str:
        return ", ".join(group.name for group in obj.groups.all()) or "—"

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("groups")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "home_city", "receive_daily_digest")
    list_filter = ("home_city", "receive_daily_digest")
    search_fields = ("user__username", "user__email")
    filter_horizontal = ("subscribed_cities",)
    autocomplete_fields = ("user",)

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Lapa administration"
admin.site.site_title = "Lapa admin"
admin.site.index_title = "Lost & Found Pets"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("cities/", include("locations.urls")),
    path("reports/", include("reports.urls")),
    path("sightings/", include("sightings.urls")),
    path("shelters/", include("shelters.urls")),
    path("stories/", include("stories.urls")),
    path("api/", include("api.urls")),
    path("api/auth/", include("rest_framework.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

from django.conf import settings


def site_context(request):
    return {
        "SITE_NAME": "Lapa",
        "SITE_TAGLINE": "Helping lost pets find their way home",
        "SITE_URL": settings.SITE_URL,
    }

from django import template
from django.utils import timezone

from locations.models import City

register = template.Library()

STATUS_BADGES = {
    "active": "text-bg-warning",
    "reunited": "text-bg-success",
    "archived": "text-bg-secondary",
}
KIND_BADGES = {"lost": "text-bg-danger", "found": "text-bg-info"}


@register.simple_tag(takes_context=True)
def query_transform(context, **kwargs) -> str:
    params = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()


@register.simple_tag(takes_context=True)
def active_nav(context, url_prefix: str) -> str:
    path = context["request"].path
    if url_prefix == "/":
        return "active" if path == "/" else ""
    return "active" if path.startswith(url_prefix) else ""


@register.inclusion_tag("partials/status_badges.html")
def report_badges(report):
    return {
        "report": report,
        "kind_class": KIND_BADGES.get(report.kind, "text-bg-light"),
        "status_class": STATUS_BADGES.get(report.status, "text-bg-light"),
    }


@register.inclusion_tag("partials/report_card.html", takes_context=True)
def report_card(context, report, show_owner: bool = True):
    return {"report": report, "show_owner": show_owner, "request": context.get("request")}


@register.filter
def initials(user) -> str:
    if not user:
        return "?"
    full_name = user.get_full_name().strip()
    if full_name:
        return "".join(part[0] for part in full_name.split()[:2]).upper()
    return user.username[:1].upper()


@register.filter
def days_missing(value) -> int:
    if not value:
        return 0
    return max((timezone.now() - value).days, 0)


@register.filter
def field_type(bound_field) -> str:
    return bound_field.field.widget.__class__.__name__


@register.filter
def can_edit(obj, user) -> bool:
    check = getattr(obj, "can_be_edited_by", None)
    return bool(check and check(user))


@register.filter
def can_delete(obj, user) -> bool:
    check = getattr(obj, "can_be_deleted_by", None)
    return bool(check and check(user))


@register.inclusion_tag("partials/map_picker.html")
def map_picker(form, center=None, zoom: int = 14, city_field: str = "city"):
    city_centers = {}
    if city_field in form.fields:
        city_centers = {
            str(city.pk): [float(city.latitude), float(city.longitude), city.default_zoom]
            for city in City.objects.all()
        }
    lat, lng = getattr(center, "coordinates", None) or (None, None)
    picker_id = f"{form.prefix or 'form'}-map-picker"
    return {
        "form": form,
        "lat": lat,
        "lng": lng,
        "zoom": zoom,
        "city_input_id": form[city_field].id_for_label if city_field in form.fields else "",
        "city_centers": city_centers,
        "picker_id": picker_id,
        "cities_script_id": f"{picker_id}-cities",
    }

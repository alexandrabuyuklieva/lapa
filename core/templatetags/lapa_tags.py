from django import template
from django.utils import timezone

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

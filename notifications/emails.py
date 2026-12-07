from collections.abc import Iterable

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.template.loader import render_to_string


def absolute_url(path: str) -> str:
    return f"{settings.SITE_URL}{path}"


def build_message(template: str, context: dict, recipient: str) -> EmailMultiAlternatives:
    context = {
        "SITE_NAME": "Lapa",
        "SITE_URL": settings.SITE_URL,
        "settings_url": absolute_url("/accounts/me/edit/"),
        **context,
    }
    subject = render_to_string(f"emails/{template}_subject.txt", context).strip()
    text_body = render_to_string(f"emails/{template}.txt", context)
    html_body = render_to_string(f"emails/{template}.html", context)
    message = EmailMultiAlternatives(
        subject=" ".join(subject.split()),
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient],
    )
    message.attach_alternative(html_body, "text/html")
    return message


def send_templated(template: str, messages: Iterable[tuple[str, dict]]) -> int:
    batch = [build_message(template, context, email) for email, context in messages if email]
    if not batch:
        return 0
    with get_connection() as connection:
        return connection.send_messages(batch) or 0

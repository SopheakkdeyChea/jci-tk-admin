"""
Short alerts to a Telegram group when someone uses a public form.

Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env. With either empty, nothing is sent.
Only a name and the kind of form go into the message, never phone numbers, emails or free text.
A failure is logged (without the token) and never affects the visitor's form.
"""
import json
import logging
import threading
import urllib.error
import urllib.request
from html import escape

from django.conf import settings
from django.db import transaction
from django.utils import timezone

log = logging.getLogger(__name__)


def enabled():
    return bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID)


def _post(text):
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    body = json.dumps({
        "chat_id": settings.TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True,
    }).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310 (fixed https address)
        response.read()


def _deliver(text):
    try:
        _post(text)
    except urllib.error.HTTPError as error:
        log.warning("Telegram alert not sent: HTTP %s", error.code)  # the address holds the token: not logged
    except Exception as error:  # network down, timeout, and so on
        log.warning("Telegram alert not sent: %s", type(error).__name__)


def send_alert(text):
    """Sends after the database save is committed, in the background so the form answers at once."""
    if not enabled():
        return
    transaction.on_commit(lambda: threading.Thread(target=_deliver, args=(text,), daemon=True).start())


def _when(moment):
    local = timezone.localtime(moment)
    return f"{local.day} {local:%b %Y}, {local.hour % 12 or 12}:{local:%M} {local:%p}"


def _message(title, lines, moment, path, action, extra_links=()):
    rows = [f"<b>{title}</b>", ""]
    rows += [f"{label}: {escape(value)}" for label, value in lines if value]
    rows.append(f"Received: {_when(moment)}")
    rows.append("")
    rows += [f'<a href="{url}">{label}</a>' for label, url in extra_links]
    rows.append(f'<a href="{settings.ADMIN_FRONTEND_URL}{path}">{action}</a>')
    return "\n".join(rows)


def alert_registration(registration):
    send_alert(_message(
        "🆕 New Event Registration",
        [("Event", registration.event.title), ("Name", registration.full_name)],
        registration.created_at, f"/registrations?event={registration.event_id}", "Open in admin portal",
        extra_links=[("View event", f"{settings.PUBLIC_SITE_URL}/register?event={registration.event_id}")],
    ))


def alert_application(application):
    send_alert(_message(
        "🆕 New Membership Application",
        [("Applicant", application.full_name), ("Type", application.applicant_type), ("Yearly fee", f"${application.fee}" if application.fee is not None else "")],
        application.created_at, f"/applications?open={application.id}", "Review application",
    ))


def alert_enquiry(enquiry):
    send_alert(_message(
        "🆕 New Sponsor Enquiry",
        [("Organisation", enquiry.company), ("Contact person", enquiry.contact_person), ("Type of support", enquiry.support_type)],
        enquiry.created_at, "/sponsors?view=enquiries", "Open in admin portal",
    ))


def alert_contact(message):
    send_alert(_message(
        "💬 New Message from the Contact page",
        [("From", message.name)],
        message.created_at, "/messages", "Read in admin portal",
    ))

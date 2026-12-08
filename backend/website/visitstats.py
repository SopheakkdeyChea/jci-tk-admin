"""
Anonymous details about visits: where from, on what, which pages, how long.

Only counters are stored (one row per day, kind and label). No IP address, no cookie value and no visitor id
ever reach the database, so nobody can be picked out of these numbers.
"""
import re
from urllib.parse import urlparse

from django.db import connection
from django.db.models import Count

from . import models

# What the website's own server may send with a visit. Anything outside these lists is dropped or put under "Other".
DEVICES = {"phone", "tablet", "computer"}
BROWSERS = {"Chrome", "Safari", "Firefox", "Edge", "Opera", "Samsung Internet", "Facebook app", "Instagram app", "TikTok app"}
SYSTEMS = {"Android", "iOS", "Windows", "macOS", "Linux", "ChromeOS"}
CONTINENTS = {"AF", "AN", "AS", "EU", "NA", "OC", "SA"}
SCREENS = ("0-399", "400-767", "768-1199", "1200+")
EVENT_TYPES = ("page", "click", "time")

TIME_BUCKETS = (  # (up to seconds, label), in the order the admin shows them
    (10, "Under 10 seconds"), (30, "10 to 30 seconds"), (60, "30 to 60 seconds"),
    (180, "1 to 3 minutes"), (600, "3 to 10 minutes"), (None, "Over 10 minutes"),
)

SOURCES = (  # host ends with -> name shown in the admin
    (("facebook.com", "fb.com", "fb.me", "messenger.com"), "Facebook"),
    (("instagram.com",), "Instagram"),
    (("t.me", "telegram.org", "telegram.me"), "Telegram"),
    (("youtube.com", "youtu.be"), "YouTube"),
    (("tiktok.com",), "TikTok"),
    (("linkedin.com", "lnkd.in"), "LinkedIn"),
    (("twitter.com", "x.com", "t.co"), "X (Twitter)"),
    (("whatsapp.com", "wa.me"), "WhatsApp"),
    (("line.me",), "LINE"),
    (("bing.com",), "Bing"),
    (("duckduckgo.com",), "DuckDuckGo"),
)

# Kinds whose labels come from outside; each gets at most this many different labels per day.
OPEN_KINDS = ("city", "region", "network", "timezone", "source", "page", "click")
DAILY_LABEL_CAP = 300

K = models.VisitStat.Kind


def _text(value, limit=60):
    text = re.sub(r"[\x00-\x1f\x7f<>]", "", str(value or "")).strip()
    return text[:limit]


def source_name(value, own_host=""):
    """'https://l.facebook.com/x?y' -> Facebook. Empty, or our own site -> Direct."""
    host = (urlparse(value if "//" in str(value) else f"//{value}").hostname or "").lower().removeprefix("www.")
    if not host or (own_host and host == own_host.lower().removeprefix("www.")):
        return "Direct"
    if host.startswith("google.") or ".google." in host:
        return "Google"
    for hosts, name in SOURCES:
        if any(host == h or host.endswith("." + h) for h in hosts):
            return name
    return host[:60]


def page_path(value):
    path = str(value or "").split("?")[0].split("#")[0].strip()
    path = "/" + path.strip("/")
    return path[:80] if re.fullmatch(r"/[A-Za-z0-9/_.%~-]*", path) else ""


def time_bucket(seconds):
    try:
        seconds = float(seconds)
    except (TypeError, ValueError):
        return ""
    if seconds < 1 or seconds > 6 * 3600:  # nothing, or a tab left open all day
        return ""
    return next(label for limit, label in TIME_BUCKETS if limit is None or seconds < limit)


def visit_labels(data, country):
    """The (kind, label) pairs one visit adds, from the request body."""
    place = lambda name: f"{name}, {country}" if country != models.VisitDay.UNKNOWN else name
    found = []

    def add(kind, label):
        if label:
            found.append((kind, label))

    city, region = _text(data.get("city")), _text(data.get("region"))
    add(K.CITY, place(city) if city else "")
    add(K.REGION, place(region) if region else "")
    continent = str(data.get("continent", "")).upper()
    add(K.CONTINENT, continent if continent in CONTINENTS else "")
    zone = _text(data.get("timezone"), 40)
    add(K.TIMEZONE, zone if re.fullmatch(r"[A-Za-z_]+(/[A-Za-z0-9_+-]+){0,2}", zone) else "")
    add(K.NETWORK, _text(data.get("network")))
    device = str(data.get("device", "")).lower()
    add(K.DEVICE, device if device in DEVICES else "")
    browser, system = str(data.get("browser", "")), str(data.get("os", ""))
    add(K.BROWSER, browser if browser in BROWSERS else "Other")
    add(K.SYSTEM, system if system in SYSTEMS else "Other")
    language = re.split(r"[-_]", str(data.get("language", "")).lower())[0][:3]
    add(K.LANGUAGE, language if re.fullmatch(r"[a-z]{2,3}", language) else "")
    screen = str(data.get("screen", ""))
    add(K.SCREEN, screen if screen in SCREENS else "")
    add(K.SOURCE, source_name(data.get("referrer", ""), data.get("own_host", "")))
    returning = data.get("returning")
    add(K.VISITOR, "Returning" if returning is True else "New" if returning is False else "")
    return found


def event_label(kind, value):
    if kind == "page":
        return page_path(value)
    if kind == "click":
        text = str(value or "").lower()
        return text if re.fullmatch(r"[a-z0-9_-]{1,40}", text) else ""
    if kind == "time":
        return time_bucket(value)
    return ""


def count_all(day, pairs):
    """Adds one to each (kind, label) of the day, creating rows as needed. New labels of open kinds stop at a daily cap."""
    pairs = list(dict.fromkeys(pairs))
    if not pairs:
        return
    existing = set(models.VisitStat.objects.filter(date=day, kind__in={k for k, _ in pairs}).values_list("kind", "label"))
    used = {r["kind"]: r["n"] for r in models.VisitStat.objects.filter(date=day, kind__in=OPEN_KINDS).values("kind").annotate(n=Count("id"))}
    keep = []
    for kind, label in pairs:
        if (kind, label) not in existing and kind in OPEN_KINDS:
            if used.get(kind, 0) >= DAILY_LABEL_CAP:
                continue
            used[kind] = used.get(kind, 0) + 1
        keep.append((kind, label))
    table = connection.ops.quote_name(models.VisitStat._meta.db_table)
    sql = (f"INSERT INTO {table} (date, kind, label, count) VALUES (%s, %s, %s, 1) "
           f"ON CONFLICT (date, kind, label) DO UPDATE SET count = {table}.count + 1")
    with connection.cursor() as cursor:
        cursor.executemany(sql, [(day, kind, label) for kind, label in keep])

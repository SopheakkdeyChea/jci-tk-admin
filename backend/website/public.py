"""
Endpoints for the public website: no login.
The three POST endpoints accept exactly the field names the public React forms send.
"""
import hmac
import re

from django.conf import settings
from django.db import transaction
from django.db.models import F, Sum
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import serializers
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from membership.fees import fee_for, fee_info
from membership.models import APPLICANT_TYPES, STUDENT, MembershipApplication

from . import models, telegram, visitstats
from .images import resized
from .serializers import (BoardMemberSerializer, NewsSerializer, PresidentMessageSerializer, ProjectSerializer,
                          SiteSettingsSerializer, SponsorSerializer, MemberStorySerializer, AboutPageSerializer, AboutMilestoneSerializer)


class Public:
    authentication_classes = []
    permission_classes = [AllowAny]


class ConsentSerializer(serializers.Serializer):
    consent = serializers.CharField(required=True, error_messages={"required": "Please tick the consent box."})

    def validate_consent(self, value):
        if value.lower() not in ("on", "true", "1", "yes"):
            raise serializers.ValidationError("Please tick the consent box.")
        return value


def text(max_length=120, required=False):
    return serializers.CharField(max_length=max_length, required=required, allow_blank=not required, default=serializers.empty if required else "")


class RegistrationForm(ConsentSerializer):
    event_id = serializers.IntegerField(required=False)
    event_title = text(200)
    full_name = text(required=True)
    phone_number = text(40, required=True)
    email = serializers.EmailField()
    company_or_school = text(160)
    you_are = text(40)
    notes_or_special = text(2000)


class MembershipForm(ConsentSerializer):
    full_name = text(required=True)
    name_in_khmer = text()
    date_of_birth = serializers.DateField()
    phone_number = text(40, required=True)
    email = serializers.EmailField()
    you_are = serializers.ChoiceField(choices=APPLICANT_TYPES, required=False, default="Other")
    school_or_company = text(160)
    occupation_company = text(160)  # older name of the same field, still accepted
    area_that_interests = text(80)
    why_do_you = text(3000)

    def validate_date_of_birth(self, value):
        if value >= timezone.localdate():
            raise serializers.ValidationError("Check the date of birth.")
        return value

    def validate(self, data):
        data["organisation"] = (data.get("school_or_company") or data.get("occupation_company") or "").strip()
        if data["you_are"] == STUDENT and not data["organisation"]:
            raise serializers.ValidationError({"school_or_company": "Enter your school or university."})
        return data


class SponsorForm(ConsentSerializer):
    company_or_organisation = text(160, required=True)
    contact_person = text(required=True)
    position = text()
    phone_number = text(40, required=True)
    email = serializers.EmailField()
    type_of_support = text(60)
    message = text(3000)
    logo = serializers.ImageField(
        required=True, validators=[models.check_image_size],
        error_messages={"required": "Please add your logo.", "invalid_image": "The logo must be a PNG, JPG or WebP picture."},
    )

    def validate_logo(self, file):
        if (getattr(file.image, "format", "") or "").upper() not in ("PNG", "JPEG", "WEBP"):
            raise serializers.ValidationError("The logo must be a PNG, JPG or WebP picture.")
        return file


class ContactForm(ConsentSerializer):
    name = text(required=True)
    email = serializers.EmailField()
    phone_number = text(40)
    message = text(3000, required=True)


class PublicForm(Public, APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "public_forms"
    form = None

    def post(self, request):
        form = self.form(data=request.data)
        form.is_valid(raise_exception=True)
        extra = self.save(form.validated_data) or {}
        return Response({"detail": "Received. Thank you.", **extra}, status=201)


class RegisterForEvent(PublicForm):
    form = RegistrationForm

    @transaction.atomic
    def save(self, data):
        events = models.Event.objects.select_for_update().filter(status="Published", date__gte=timezone.localdate())
        if data.get("event_id"):
            event = events.filter(pk=data["event_id"]).first()
        else:
            event = events.filter(title__iexact=data["event_title"]).order_by("date").first()
        if not event:
            raise serializers.ValidationError({"event_title": ["This event is not open for registration."]})
        if event.registrations.filter(email__iexact=data["email"]).exclude(status="Cancelled").exists():
            raise serializers.ValidationError({"email": ["You are already registered for this event with this email."]})
        if event.seats_taken() >= event.capacity:
            raise serializers.ValidationError({"detail": "Sorry, this event is full."})
        price = event.price_for(data["you_are"])  # copied now, so a later price change does not change this registration
        registration = models.Registration.objects.create(
            event=event, full_name=data["full_name"], phone=data["phone_number"], email=data["email"],
            organisation=data["company_or_school"], attendee_type=data["you_are"], notes=data["notes_or_special"],
            amount=price, payment_status=models.PaymentStatus.AWAITING if price else models.PaymentStatus.FREE,
        )
        telegram.alert_registration(registration)
        return {"reference": registration.code}  # for the ticket shown after registering


class ApplyForMembership(PublicForm):
    form = MembershipForm

    def save(self, data):
        application = MembershipApplication.objects.create(
            full_name=data["full_name"], name_kh=data["name_in_khmer"], dob=data["date_of_birth"],
            phone=data["phone_number"], email=data["email"],
            applicant_type=data["you_are"], organisation=data["organisation"],
            occupation=", ".join(part for part in (data["you_are"], data["organisation"]) if part),
            fee=fee_for(data["you_are"]),  # worked out now, so a later change in Settings does not change this application
            interest=data["area_that_interests"], reason=data["why_do_you"],
        )
        telegram.alert_application(application)


class SponsorEnquiryCreate(PublicForm):
    form = SponsorForm

    def save(self, data):
        enquiry = models.SponsorEnquiry.objects.create(
            company=data["company_or_organisation"], contact_person=data["contact_person"], position=data["position"],
            phone=data["phone_number"], email=data["email"], support_type=data["type_of_support"], message=data["message"],
            logo=data["logo"],
        )
        telegram.alert_enquiry(enquiry)


class ContactMessageCreate(PublicForm):
    form = ContactForm

    def save(self, data):
        message = models.ContactMessage.objects.create(
            name=data["name"], email=data["email"], phone=data["phone_number"], message=data["message"],
        )
        telegram.alert_contact(message)


class Health(Public, APIView):
    """For an uptime monitor. Plain /api/health/ only wakes the web server and never touches the database, so pinging it
    every few minutes does not keep Neon's database running (its free plan counts hours awake).
    /api/health/?db=1 also checks that the database answers."""
    throttle_classes = []

    def get(self, request):
        body = {"status": "ok"}
        if request.query_params.get("db") == "1":
            from django.db import connection
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                body["database"] = "ok"
            except Exception:
                return Response({"status": "error", "database": "down"}, status=503, headers={"Cache-Control": "no-store"})
        return Response(body, headers={"Cache-Control": "no-store"})


class PublicList(Public, ListAPIView):
    pagination_class = None


def public_events(request=None):
    """Published events with the seats still free and the album. How many people signed up is not shown, only what is left."""
    rows = models.Event.objects.filter(status="Published").prefetch_related("photos").annotate(
        taken=Count("registrations", filter=~Q(registrations__status="Cancelled"))
    )
    absolute = (lambda f: request.build_absolute_uri(f.url)) if request else (lambda f: f.url)
    return [
        {"id": e.id, "title": e.title, "title_kh": e.title_kh, "date": e.date.isoformat(),
         "time": e.time.strftime("%H:%M") if e.time else None, "venue": e.venue, "venue_kh": e.venue_kh, "category": e.category,
         "description": e.description, "description_kh": e.description_kh, "link": e.link, "map_url": e.map_url, "video_url": e.video_url, "sample": e.sample, "full": e.taken >= e.capacity,
         "spots_left": max(e.capacity - e.taken, 0),
         "ticket_price": str(e.price) if e.price else None,
         "member_price": None if e.member_price is None else str(e.member_price),
         "student_price": None if e.student_price is None else str(e.student_price),
         "photos": [{"thumb": resized(absolute(p.image), 600), "url": resized(absolute(p.image), 1600)} for p in e.photos.all()],
         "image": absolute(e.image) if e.image else None}
        for e in rows.order_by("date", "id")
    ]


MAX_PUBLIC_BANNERS = 5


def public_banners(request):
    """Banners that are on and inside their dates, at most five. Nothing private is included."""
    today = timezone.localdate()
    rows = models.Banner.objects.filter(active=True).filter(
        Q(start_date__isnull=True) | Q(start_date__lte=today), Q(end_date__isnull=True) | Q(end_date__gte=today)
    )[:MAX_PUBLIC_BANNERS]
    def pictures(b):
        files = [b.image] + ([b.image2, b.image3] if b.style == "spotlight" else [])
        width = {"spotlight": 900, "rings": 1100}.get(b.style, 1600)  # portraits are shown small, wide photos fill the screen
        return [resized(request.build_absolute_uri(f.url), width) for f in files if f]

    return [
        {"id": b.id, "image": pictures(b)[0], "images": pictures(b), "focus": b.focus, "style": b.style,
         "title": b.title, "title_kh": b.title_kh, "subtitle": b.subtitle, "subtitle_kh": b.subtitle_kh,
         "button_text": b.button_text, "button_text_kh": b.button_text_kh, "button_link": b.button_link}
        for b in rows
    ]


def public_settings():
    data = dict(SiteSettingsSerializer(models.SiteSettings.load()).data)
    data.pop("membership_fee", None)
    data["membership"] = fee_info()  # the price shown on the join form
    return data


def public_visitors():
    """The countries that visited, most visits first. None while the admin keeps this switched off."""
    if not models.SiteSettings.load().show_visitors:
        return None
    rows = (models.VisitDay.objects.exclude(country=models.VisitDay.UNKNOWN)
            .values("country").annotate(total=Sum("count")).order_by("-total", "country"))
    codes = [r["country"] for r in rows]
    return {"count": len(codes), "countries": codes[:12]}


def public_about(request):
    about = AboutPageSerializer(models.AboutPage.load(), context={"request": request}).data
    data = dict(about)
    data["team_photo"] = resized(about.get("team_photo"), 1400)
    data["milestones"] = AboutMilestoneSerializer(models.AboutMilestone.objects.all(), many=True).data
    return data


class PublicEvents(Public, APIView):
    def get(self, request):
        return Response(public_events(request))


class PublicContent(Public, APIView):
    """Everything the public website shows, in one request."""

    def get(self, request):
        context = {"request": request}  # makes picture addresses absolute
        messages = models.PresidentMessage.objects.filter(status="Published").select_related("year")
        data = {
            "today": timezone.localdate().isoformat(),
            "events": public_events(request),
            "banners": public_banners(request),
            "projects": ProjectSerializer(models.Project.objects.all(), many=True, context=context).data,
            "news": NewsSerializer(models.News.objects.filter(status="Published"), many=True, context=context).data,
            "board_years": list(models.BoardYear.objects.values_list("year", flat=True)),
            "board": BoardMemberSerializer(models.BoardMember.objects.select_related("year"), many=True, context=context).data,
            "president_messages": PresidentMessageSerializer(messages, many=True).data,
            "sponsors": SponsorSerializer(models.Sponsor.objects.filter(shown=True), many=True, context=context).data,
            "stories": MemberStorySerializer(models.MemberStory.objects.filter(shown=True), many=True, context=context).data,
            "settings": public_settings(),
            "about": public_about(request),
            "visitors": public_visitors(),
        }
        # smaller, lighter copies of the pictures: the website shows them small, so full-size files only slow it down
        for key, field, width in (("events", "image", 900), ("projects", "image", 900), ("news", "image", 900),
                                  ("board", "photo", 480), ("sponsors", "logo", 440), ("stories", "photo", 240)):
            for row in data[key]:
                row[field] = resized(row.get(field), width)
        response = Response(data)
        response["Cache-Control"] = "no-cache"  # a saved change shows on the next page load
        return response


class PublicProjects(PublicList):
    queryset = models.Project.objects.all()
    serializer_class = ProjectSerializer


class PublicNews(PublicList):
    queryset = models.News.objects.filter(status="Published")
    serializer_class = NewsSerializer


class PublicSponsors(PublicList):
    queryset = models.Sponsor.objects.filter(shown=True)
    serializer_class = SponsorSerializer


class PublicBoard(PublicList):
    serializer_class = BoardMemberSerializer

    def get_queryset(self):
        rows = models.BoardMember.objects.select_related("year")
        year = self.request.query_params.get("year", "")
        return rows.filter(year__year=year) if year.isdigit() else rows


class PublicPresidentMessage(Public, APIView):
    def get(self, request):
        rows = models.PresidentMessage.objects.filter(status="Published").order_by("-year__year")
        year = request.query_params.get("year", "")
        if year.isdigit():
            rows = rows.filter(year__year=year)
        row = rows.first()
        return Response(PresidentMessageSerializer(row).data if row else None)


class PublicSettings(Public, APIView):
    def get(self, request):
        return Response(public_settings())


class IngestKeyMixin:
    """Visit counting is called by the website's own server. When VISIT_INGEST_KEY is set it must send it in
    X-Visit-Key, so nobody can fill the numbers with made-up data. Without a key the endpoints still work but are
    rate-limited per address."""

    throttle_scope = "visits"

    def get_throttles(self):
        return [] if settings.VISIT_INGEST_KEY else [ScopedRateThrottle()]

    def key_ok(self, request):
        key = settings.VISIT_INGEST_KEY
        return not key or hmac.compare_digest(request.headers.get("X-Visit-Key", ""), key)


class RecordVisit(IngestKeyMixin, Public, APIView):
    """One call per visit: the country (Cloudflare knows it) and, optionally, anonymous details about the visit."""

    def post(self, request):
        if not self.key_ok(request):
            return Response(status=status.HTTP_403_FORBIDDEN)
        data = request.data if isinstance(request.data, dict) else {}
        code = str(data.get("country", "")).strip().upper()
        if not re.fullmatch(r"[A-Z]{2}", code) or code in ("XX", "T1"):  # XX = no data, T1 = Tor
            code = models.VisitDay.UNKNOWN
        day = timezone.localdate()
        with transaction.atomic():
            row, created = models.VisitDay.objects.get_or_create(date=day, country=code, defaults={"count": 1})
            if not created:
                models.VisitDay.objects.filter(pk=row.pk).update(count=F("count") + 1)
            visitstats.count_all(day, visitstats.visit_labels(data, code))
        return Response(status=status.HTTP_204_NO_CONTENT)


class RecordVisitEvent(IngestKeyMixin, Public, APIView):
    """A page viewed, a button clicked, or how long a visit lasted: {"type": "page" | "click" | "time", "value": ...}."""

    def post(self, request):
        if not self.key_ok(request):
            return Response(status=status.HTTP_403_FORBIDDEN)
        data = request.data if isinstance(request.data, dict) else {}
        kind = data.get("type")
        label = visitstats.event_label(kind, data.get("value")) if kind in visitstats.EVENT_TYPES else ""
        if label:
            visitstats.count_all(timezone.localdate(), [(kind, label)])
        return Response(status=status.HTTP_204_NO_CONTENT)

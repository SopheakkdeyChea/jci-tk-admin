from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Case, Count, IntegerField, Max, Q, Sum, Value, When
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import AreaPermission, IsAdministrator
from config.api import AdminViewSet, csv_response
from membership.models import Member, MembershipApplication, Payment

from . import models, serializers, visitstats


class ContentViewSet(AdminViewSet):
    permission_classes = [AreaPermission]
    area = "content"


class BoardYearViewSet(ContentViewSet):
    queryset = models.BoardYear.objects.annotate(member_count=Count("members")).order_by("-year")
    serializer_class = serializers.BoardYearSerializer
    status_field = None
    pagination_class = None
    http_method_names = ["get", "post", "delete", "head", "options"]

    def create(self, request, *args, **kwargs):
        """Without a body this adds the year after the newest one."""
        if not request.data.get("year"):
            newest = models.BoardYear.objects.aggregate(y=Max("year"))["y"]
            year = (newest or timezone.localdate().year - 1) + 1
            try:
                row = models.BoardYear.objects.create(year=year)
            except IntegrityError:
                return Response({"detail": f"{year} already exists."}, status=400)
            return Response({"id": row.id, "year": row.year, "member_count": 0}, status=201)
        return super().create(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if self.get_object().members.exists():
            return Response({"detail": "Remove the members of this year first."}, status=409)
        return super().destroy(request, *args, **kwargs)


class BoardMemberViewSet(ContentViewSet):
    queryset = models.BoardMember.objects.select_related("year")
    serializer_class = serializers.BoardMemberSerializer
    status_field = None
    search_fields = ("name", "name_kh", "role")
    filter_params = {"year": "year__year"}


class PresidentMessageView(APIView):
    """GET/PATCH ?year=2026. PATCH takes "action": "publish" or "draft"."""

    permission_classes = [AreaPermission]
    area = "content"

    def _year(self, request):
        value = request.query_params.get("year")
        if value and value.isdigit():
            return get_object_or_404(models.BoardYear, year=value)
        # default: the newest year that has members
        year = models.BoardYear.objects.filter(members__isnull=False).order_by("-year").first()
        return year or get_object_or_404(models.BoardYear.objects.order_by("-year")[:1])

    def _message(self, year):
        message = models.PresidentMessage.objects.filter(year=year).first()
        if message:
            return message
        president = year.members.filter(role__icontains="President").exclude(role__icontains="Vice").exclude(role__icontains="Past").first()
        return models.PresidentMessage(year=year, president=president)

    def get(self, request):
        return Response(serializers.PresidentMessageSerializer(self._message(self._year(request))).data)

    def patch(self, request):
        message = self._message(self._year(request))
        mode = request.data.get("action")
        if mode not in ("publish", "draft"):
            return Response({"detail": 'Send "action": "publish" or "draft".'}, status=400)
        serializer = serializers.PresidentMessageSerializer(message, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        president = data.get("president", message.president)
        if president and president.year_id != message.year_id:
            return Response({"president": ["Choose a member of that board year."]}, status=400)
        if mode == "publish":
            head, body = data.get("head_en", message.head_en), data.get("body_en", message.body_en)
            if not head.strip() or not body.strip():
                return Response({"detail": "Add the English headline and message before publishing."}, status=400)
        serializer.save(status=models.PublishStatus.PUBLISHED if mode == "publish" else models.PublishStatus.DRAFT)
        return Response(serializer.data)


class EventViewSet(AdminViewSet):
    queryset = models.Event.objects.annotate(
        registered=Count("registrations", filter=~Q(registrations__status="Cancelled"))
    ).order_by("date", "id")
    serializer_class = serializers.EventSerializer
    permission_classes = [AreaPermission]
    area = "events"
    search_fields = ("title", "title_kh", "venue")

    def filter_queryset(self, queryset):
        # upcoming events first (soonest at the top), then past ones
        past = Case(When(date__lt=timezone.localdate(), then=Value(1)), default=Value(0), output_field=IntegerField())
        return super().filter_queryset(queryset).order_by(past, "date", "id")


class EventPhotoViewSet(AdminViewSet):
    """The pictures of one event's album: GET ?event=ID, POST (event, image), DELETE."""

    queryset = models.EventPhoto.objects.all()
    serializer_class = serializers.EventPhotoSerializer
    permission_classes = [AreaPermission]
    area = "events"
    status_field = None
    filter_params = {"event": "event_id"}


class RegistrationViewSet(AdminViewSet):
    queryset = models.Registration.objects.select_related("event")
    serializer_class = serializers.RegistrationSerializer
    permission_classes = [AreaPermission]
    area = "events"
    search_fields = ("full_name", "email", "phone", "organisation", "event__title", "code")
    filter_params = {"event": "event_id", "payment": "payment_status"}

    def _set_payment(self, request, pk, status):
        registration = self.get_object()
        if registration.amount is None:
            return Response({"detail": "This registration is free, so there is no payment to change."}, status=400)
        registration.payment_status = status
        registration.paid_at = timezone.now() if status == models.PaymentStatus.PAID else None
        registration.save(update_fields=["payment_status", "paid_at", "updated_at"])
        return Response(self.get_serializer(registration).data)

    @action(detail=True, methods=["post"], url_path="mark-paid")
    def mark_paid(self, request, pk=None):
        """For money received outside the website: cash at the door or a bank transfer."""
        return self._set_payment(request, pk, models.PaymentStatus.PAID)

    @action(detail=True, methods=["post"], url_path="mark-unpaid")
    def mark_unpaid(self, request, pk=None):
        return self._set_payment(request, pk, models.PaymentStatus.AWAITING)

    @action(detail=False)
    def export(self, request):
        rows = self.filter_queryset(self.get_queryset())
        return csv_response(
            "registrations.csv",
            ["Reference", "Event", "Date", "Name", "Phone", "Email", "Company / school", "Type", "Status", "Payment", "Amount (USD)", "Paid at", "Notes"],
            ([r.code, r.event.title, r.event.date, r.full_name, r.phone, r.email, r.organisation, r.attendee_type, r.status,
              r.payment_status, r.amount if r.amount is not None else "", timezone.localtime(r.paid_at).strftime("%Y-%m-%d %H:%M") if r.paid_at else "", r.notes]
             for r in rows),
        )


class ProjectViewSet(ContentViewSet):
    queryset = models.Project.objects.all()
    serializer_class = serializers.ProjectSerializer
    search_fields = ("title", "title_kh")


class NewsViewSet(ContentViewSet):
    queryset = models.News.objects.all()
    serializer_class = serializers.NewsSerializer
    search_fields = ("title", "title_kh")


class BannerViewSet(ContentViewSet):
    queryset = models.Banner.objects.all()
    serializer_class = serializers.BannerSerializer
    status_field = None
    search_fields = ("title", "title_kh", "subtitle")


class AboutMilestoneViewSet(ContentViewSet):
    queryset = models.AboutMilestone.objects.all()
    serializer_class = serializers.AboutMilestoneSerializer
    status_field = None
    search_fields = ("label", "text")


class AboutPageView(APIView):
    permission_classes = [AreaPermission]
    area = "content"

    def get(self, request):
        return Response(serializers.AboutPageSerializer(models.AboutPage.load(), context={"request": request}).data)

    def patch(self, request):
        serializer = serializers.AboutPageSerializer(models.AboutPage.load(), data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class SponsorViewSet(AdminViewSet):
    queryset = models.Sponsor.objects.all()
    serializer_class = serializers.SponsorSerializer
    permission_classes = [AreaPermission]
    area = "sponsors"
    status_field = None
    search_fields = ("name",)


class MemberStoryViewSet(AdminViewSet):
    queryset = models.MemberStory.objects.all()
    serializer_class = serializers.MemberStorySerializer
    permission_classes = [AreaPermission]
    area = "content"
    status_field = None
    search_fields = ("name", "quote")


class SponsorEnquiryViewSet(AdminViewSet):
    queryset = models.SponsorEnquiry.objects.all()
    serializer_class = serializers.SponsorEnquirySerializer
    permission_classes = [AreaPermission]
    area = "sponsors"
    search_fields = ("company", "contact_person")

    def _set(self, value):
        enquiry = self.get_object()
        enquiry.status = value
        enquiry.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(enquiry).data)

    @action(detail=True, methods=["post"])
    def contacted(self, request, pk=None):
        return self._set(models.EnquiryStatus.CONTACTED)

    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        return self._set(models.EnquiryStatus.DECLINED)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def convert(self, request, pk=None):
        """Approve the enquiry and add a hidden sponsor with the logo that came with it."""
        enquiry = models.SponsorEnquiry.objects.select_for_update().get(pk=self.get_object().pk)
        tier = enquiry.support_type if enquiry.support_type in models.SponsorTier.values else models.SponsorTier.IN_KIND
        sponsor = models.Sponsor.objects.filter(name__iexact=enquiry.company).first()
        if not sponsor:
            sponsor = models.Sponsor.objects.create(name=enquiry.company, tier=tier, shown=False, logo=enquiry.logo)
        elif not sponsor.logo and enquiry.logo:
            sponsor.logo = enquiry.logo
            sponsor.save(update_fields=["logo", "updated_at"])
        enquiry.status = models.EnquiryStatus.APPROVED
        enquiry.save(update_fields=["status", "updated_at"])
        return Response(serializers.SponsorSerializer(sponsor, context={"request": request}).data)


class ContactMessageViewSet(AdminViewSet):
    """Messages from the Contact page: read them, mark them replied, delete them. They cannot be added or edited here."""

    queryset = models.ContactMessage.objects.all()
    serializer_class = serializers.ContactMessageSerializer
    permission_classes = [AreaPermission]
    area = "content"
    search_fields = ("name", "email", "message")
    http_method_names = ["get", "post", "delete", "head", "options"]

    def create(self, request, *args, **kwargs):
        return Response({"detail": "Messages come from the website."}, status=405)

    def _set(self, value):
        message = self.get_object()
        message.status = value
        message.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(message).data)

    @action(detail=True, methods=["post"])
    def replied(self, request, pk=None):
        return self._set(models.MessageStatus.REPLIED)

    @action(detail=True, methods=["post"], url_path="mark-new")
    def mark_new(self, request, pk=None):
        return self._set(models.MessageStatus.NEW)


class SettingsView(APIView):
    permission_classes = [IsAdministrator]

    def get(self, request):
        return Response(serializers.SiteSettingsSerializer(models.SiteSettings.load()).data)

    def patch(self, request):
        serializer = serializers.SiteSettingsSerializer(models.SiteSettings.load(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class DashboardView(APIView):
    """Only returns the figures the signed-in role is allowed to see."""

    def get(self, request):
        areas = request.user.areas()
        today = timezone.localdate()
        data = {"stats": [], "applications": None, "next_events": None, "todos": [], "badges": {}}

        def stat(key, label, value, link):
            data["stats"].append({"key": key, "label": label, "value": value, "link": link})

        if "members" in areas:
            new = MembershipApplication.objects.filter(status="New").count()
            stat("applications", "New applications", new, "/applications")
            data["badges"]["applications"] = new
            latest_applications = MembershipApplication.objects.values("id", "full_name", "created_at", "status")[:5]
            data["applications"] = [{**row, "created_at": timezone.localtime(row["created_at"])} for row in latest_applications]
            if new:
                data["todos"].append({"text": f"Review {new} new application{'s' if new > 1 else ''}", "link": "/applications?status=New"})
        if "events" in areas:
            upcoming = models.Event.objects.filter(status="Published", date__gte=today).order_by("date", "id")
            pending = models.Registration.objects.filter(status="Pending").count()
            stat("events", "Upcoming events", upcoming.count(), "/events")
            stat("registrations", "Registrations to confirm", pending, "/registrations")
            data["badges"]["registrations"] = pending
            data["next_events"] = [
                {"id": e.id, "title": e.title, "date": e.date, "registered": e.seats_taken(), "capacity": e.capacity}
                for e in upcoming[:3]
            ]
        if "sponsors" in areas:
            enquiries = models.SponsorEnquiry.objects.filter(status="New").count()
            stat("enquiries", "Sponsor enquiries", enquiries, "/sponsors?view=enquiries")
            data["badges"]["sponsors"] = enquiries
        if "members" in areas:
            stat("members", "Active members", Member.objects.filter(status="Active").count(), "/members")
        if "payments" in areas:
            total = Payment.objects.filter(status="Paid").aggregate(t=Sum("amount"))["t"] or 0
            stat("fees", "Fees received", f"${total:,.2f}".replace(".00", ""), "/payments")
        if "content" in areas:
            data["badges"]["messages"] = models.ContactMessage.objects.filter(status="New").count()
            latest = models.BoardYear.objects.filter(members__isnull=False).order_by("-year").first()
            if latest and not models.PresidentMessage.objects.filter(year=latest, status="Published").exists():
                data["todos"].insert(0, {"text": "Write and publish the President’s message", "link": "/president-message"})
            empty = list(models.BoardYear.objects.filter(members__isnull=True).values_list("year", flat=True))
            if empty:
                data["todos"].append({"text": "Add members for " + ", ".join(map(str, empty)), "link": f"/board?year={empty[0]}"})
        return Response(data)


class VisitorsView(APIView):
    """Visits per country for the last 7, 30, 90 or 365 days, plus the same length of time before it."""

    permission_classes = [IsAdministrator]
    PERIODS = (7, 30, 90, 365)

    def get(self, request):
        try:
            days = int(request.query_params.get("days", 30))
        except ValueError:
            days = 30
        days = days if days in self.PERIODS else 30
        today = timezone.localdate()
        start = today - timedelta(days=days - 1)
        before = start - timedelta(days=days)
        rows = models.VisitDay.objects.filter(date__gte=start, date__lte=today)

        by_country = rows.values("country").annotate(total=Sum("count")).order_by("-total", "country")
        total = sum(r["total"] for r in by_country)
        countries = [{"code": r["country"], "count": r["total"], "share": round(r["total"] * 100 / total, 1) if total else 0} for r in by_country]

        per_day = {r["date"]: r["total"] for r in rows.values("date").annotate(total=Sum("count"))}
        daily = [{"date": (start + timedelta(days=i)).isoformat(), "count": per_day.get(start + timedelta(days=i), 0)} for i in range(days)]

        previous = models.VisitDay.objects.filter(date__gte=before, date__lt=start).aggregate(t=Sum("count"))["t"] or 0
        known = [c for c in countries if c["code"] != models.VisitDay.UNKNOWN]
        return Response({
            "days": days, "total": total, "previous_total": previous,
            "country_count": len(known), "countries": countries, "daily": daily,
            "details": self.details(start, today),
        })

    TOP = 10

    def details(self, start, end):
        """Per kind, the labels with their counts (top 10; time on site and new/returning in full), most common first.
        Shares are of that kind's own total, since pages, clicks and times are counted per event, not per visit."""
        rows = (models.VisitStat.objects.filter(date__gte=start, date__lte=end)
                .values("kind", "label").annotate(n=Sum("count")))
        grouped = {}
        for r in rows:
            grouped.setdefault(r["kind"], []).append((r["label"], r["n"]))
        order = {label: i for i, (_, label) in enumerate(visitstats.TIME_BUCKETS)}
        result = {}
        for kind in models.VisitStat.Kind.values:
            items = grouped.get(kind, [])
            total = sum(n for _, n in items)
            if kind == "time":
                items.sort(key=lambda x: order.get(x[0], 99))
            else:
                items.sort(key=lambda x: (-x[1], x[0]))
                if kind != "visitor":
                    items = items[:self.TOP]
            result[kind] = {"total": total, "items": [
                {"label": label, "count": n, "share": round(n * 100 / total, 1) if total else 0} for label, n in items]}
        return result

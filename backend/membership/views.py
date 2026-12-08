from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.permissions import AreaPermission
from config.api import AdminViewSet, csv_response
from website.models import SiteSettings

from .models import ApplicationStatus, Member, MembershipApplication, Payment, PaymentStatus
from .serializers import ApplicationSerializer, MemberSerializer, PaymentSerializer


class MemberViewSet(AdminViewSet):
    queryset = Member.objects.all()
    serializer_class = MemberSerializer
    permission_classes = [AreaPermission]
    area = "members"
    search_fields = ("name", "name_kh", "phone", "email")

    @action(detail=False)
    def export(self, request):
        rows = self.filter_queryset(self.get_queryset())
        return csv_response(
            "members.csv",
            ["Name", "Khmer name", "Phone", "Email", "Date of birth", "Occupation", "Joined", "Status"],
            ([m.name, m.name_kh, m.phone, m.email, m.dob, m.occupation, m.joined, m.status] for m in rows),
        )


class ApplicationViewSet(AdminViewSet):
    queryset = MembershipApplication.objects.all()
    serializer_class = ApplicationSerializer
    permission_classes = [AreaPermission]
    area = "members"
    search_fields = ("full_name", "name_kh", "phone", "email", "occupation", "organisation")
    http_method_names = ["get", "post", "delete", "head", "options"]

    def create(self, request, *args, **kwargs):
        return Response({"detail": "Applications come from the website form."}, status=405)

    def _decide(self, value):
        application = self.get_object()
        if application.status == ApplicationStatus.APPROVED:
            return Response({"detail": "This application is already approved."}, status=400)
        application.status = value
        application.save(update_fields=["status"])
        return Response(self.get_serializer(application).data)

    @action(detail=True, methods=["post"])
    def interview(self, request, pk=None):
        return self._decide(ApplicationStatus.INTERVIEW)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._decide(ApplicationStatus.REJECTED)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def approve(self, request, pk=None):
        """Approve and add to Members (or link the member with the same email)."""
        application = MembershipApplication.objects.select_for_update().get(pk=self.get_object().pk)
        if not application.member_id:
            member = Member.objects.filter(email__iexact=application.email).first()
            if not member:
                member = Member.objects.create(
                    name=application.full_name, name_kh=application.name_kh, phone=application.phone,
                    email=application.email, dob=application.dob, occupation=application.occupation,
                    joined=timezone.localdate(),
                )
            application.member = member
        application.status = ApplicationStatus.APPROVED
        application.save(update_fields=["status", "member"])
        return Response(self.get_serializer(application).data)


class PaymentViewSet(AdminViewSet):
    queryset = Payment.objects.select_related("member")
    serializer_class = PaymentSerializer
    permission_classes = [AreaPermission]
    area = "payments"
    search_fields = ("member__name",)

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)

        def total(value):
            return Payment.objects.filter(status=value).aggregate(t=Sum("amount"))["t"] or 0

        response.data["totals"] = {"received": total(PaymentStatus.PAID), "waiting": total(PaymentStatus.PENDING)}
        return response

    @action(detail=False, url_path="member-options")
    def member_options(self, request):
        """Names only, so a Treasurer can record a payment without access to member details."""
        return Response(list(Member.objects.values("id", "name")))

    @action(detail=False)
    def defaults(self, request):
        return Response({"membership_fee": SiteSettings.load().membership_fee})

    @action(detail=True, methods=["post"], url_path="mark-paid")
    def mark_paid(self, request, pk=None):
        payment = self.get_object()
        payment.status = PaymentStatus.PAID
        payment.save(update_fields=["status"])
        return Response(self.get_serializer(payment).data)

    @action(detail=False)
    def export(self, request):
        rows = self.filter_queryset(self.get_queryset())
        return csv_response(
            "payments.csv",
            ["Date", "Member", "For", "Amount (USD)", "Method", "Status"],
            ([p.date, p.member.name, p.kind, p.amount, p.method, p.status] for p in rows),
        )

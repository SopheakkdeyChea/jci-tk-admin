from django.core.validators import MinValueValidator
from django.db import models


class MemberStatus(models.TextChoices):
    ACTIVE = "Active"
    EXPIRED = "Expired"
    INACTIVE = "Inactive"


class Member(models.Model):
    name = models.CharField(max_length=120)
    name_kh = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=40)
    email = models.EmailField(blank=True)
    dob = models.DateField(null=True, blank=True)
    occupation = models.CharField(max_length=160, blank=True)
    joined = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=MemberStatus.choices, default=MemberStatus.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


# The "You are" choices on the membership form. Only a student gets the student discount.
APPLICANT_TYPES = ["Student", "Company staff", "Government officer", "Business owner", "Freelancer", "Other"]
STUDENT = "Student"


class ApplicationStatus(models.TextChoices):
    NEW = "New"
    INTERVIEW = "Interview"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class MembershipApplication(models.Model):
    full_name = models.CharField(max_length=120)
    name_kh = models.CharField(max_length=120, blank=True)
    dob = models.DateField(null=True, blank=True)
    phone = models.CharField(max_length=40)
    email = models.EmailField()
    occupation = models.CharField(max_length=160, blank=True)
    applicant_type = models.CharField(max_length=30, blank=True, help_text="Student, Company staff and so on")
    organisation = models.CharField(max_length=160, blank=True, help_text="School, university or company")
    fee = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, help_text="Yearly fee in USD, worked out when the form was sent")
    interest = models.CharField(max_length=80, blank=True)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=ApplicationStatus.choices, default=ApplicationStatus.NEW)
    member = models.ForeignKey(Member, null=True, blank=True, on_delete=models.SET_NULL, related_name="applications")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class PaymentKind(models.TextChoices):
    MEMBERSHIP = "Membership fee"
    EVENT = "Event fee"
    DONATION = "Donation"


class PaymentMethod(models.TextChoices):
    KHQR = "KHQR"
    CASH = "Cash"
    BANK = "Bank transfer"


class PaymentStatus(models.TextChoices):
    PAID = "Paid"
    PENDING = "Pending"


class Payment(models.Model):
    """A record of money received. No online payment is taken."""

    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="payments")
    kind = models.CharField(max_length=20, choices=PaymentKind.choices, default=PaymentKind.MEMBERSHIP)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)], help_text="USD")
    method = models.CharField(max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.KHQR)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.PAID)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

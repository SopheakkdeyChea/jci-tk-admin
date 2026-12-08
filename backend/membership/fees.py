from decimal import ROUND_HALF_UP, Decimal

from website.models import SiteSettings

from .models import STUDENT


def fee_for(applicant_type, settings=None):
    """The yearly fee for this kind of applicant, from Settings. Students get the student discount."""
    settings = settings or SiteSettings.load()
    fee = Decimal(settings.membership_fee)
    if applicant_type == STUDENT:
        fee = fee * (100 - settings.student_discount_percent) / 100
    return fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def fee_info(settings=None):
    """What the public form needs to show the price."""
    settings = settings or SiteSettings.load()
    return {
        "fee": str(fee_for("", settings)), "student_fee": str(fee_for(STUDENT, settings)),
        "student_discount_percent": settings.student_discount_percent,
    }

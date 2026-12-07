from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def invitation_link(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    return f"{settings.ADMIN_FRONTEND_URL}/set-password/{uid}/{default_token_generator.make_token(user)}"


def send_invitation(user):
    """Email the link. Returns (link, sent) so the admin can share it by hand if mail fails."""
    link = invitation_link(user)
    try:
        send_mail(
            "Your JCI Toul Kork admin account",
            f"Hello {user.name},\n\nSet your password here:\n{link}\n\nThe link expires in 3 days.",
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
        return link, bool(settings.EMAIL_BACKEND.endswith("smtp.EmailBackend"))
    except Exception:
        return link, False

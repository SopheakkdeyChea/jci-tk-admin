from django.contrib.auth import password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from website.images import resized

from .models import User, UserStatus


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        attrs[self.username_field] = attrs.get(self.username_field, "").strip().lower()
        return super().validate(attrs)


class MeSerializer(serializers.ModelSerializer):
    areas = serializers.SerializerMethodField()
    photo = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "areas", "photo"]

    def get_areas(self, user):
        return user.areas()

    def get_photo(self, user):
        if not user.photo:
            return None
        url = user.photo.url
        request = self.context.get("request")
        return resized(request.build_absolute_uri(url) if request and url.startswith("/") else url, 160)


class ProfileSerializer(serializers.ModelSerializer):
    """What a signed-in person may change about themselves."""

    class Meta:
        model = User
        fields = ["name", "photo"]
        extra_kwargs = {"photo": {"allow_null": True}}


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "name", "email", "role", "status"]

    def validate_email(self, value):
        value = value.strip().lower()
        others = User.objects.exclude(pk=getattr(self.instance, "pk", None))
        if others.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate(self, attrs):
        user = self.instance
        role = attrs.get("role", getattr(user, "role", None))
        status = attrs.get("status", getattr(user, "status", UserStatus.INVITED))
        if status == UserStatus.ACTIVE and (not user or not user.has_usable_password()):
            raise serializers.ValidationError({"status": "A user becomes Active after setting a password."})
        if user and user.is_administrator and user.status == UserStatus.ACTIVE:
            losing = role != "Administrator" or status != UserStatus.ACTIVE
            others = User.objects.filter(role="Administrator", status=UserStatus.ACTIVE).exclude(pk=user.pk)
            if losing and not others.exists():
                raise serializers.ValidationError({"role": "Keep at least one active Administrator."})
        return attrs


class SetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        invalid = serializers.ValidationError({"detail": "This link is not valid or has expired."})
        try:
            user = User.objects.get(pk=urlsafe_base64_decode(attrs["uid"]).decode())
        except (User.DoesNotExist, ValueError, UnicodeDecodeError):
            raise invalid
        if not user.is_active or not default_token_generator.check_token(user, attrs["token"]):
            raise invalid
        try:
            password_validation.validate_password(attrs["password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages})
        attrs["user"] = user
        return attrs

    def save(self):
        user = self.validated_data["user"]
        user.set_password(self.validated_data["password"])
        user.status = UserStatus.ACTIVE
        user.save(update_fields=["password", "status"])
        return user

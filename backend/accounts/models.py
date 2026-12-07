from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models

from website.models import check_image_size


class Role(models.TextChoices):
    ADMINISTRATOR = "Administrator"
    EDITOR = "Editor"
    MEMBERSHIP_OFFICER = "Membership officer"
    TREASURER = "Treasurer"


class Area(models.TextChoices):
    CONTENT = "content", "Website content"
    EVENTS = "events", "Events and registrations"
    MEMBERS = "members", "Members and applications"
    PAYMENTS = "payments", "Payments"
    SPONSORS = "sponsors", "Sponsors"
    # Users, roles and settings are always Administrator only.


class UserStatus(models.TextChoices):
    INVITED = "Invited"
    ACTIVE = "Active"
    INACTIVE = "Inactive"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra):
        extra.update(role=Role.ADMINISTRATOR, status=UserStatus.ACTIVE, is_staff=True, is_superuser=True)
        return self.create_user(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=120)
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.EDITOR)
    status = models.CharField(max_length=10, choices=UserStatus.choices, default=UserStatus.INVITED)
    photo = models.ImageField(upload_to="users/", blank=True, validators=[check_image_size])
    is_staff = models.BooleanField(default=False)  # access to /django-admin/ only
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.email

    @property
    def is_active(self):
        return self.status != UserStatus.INACTIVE

    @property
    def is_administrator(self):
        return self.role == Role.ADMINISTRATOR

    def areas(self):
        if self.is_administrator:
            return [a.value for a in Area]
        return list(RolePermission.objects.filter(role=self.role).values_list("area", flat=True))


class RolePermission(models.Model):
    """A row means: this role may manage this area."""

    role = models.CharField(max_length=30, choices=Role.choices)
    area = models.CharField(max_length=20, choices=Area.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["role", "area"], name="unique_role_area")]

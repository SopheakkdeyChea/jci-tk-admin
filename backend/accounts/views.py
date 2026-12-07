from django.db import transaction
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from config.api import AdminViewSet

from .invitations import send_invitation
from .models import Area, Role, RolePermission, User, UserStatus
from .permissions import IsAdministrator
from .serializers import LoginSerializer, MeSerializer, ProfileSerializer, SetPasswordSerializer, UserSerializer


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


class MeView(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        """Name and photo only. Role, email and status are changed by an administrator."""
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(MeSerializer(request.user, context={"request": request}).data)


class SetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = SetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Password saved. You can sign in now."})


class UserViewSet(AdminViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdministrator]
    search_fields = ("name", "email")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.create_user(
            email=serializer.validated_data["email"],
            name=serializer.validated_data["name"],
            role=serializer.validated_data.get("role", Role.EDITOR),
            status=UserStatus.INVITED,
        )
        link, sent = send_invitation(user)
        data = {**self.get_serializer(user).data, "invite_url": link, "email_sent": sent}
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def invite(self, request, pk=None):
        user = self.get_object()
        if not user.is_active:
            return Response({"detail": "This user is inactive."}, status=400)
        link, sent = send_invitation(user)
        return Response({"invite_url": link, "email_sent": sent})

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user == request.user:
            return Response({"detail": "You cannot delete your own account."}, status=400)
        active_admins = User.objects.filter(role=Role.ADMINISTRATOR, status=UserStatus.ACTIVE).exclude(pk=user.pk)
        if user.is_administrator and not active_admins.exists():
            return Response({"detail": "Keep at least one active Administrator."}, status=400)
        return super().destroy(request, *args, **kwargs)


class RolePermissionView(APIView):
    permission_classes = [IsAdministrator]

    def _payload(self):
        granted = set(RolePermission.objects.values_list("role", "area"))
        return {
            "roles": [r.value for r in Role],
            "areas": [
                {
                    "key": area.value,
                    "label": area.label,
                    "roles": {r.value: r == Role.ADMINISTRATOR or (r.value, area.value) in granted for r in Role},
                }
                for area in Area
            ],
        }

    def get(self, request):
        return Response(self._payload())

    @transaction.atomic
    def patch(self, request):
        role, area, allowed = (request.data.get(k) for k in ("role", "area", "allowed"))
        if role not in Role.values or area not in Area.values or not isinstance(allowed, bool):
            return Response({"detail": "Send role, area and allowed (true or false)."}, status=400)
        if role == Role.ADMINISTRATOR:
            return Response({"detail": "Administrator always has full access."}, status=400)
        if allowed:
            RolePermission.objects.get_or_create(role=role, area=area)
        else:
            RolePermission.objects.filter(role=role, area=area).delete()
        return Response(self._payload())

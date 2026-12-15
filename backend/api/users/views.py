import logging

from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .auth import REFRESH_COOKIE, clear_auth_cookies, set_auth_cookies
from .models import MyUser
from .permissions import IsAdminOrHead, IsAdminRole
from .selectors import users_visible_to
from .serializers import CreateUserSerializer, LoginSerializer, UpdateUserSerializer, UserSerializer

log = logging.getLogger(__name__)

# What each role may change on a user. Admin: everything below. Others: only harmless profile fields.
ADMIN_FIELDS = ("email", "first_name", "last_name", "phone", "company", "is_active", "role", "reporting_to")
HEAD_FIELDS = ("email", "first_name", "last_name", "phone", "is_active")  # on their own agents
SELF_FIELDS = ("email", "first_name", "last_name", "phone")


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []  # a stale/expired cookie must not block a new login
    throttle_scope = "login"  # slows down password guessing (rate in settings)

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, username=serializer.validated_data["username"], password=serializer.validated_data["password"])
        if user is None:  # Django's backend also refuses inactive users
            # Same answer for "no such user" and "wrong password": do not reveal which usernames exist.
            return Response({"detail": "Invalid username or password."}, status=status.HTTP_401_UNAUTHORIZED)
        response = Response({"user": UserSerializer(user).data})
        set_auth_cookies(response, user=user)
        return response


class RefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []

    def post(self, request):
        raw = request.COOKIES.get(REFRESH_COOKIE)
        fail = Response({"detail": "Session expired."}, status=status.HTTP_401_UNAUTHORIZED)
        if not raw:
            return fail
        try:
            refresh = RefreshToken(raw)
            user = MyUser.objects.get(pk=refresh["user_id"], is_active=True)  # a deactivated user cannot keep refreshing
        except (TokenError, MyUser.DoesNotExist, KeyError):
            clear_auth_cookies(fail)
            return fail
        response = Response({"user": UserSerializer(user).data})
        set_auth_cookies(response, refresh=refresh)
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []

    def post(self, request):
        response = Response(status=status.HTTP_204_NO_CONTENT)
        clear_auth_cookies(response)  # note: tokens are not blacklisted; the access token dies on its own within 15 min
        return response


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class AllUsersView(generics.ListAPIView):
    permission_classes = [IsAdminOrHead]
    serializer_class = UserSerializer

    def get_queryset(self):
        qs = users_visible_to(self.request.user).select_related("reporting_to").order_by("id")
        role = self.request.query_params.get("role")
        return qs.filter(role=role) if role in MyUser.Role.values else qs


class SubordinatesView(generics.ListAPIView):
    permission_classes = [IsAdminOrHead]
    serializer_class = UserSerializer

    def get_queryset(self):
        qs = MyUser.objects.filter(role=MyUser.Role.AGENT).select_related("reporting_to").order_by("id")
        user = self.request.user
        return qs if user.role == MyUser.Role.ADMIN else qs.filter(reporting_to=user)


class _CreateUserView(generics.CreateAPIView):
    role: str = ""

    def create(self, request, *args, **kwargs):
        serializer = CreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        password = data.pop("password")
        data["reporting_to"] = self.boss_for(request, data.get("reporting_to"))
        boss = data["reporting_to"]
        if boss is not None and boss.company_id and request.user.role != MyUser.Role.ADMIN:
            data["company"] = boss.company  # a head's agents belong to the head's company
        elif boss is not None and boss.company_id and not data.get("company"):
            data["company"] = boss.company
        user = MyUser(role=self.role, **data)
        user.set_password(password)
        user.save()
        log.info("user %s created by %s with role %s", user.pk, request.user.pk, self.role)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

    def boss_for(self, request, requested):
        raise NotImplementedError


class CreateAgentView(_CreateUserView):
    permission_classes = [IsAdminOrHead]
    role = MyUser.Role.AGENT

    def boss_for(self, request, requested):
        # A head can only create agents for THEMSELVES, whatever the request says. Admin chooses (or leaves empty).
        return request.user if request.user.role == MyUser.Role.HEAD else requested


class CreateHeadView(_CreateUserView):
    permission_classes = [IsAdminRole]
    role = MyUser.Role.HEAD

    def boss_for(self, request, requested):
        return None  # heads report to nobody


class UserDetailView(APIView):
    def get_target(self, request, pk):
        return get_object_or_404(users_visible_to(request.user).select_related("reporting_to"), pk=pk)  # 404, not 403

    def allowed_fields(self, actor: MyUser, target: MyUser):
        if actor.role == MyUser.Role.ADMIN:
            return ADMIN_FIELDS
        if actor.pk == target.pk:
            return SELF_FIELDS
        if actor.role == MyUser.Role.HEAD:
            return HEAD_FIELDS
        return ()

    def get(self, request, pk):
        return Response(UserSerializer(self.get_target(request, pk)).data)

    def patch(self, request, pk):
        target = self.get_target(request, pk)
        allowed = self.allowed_fields(request.user, target)
        forbidden = set(request.data) - set(allowed)
        if forbidden:  # say it loudly: silently ignoring a field would hide a privilege-escalation attempt
            return Response({"detail": f"You cannot change: {', '.join(sorted(forbidden))}."}, status=status.HTTP_403_FORBIDDEN)
        if request.user.pk == target.pk and "is_active" in request.data:
            return Response({"detail": "You cannot deactivate yourself."}, status=status.HTTP_403_FORBIDDEN)
        serializer = UpdateUserSerializer(target, data=request.data, partial=True, allowed=allowed)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(target).data)

    def delete(self, request, pk):
        if request.user.role != MyUser.Role.ADMIN:
            return Response({"detail": "Only admins can delete users."}, status=status.HTTP_403_FORBIDDEN)
        target = self.get_target(request, pk)
        if target.pk == request.user.pk:
            return Response({"detail": "You cannot delete yourself."}, status=status.HTTP_403_FORBIDDEN)
        # Soft delete: calls are business data (FK is PROTECT), so we deactivate instead of erasing history.
        target.is_active = False
        target.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)

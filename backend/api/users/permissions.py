from rest_framework.permissions import BasePermission

from .models import MyUser


class IsAdminRole(BasePermission):
    message = "Only admins can do this."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == MyUser.Role.ADMIN)


class IsAdminOrHead(BasePermission):
    message = "Only admins and heads of department can do this."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.role in (MyUser.Role.ADMIN, MyUser.Role.HEAD))

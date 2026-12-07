from rest_framework.permissions import BasePermission

from users.models import MyUser


class IsAgent(BasePermission):
    message = "Only agents can upload calls."

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.role == MyUser.Role.AGENT)

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import MyUser


class UserSerializer(serializers.ModelSerializer):
    """Output only. A whitelist: never the password hash, permissions or last_login."""
    reporting_to_name = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(source="date_joined", read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True, default=None)

    class Meta:
        model = MyUser
        fields = ("id", "username", "email", "first_name", "last_name", "phone", "role", "company", "company_name", "reporting_to", "reporting_to_name", "is_active", "created_at")
        read_only_fields = fields

    def get_reporting_to_name(self, obj):
        boss = obj.reporting_to
        return f"{boss.first_name} {boss.last_name}".strip() or boss.username if boss else None


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


def _check_boss(boss: MyUser | None) -> MyUser | None:
    if boss is not None and boss.role != MyUser.Role.HEAD:
        raise serializers.ValidationError("reporting_to must be a head of department.")
    return boss


class CreateUserSerializer(serializers.ModelSerializer):
    """Input for creating an agent or a head. `role` is NOT a field: the endpoint decides it (no mass-assignment)."""
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = MyUser
        fields = ("username", "email", "password", "first_name", "last_name", "phone", "company", "reporting_to")
        extra_kwargs = {"email": {"required": True, "allow_blank": False}}

    def validate_password(self, value):
        validate_password(value)  # Django's validators: length, common passwords, numeric-only...
        return value

    def validate_reporting_to(self, boss):
        return _check_boss(boss)


class UpdateUserSerializer(serializers.ModelSerializer):
    """Which fields may change depends on WHO is asking: see `fields_for` and the view."""

    class Meta:
        model = MyUser
        fields = ("email", "first_name", "last_name", "phone", "company", "is_active", "role", "reporting_to")

    def __init__(self, *args, allowed: tuple[str, ...] = (), **kwargs):
        super().__init__(*args, **kwargs)
        for name in set(self.fields) - set(allowed):
            self.fields.pop(name)

    def validate_reporting_to(self, boss):
        return _check_boss(boss)

    def validate(self, attrs):
        role = attrs.get("role", self.instance.role if self.instance else None)
        if role != MyUser.Role.AGENT and attrs.get("reporting_to"):
            raise serializers.ValidationError({"reporting_to": "Only agents report to a head of department."})
        if role != MyUser.Role.AGENT and "role" in attrs and self.instance and self.instance.reporting_to_id:
            attrs["reporting_to"] = None  # promoted agent leaves the hierarchy instead of keeping a stale boss
        return attrs

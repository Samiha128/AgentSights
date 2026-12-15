from rest_framework import serializers

from .models import Company


class CompanySerializer(serializers.ModelSerializer):
    """Read and write. `employees` and `status` are computed, so the frontend gets the shape it already draws."""

    employees = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    phone = serializers.CharField(source="phone_number", read_only=True)

    class Meta:
        model = Company
        fields = ("id", "name", "industry", "address", "phone_number", "phone", "purpose", "is_active", "employees", "status", "created_at")
        read_only_fields = ("id", "employees", "status", "phone", "created_at")

    def get_employees(self, obj):
        # `employees_count` is annotated by the list view (one query for all rows); fall back for a single object.
        count = getattr(obj, "employees_count", None)
        return count if count is not None else obj.members.filter(is_active=True).count()

    def get_status(self, obj):
        return "active" if obj.is_active else "inactive"

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name is required.")
        return value

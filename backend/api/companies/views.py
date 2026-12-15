from django.db.models import Count, Q
from rest_framework import generics, status
from rest_framework.response import Response

from users.permissions import IsAdminRole

from .models import Company
from .serializers import CompanySerializer


def _with_counts():
    return Company.objects.annotate(employees_count=Count("members", filter=Q(members__is_active=True)))


class CompanyListView(generics.ListAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = CompanySerializer

    def get_queryset(self):
        return _with_counts().order_by("name")


class CompanyCreateView(generics.CreateAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = CompanySerializer


class CompanyDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = CompanySerializer
    http_method_names = ["get", "patch", "delete", "head", "options"]  # no PUT: one way to update

    def get_queryset(self):
        return _with_counts()

    def destroy(self, request, *args, **kwargs):
        company = self.get_object()
        if company.members.exists():
            # Users keep their history, so refuse instead of silently detaching them.
            return Response({"detail": "This company still has users. Reassign or deactivate them first."}, status=status.HTTP_409_CONFLICT)
        company.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

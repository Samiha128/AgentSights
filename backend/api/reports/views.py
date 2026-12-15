from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import MyUser
from users.selectors import users_visible_to

from .models import Report
from .serializers import GenerateReportSerializer, ReportListSerializer, ReportSerializer
from .services import ReportError, generate_report


def reports_visible_to(user):
    """The ONE place that decides who reads which report (same idea as calls_visible_to)."""
    return Report.objects.select_related("agent").filter(agent__in=users_visible_to(user))


class GenerateReportView(APIView):
    def post(self, request):
        serializer = GenerateReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        agent_id = data.get("agent_id", request.user.pk)
        # Visibility first: someone else's agent is a 404, not a 403 (we do not confirm that the id exists).
        agent = get_object_or_404(users_visible_to(request.user), pk=agent_id)
        if request.user.role == MyUser.Role.AGENT and agent.pk != request.user.pk:
            return Response({"detail": "You can only generate your own reports."}, status=status.HTTP_403_FORBIDDEN)
        if agent.role != MyUser.Role.AGENT:
            return Response({"agent_id": "Reports are generated for agents."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            report, created = generate_report(agent, data["report_type"], data.get("start_date"), data.get("end_date"), request.user)
        except ReportError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(ReportSerializer(report).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class MyReportsView(generics.ListAPIView):
    serializer_class = ReportListSerializer

    def get_queryset(self):
        return Report.objects.select_related("agent").filter(agent=self.request.user)


class AllReportsView(generics.ListAPIView):
    serializer_class = ReportListSerializer

    def get_queryset(self):
        return reports_visible_to(self.request.user)


class AgentReportsView(generics.ListAPIView):
    serializer_class = ReportListSerializer

    def get_queryset(self):
        agent = get_object_or_404(users_visible_to(self.request.user), pk=self.kwargs["agent_id"])
        return reports_visible_to(self.request.user).filter(agent=agent)


class ReportDetailView(generics.RetrieveAPIView):
    serializer_class = ReportSerializer

    def get_queryset(self):
        return reports_visible_to(self.request.user)

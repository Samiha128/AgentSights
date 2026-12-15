from django.urls import path

from . import views

urlpatterns = [
    path("generate/", views.GenerateReportView.as_view(), name="report-generate"),
    path("my-reports/", views.MyReportsView.as_view(), name="my-reports"),
    path("all/", views.AllReportsView.as_view(), name="reports-all"),
    path("agent/<int:agent_id>/", views.AgentReportsView.as_view(), name="agent-reports"),
    path("<int:pk>/", views.ReportDetailView.as_view(), name="report-detail"),
]

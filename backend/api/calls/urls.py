from django.urls import path

from .views import CallDetailView, CallStatsView, CallListView, CallStatusView, MyCallsView, QueueStatusView, UploadCallView

urlpatterns = [
    path("upload/", UploadCallView.as_view(), name="call-upload"),
    path("", CallListView.as_view(), name="call-list"),
    path("my-calls/", MyCallsView.as_view(), name="my-calls"),
    path("stats/", CallStatsView.as_view(), name="call-stats"),
    path("queue-status/", QueueStatusView.as_view(), name="queue-status"),
    path("<int:pk>/status/", CallStatusView.as_view(), name="call-status"),
    path("<int:pk>/", CallDetailView.as_view(), name="call-detail"),
]

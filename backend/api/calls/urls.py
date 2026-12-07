from django.urls import path

from .views import CallDetailView, CallListView, UploadCallView

urlpatterns = [
    path("upload/", UploadCallView.as_view(), name="call-upload"),
    path("", CallListView.as_view(), name="call-list"),
    path("<int:pk>/", CallDetailView.as_view(), name="call-detail"),
]

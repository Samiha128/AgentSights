from django.urls import path

from . import views

urlpatterns = [
    path("all/", views.CompanyListView.as_view(), name="companies-all"),
    path("create/", views.CompanyCreateView.as_view(), name="companies-create"),
    path("<int:pk>/", views.CompanyDetailView.as_view(), name="companies-detail"),
]

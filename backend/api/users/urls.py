from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("token/refresh/", views.RefreshView.as_view(), name="token-refresh"),
    path("me/", views.MeView.as_view(), name="me"),
    path("all/", views.AllUsersView.as_view(), name="users-all"),
    path("subordinates/", views.SubordinatesView.as_view(), name="users-subordinates"),
    path("create-agent/", views.CreateAgentView.as_view(), name="create-agent"),
    path("create-head/", views.CreateHeadView.as_view(), name="create-head"),
    path("<int:pk>/", views.UserDetailView.as_view(), name="user-detail"),
]

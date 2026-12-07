from django.contrib import admin
from django.urls import include, path

# L-audio ma kaytqdm-ch b /media/ (public). Les recordings dyal clients: ghadi nssrfohom
# mn endpoint m7mi b l-permissions (Phase mn b3d).
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/calls/", include("calls.urls")),
]

"""
Authentication with JWT stored in httpOnly cookies.

Why cookies and not localStorage? JavaScript cannot read an httpOnly cookie, so an XSS bug in the frontend cannot steal
the token. The price is CSRF: we answer it with SameSite cookies + a strict CORS allow-list (see settings), and the
frontend must be served from the same site as the API (e.g. app.example.com + api.example.com).

Two tokens: a short-lived ACCESS token (15 min) sent on every request, and a longer REFRESH token (7 days) that is only
sent to /users/token/refresh/ (cookie path restricted), so it is exposed as rarely as possible.
"""
from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
REFRESH_PATH = "/api/users/token/"


class CookieJWTAuthentication(JWTAuthentication):
    """Reads the access token from the cookie (browsers) or from `Authorization: Bearer` (scripts, tests)."""

    def authenticate(self, request):
        header = self.get_header(request)
        raw = self.get_raw_token(header) if header else request.COOKIES.get(ACCESS_COOKIE)
        if raw is None:
            return None
        token = self.get_validated_token(raw)
        return self.get_user(token), token  # get_user rejects deactivated users even if the token is still valid


def _cookie_kwargs() -> dict:
    return {"httponly": True, "secure": settings.AUTH_COOKIE_SECURE, "samesite": settings.AUTH_COOKIE_SAMESITE}


def set_auth_cookies(response, user=None, refresh: RefreshToken | None = None) -> None:
    """Login: pass `user` (new access + refresh). Refresh endpoint: pass the existing `refresh` (new access only)."""
    refresh = refresh or RefreshToken.for_user(user)
    lifetimes = settings.SIMPLE_JWT
    response.set_cookie(ACCESS_COOKIE, str(refresh.access_token), max_age=int(lifetimes["ACCESS_TOKEN_LIFETIME"].total_seconds()), path="/", **_cookie_kwargs())
    if user is not None:
        response.set_cookie(REFRESH_COOKIE, str(refresh), max_age=int(lifetimes["REFRESH_TOKEN_LIFETIME"].total_seconds()), path=REFRESH_PATH, **_cookie_kwargs())


def clear_auth_cookies(response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/", samesite=settings.AUTH_COOKIE_SAMESITE)
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_PATH, samesite=settings.AUTH_COOKIE_SAMESITE)

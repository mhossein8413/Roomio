"""JWT authentication middleware for student-only room chat WebSockets.

The browser WebSocket API cannot set an Authorization header, so the short-lived
access token is accepted through the `token` query parameter. Use HTTPS/WSS in
production and configure reverse-proxy access logs to redact query strings.
"""

import logging
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.db import DatabaseError
from rest_framework.exceptions import APIException, AuthenticationFailed
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from accounts.authentication import RawSQLJWTAuthentication
from accounts.permissions import PasswordChangeRequiredPermission

logger = logging.getLogger(__name__)


@database_sync_to_async
def _get_student_from_access_token(raw_token):
    """Validate JWT and load a fully-authorized student using raw SQL."""
    try:
        authenticator = RawSQLJWTAuthentication()
        validated_token = authenticator.get_validated_token(raw_token)
        user = authenticator.get_user(validated_token)
    except (InvalidToken, TokenError, AuthenticationFailed):
        return None, "invalid_token"
    except DatabaseError:
        logger.exception("Database error while authenticating chat WebSocket.")
        return None, "authentication_unavailable"

    if getattr(user, "role", None) != "STUDENT":
        return None, "student_only"

    if getattr(user, "must_change_password", False):
        return None, "password_change_required"

    try:
        profile_complete = PasswordChangeRequiredPermission()._has_completed_student_profile(
            user.id
        )
    except DatabaseError:
        logger.exception("Database error while checking chat profile completion.")
        return None, "authentication_unavailable"

    if not profile_complete:
        return None, "profile_incomplete"

    return user, None


class StudentJWTQueryStringAuthMiddleware:
    """Authenticate WebSocket connections with a short-lived access JWT."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        scope = dict(scope)
        query_string = scope.get("query_string", b"").decode("utf-8", errors="ignore")
        query_params = parse_qs(query_string)
        raw_token = query_params.get("token", [None])[0]

        if not raw_token:
            scope["user"] = None
            scope["chat_auth_error"] = "missing_token"
        else:
            user, error = await _get_student_from_access_token(raw_token)
            scope["user"] = user
            scope["chat_auth_error"] = error

        return await self.app(scope, receive, send)

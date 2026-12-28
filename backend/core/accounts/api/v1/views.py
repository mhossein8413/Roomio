import logging

from django.core.files.storage import default_storage
from django.db import DatabaseError

from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    ParseError,
    UnsupportedMediaType,
    ValidationError,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.authentication import RawSQLJWTAuthentication
from accounts.permissions import PasswordChangeRequiredPermission
from accounts.services import (
    authenticate_user,
    change_user_password,
    get_user_me_details,
)
from accounts.events import (
    get_user_notifications,
    get_unread_notification_count,
    mark_user_notification_read,
    mark_all_user_notifications_read,
)
from accounts.tokens import create_jwt_tokens

from .serializers import (
    LoginSerializer,
    RefreshTokenSerializer,
    ChangePasswordSerializer,
)

logger = logging.getLogger(__name__)

class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        credentials = serializer.validated_data

        try:
            user = authenticate_user(
                password=credentials["password"],
                username=credentials.get("username"),
                email=credentials.get("email"),
            )

            tokens = create_jwt_tokens(user)

        except AuthenticationFailed as exc:
            return Response(
                {
                    "success": False,
                    "message": str(exc.detail),
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        except DatabaseError:
            logger.exception("Database error during login.")

            return Response(
                {
                    "success": False,
                    "message": "خطا در ارتباط با پایگاه داده.",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "ورود با موفقیت انجام شد.",
                "tokens": tokens,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "email": user.email,
                    "role": user.role,
                    "must_change_password": user.must_change_password,
                    "must_complete_profile": user.must_complete_profile,
                },
            },
            status=status.HTTP_200_OK,
        )

class RefreshView(APIView):
    """
    Generate a new access token using a valid refresh token.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):

        # 1. Validate request data
        try:
            serializer = RefreshTokenSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

        except ParseError:
            return Response(
                {
                    "success": False,
                    "message": "ساختار JSON ارسالی معتبر نیست.",
                    "code": "invalid_json",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        except UnsupportedMediaType:
            return Response(
                {
                    "success": False,
                    "message": "نوع محتوای درخواست پشتیبانی نمی‌شود.",
                    "code": "unsupported_media_type",
                },
                status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            )

        except ValidationError as exc:
            return Response(
                {
                    "success": False,
                    "message": "اطلاعات ارسالی معتبر نیست.",
                    "code": "validation_error",
                    "errors": exc.get_full_details(),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Validate refresh token and check user
        try:
            refresh_token = RefreshToken(
                serializer.validated_data["refresh"]
            )

            user = RawSQLJWTAuthentication().get_user(refresh_token)

            if user.must_change_password:
                raise AuthenticationFailed(
                    "ابتدا باید رمز عبور اولیه خود را تغییر دهید.",
                    code="password_change_required",
                )

            access_token = refresh_token.access_token

        except TokenError:
            return Response(
                {
                    "success": False,
                    "message": "Refresh Token نامعتبر یا منقضی شده است.",
                    "code": "invalid_refresh_token",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        except InvalidToken:
            return Response(
                {
                    "success": False,
                    "message": "Refresh Token فاقد اطلاعات معتبر کاربر است.",
                    "code": "invalid_refresh_token",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        except AuthenticationFailed as exc:
            error_detail = exc.get_full_details()

            return Response(
                {
                    "success": False,
                    "message": str(error_detail["message"]),
                    "code": str(error_detail["code"]),
                },
                status=exc.status_code,
            )

        except DatabaseError:
            logger.exception("Database error during token refresh.")

            return Response(
                {
                    "success": False,
                    "message": "در حال حاضر امکان ارتباط با پایگاه داده وجود ندارد.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Return new access token
        return Response(
            {
                "success": True,
                "message": "توکن دسترسی با موفقیت تمدید شد.",
                "code": "token_refresh_success",
                "access": str(access_token),
            },
            status=status.HTTP_200_OK,
        )

class MeView(APIView):
    """
    Return common and role-specific information
    about the authenticated user.
    """

    permission_classes = [PasswordChangeRequiredPermission]

    # Me is a read-only identity endpoint.
    # It must remain available before initial password change
    # and before student profile completion.
    allow_password_change_only = True
    allow_incomplete_student_profile = True

    def get(self, request):

        try:
            result = get_user_me_details(
                user_id=request.user.id,
            )

        except DatabaseError:
            logger.exception(
                "Database error while retrieving user information."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت اطلاعات حساب کاربری.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # Convert the stored relative media key to an absolute URL for the app shell.
        # Convert nested student profile image to an absolute URL.
        context_data = result.get("context") or {}
        student_data = context_data.get("student") or {}
        student_profile = student_data.get("student_profile") or {}

        profile_image_path = student_profile.get("profile_image")

        if profile_image_path and not str(profile_image_path).startswith(
            ("http://", "https://")
        ):
            try:
                student_profile["profile_image"] = request.build_absolute_uri(
                    default_storage.url(profile_image_path)
                )
            except Exception:
                logger.exception(
                    "Could not build student profile image URL in /me."
                )
                student_profile["profile_image"] = None


        user_data = result.get("user") or {}
        avatar_path = user_data.get("avatar_url")

        if avatar_path:
            avatar_path = str(avatar_path)

            if not avatar_path.startswith(("http://", "https://")):
                user_data["avatar_url"] = request.build_absolute_uri(
                    default_storage.url(avatar_path)
                )

        return Response(
            {
                "success": True,
                "message": "اطلاعات کاربر با موفقیت دریافت شد.",
                "code": "user_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class ChangePasswordView(APIView):
    """
    Change password for any authenticated user.
    """

    permission_classes = [PasswordChangeRequiredPermission]

    allow_password_change_only = True

    def post(self, request):

        # 1. Validate request data
        serializer = ChangePasswordSerializer(data=request.data)

        try:
            serializer.is_valid(raise_exception=True)

        except ValidationError as exc:
            return Response(
                {
                    "success": False,
                    "message": "اطلاعات تغییر رمز معتبر نیست.",
                    "code": "validation_error",
                    "errors": exc.get_full_details(),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2. Change password
        try:
            change_user_password(
                user_id=request.user.id,
                current_password=serializer.validated_data[
                    "current_password"
                ],
                new_password=serializer.validated_data[
                    "new_password"
                ],
            )

        except AuthenticationFailed as exc:
            error = exc.get_full_details()

            return Response(
                {
                    "success": False,
                    "message": str(error["message"]),
                    "code": str(error["code"]),
                },
                status=exc.status_code,
            )

        except ValidationError as exc:
            return Response(
                {
                    "success": False,
                    "message": "رمز عبور فعلی یا اطلاعات جدید معتبر نیست.",
                    "code": "password_change_failed",
                    "errors": exc.get_full_details(),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        except DatabaseError:
            logger.exception(
                "Database error during password change."
            )

            return Response(
                {
                    "success": False,
                    "message": "خطا در ارتباط با پایگاه داده.",
                    "code": "database_error",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3. Successful response
        return Response(
            {
                "success": True,
                "message": "رمز عبور با موفقیت تغییر کرد.",
                "code": "password_changed",
                "must_change_password": False,
            },
            status=status.HTTP_200_OK,
        )

class NotificationListView(APIView):
    """List the authenticated user's notifications and activity history."""

    permission_classes = [PasswordChangeRequiredPermission]

    def get(self, request):
        try:
            page = int(request.query_params.get("page", 1))
            page_size = int(request.query_params.get("pageSize", 20))
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "message": "شماره صفحه یا اندازه صفحه معتبر نیست.",
                    "code": "invalid_pagination",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        unread_value = request.query_params.get("unreadOnly", "false")
        if str(unread_value).lower() not in {"true", "false", "1", "0"}:
            return Response(
                {
                    "success": False,
                    "message": "پارامتر unreadOnly باید true یا false باشد.",
                    "code": "invalid_unread_filter",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = get_user_notifications(
                user_id=request.user.id,
                page=page,
                page_size=page_size,
                unread_only=str(unread_value).lower() in {"true", "1"},
            )
        except DatabaseError:
            logger.exception("Database error while retrieving notifications.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت اعلان‌ها.",
                    "code": "notifications_retrieval_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "success": True,
                "message": "اعلان‌ها و سوابق فعالیت با موفقیت دریافت شدند.",
                "code": "notifications_retrieved",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class NotificationUnreadCountView(APIView):
    permission_classes = [PasswordChangeRequiredPermission]

    def get(self, request):
        try:
            count = get_unread_notification_count(user_id=request.user.id)
        except DatabaseError:
            logger.exception("Database error while retrieving unread notification count.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در دریافت تعداد اعلان‌های خوانده‌نشده.",
                    "code": "notification_count_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "code": "notification_unread_count_retrieved",
                "unreadCount": count,
            },
            status=status.HTTP_200_OK,
        )


class NotificationReadView(APIView):
    permission_classes = [PasswordChangeRequiredPermission]

    def patch(self, request, notification_id):
        try:
            result = mark_user_notification_read(
                user_id=request.user.id,
                notification_id=notification_id,
            )
        except DatabaseError:
            logger.exception("Database error while marking notification read.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در به‌روزرسانی اعلان.",
                    "code": "notification_read_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "اعلان به‌عنوان خوانده‌شده ثبت شد.",
                "code": "notification_marked_read",
                **result,
            },
            status=status.HTTP_200_OK,
        )


class NotificationReadAllView(APIView):
    permission_classes = [PasswordChangeRequiredPermission]

    def post(self, request):
        try:
            updated_count = mark_all_user_notifications_read(
                user_id=request.user.id,
            )
        except DatabaseError:
            logger.exception("Database error while marking all notifications read.")
            return Response(
                {
                    "success": False,
                    "message": "خطا در به‌روزرسانی اعلان‌ها.",
                    "code": "notifications_read_all_failed",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            {
                "success": True,
                "message": "همه اعلان‌ها خوانده‌شده شدند.",
                "code": "notifications_marked_read",
                "updatedCount": updated_count,
            },
            status=status.HTTP_200_OK,
        )

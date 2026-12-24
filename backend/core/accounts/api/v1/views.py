import logging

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
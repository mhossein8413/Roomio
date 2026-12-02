
from django.db import connection

from rest_framework.exceptions import AuthenticationFailed

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.settings import api_settings


class SQLUser:
    """
    Lightweight user object loaded from PostgreSQL using raw SQL.
    """

    def __init__(
        self,
        user_id,
        username,
        first_name,
        last_name,
        email,
        role,
        is_active,
        must_change_password,
    ):
        self.id = user_id
        self.pk = user_id

        self.username = username
        self.first_name = first_name
        self.last_name = last_name
        self.email = email

        self.role = role
        self.is_active = is_active
        self.must_change_password = must_change_password

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_username(self):
        return self.username

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip()


class RawSQLJWTAuthentication(JWTAuthentication):
    """
    JWT authentication using raw SQL instead of Django ORM.
    """

    def get_user(self, validated_token):

        # Extract and validate user ID
        try:
            raw_user_id = validated_token[api_settings.USER_ID_CLAIM]

            if isinstance(raw_user_id, bool):
                raise ValueError

            if isinstance(raw_user_id, int):
                user_id = raw_user_id

            elif (
                isinstance(raw_user_id, str)
                and raw_user_id.isdecimal()
            ):
                user_id = int(raw_user_id)

            else:
                raise ValueError

            if not 1 <= user_id <= 9223372036854775807:
                raise ValueError

        except (KeyError, TypeError, ValueError):
            raise InvalidToken(
                "توکن فاقد شناسه کاربری معتبر است."
            )

        # Retrieve user using raw SQL
        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    id,
                    username,
                    first_name,
                    last_name,
                    email,
                    role,
                    is_active,
                    must_change_password
                FROM public.users
                WHERE id = %s
                """,
                [user_id],
            )

            user_data = cursor.fetchone()

        if user_data is None:
            raise AuthenticationFailed(
                "کاربر موردنظر پیدا نشد.",
                code="user_not_found",
            )

        (
            user_id,
            username,
            first_name,
            last_name,
            email,
            role,
            is_active,
            must_change_password,
        ) = user_data

        # Check account status
        if not is_active:
            raise AuthenticationFailed(
                "حساب کاربری غیرفعال است.",
                code="user_inactive",
            )

        # Validate role
        allowed_roles = {
            "SUPER_ADMIN",
            "ORGANIZATION_ADMIN",
            "STUDENT",
        }

        if role not in allowed_roles:
            raise AuthenticationFailed(
                "نقش حساب کاربری معتبر نیست.",
                code="invalid_user_role",
            )

        return SQLUser(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            email=email,
            role=role,
            is_active=is_active,
            must_change_password=must_change_password,
        )

import hmac

from django.contrib.auth.hashers import check_password, make_password
from django.db import connection, transaction

from rest_framework.exceptions import AuthenticationFailed, ValidationError

from accounts.authentication import SQLUser
from accounts.security import (
    hash_national_id,
    normalize_national_id,
)

def invalid_credentials():
    return AuthenticationFailed(
        "نام کاربری یا رمز عبور اشتباه است.",
        code="invalid_credentials",
    )


def authenticate_user(
    *,
    password: str,
    username: str | None = None,
    email: str | None = None,
) -> SQLUser:
    """
    Authenticate SUPER_ADMIN, ORGANIZATION_ADMIN and STUDENT
    using raw SQL without Django ORM.
    """

    # 1. Exactly one identifier must be provided.
    if bool(username) == bool(email):
        raise ValueError(
            "Exactly one of username or email must be provided."
        )

    student_username = None

    # 2. Prepare student username using HMAC national ID.
    if username is not None:
        username = username.strip()

        try:
            student_username = (
                "STU:" + hash_national_id(username)
            )
        except ValueError:
            # Identifier may belong to a manager.
            pass

    if email is not None:
        email = email.strip().lower()

    # 3. Lock and retrieve account.
    with transaction.atomic():

        with connection.cursor() as cursor:

            if username is not None:

                if student_username is not None:
                    cursor.execute(
                        """
                        SELECT
                            u.id,
                            u.username,
                            u.first_name,
                            u.last_name,
                            u.email,
                            u.password_hash,
                            u.role,
                            u.is_active,
                            u.must_change_password,

                            EXISTS (
                                SELECT 1
                                FROM public.organization_memberships om
                                WHERE om.user_id = u.id
                                  AND om.is_active = TRUE
                            ) AS has_active_membership

                        FROM public.users u

                        WHERE (
                            u.role IN (
                                'SUPER_ADMIN',
                                'ORGANIZATION_ADMIN'
                            )
                            AND LOWER(TRIM(u.username))
                                = LOWER(TRIM(%s))
                        )
                        OR (
                            u.role = 'STUDENT'
                            AND u.username = %s
                        )

                        FOR UPDATE OF u
                        """,
                        [username, student_username],
                    )

                else:
                    cursor.execute(
                        """
                        SELECT
                            u.id,
                            u.username,
                            u.first_name,
                            u.last_name,
                            u.email,
                            u.password_hash,
                            u.role,
                            u.is_active,
                            u.must_change_password,

                            EXISTS (
                                SELECT 1
                                FROM public.organization_memberships om
                                WHERE om.user_id = u.id
                                  AND om.is_active = TRUE
                            ) AS has_active_membership

                        FROM public.users u

                        WHERE u.role IN (
                            'SUPER_ADMIN',
                            'ORGANIZATION_ADMIN'
                        )
                        AND LOWER(TRIM(u.username))
                            = LOWER(TRIM(%s))

                        FOR UPDATE OF u
                        """,
                        [username],
                    )

            else:
                cursor.execute(
                    """
                    SELECT
                        u.id,
                        u.username,
                        u.first_name,
                        u.last_name,
                        u.email,
                        u.password_hash,
                        u.role,
                        u.is_active,
                        u.must_change_password,

                        EXISTS (
                            SELECT 1
                            FROM public.organization_memberships om
                            WHERE om.user_id = u.id
                              AND om.is_active = TRUE
                        ) AS has_active_membership

                    FROM public.users u

                    WHERE LOWER(TRIM(u.email)) = %s

                    FOR UPDATE OF u
                    """,
                    [email],
                )

            users = cursor.fetchall()

        # 4. Reject missing or ambiguous accounts.
        if len(users) != 1:
            raise invalid_credentials()

        (
            user_id,
            db_username,
            first_name,
            last_name,
            db_email,
            password_hash,
            role,
            is_active,
            must_change_password,
            has_active_membership,
        ) = users[0]

        # 5. Validate role.
        if role not in (
            "SUPER_ADMIN",
            "ORGANIZATION_ADMIN",
            "STUDENT",
        ):
            raise AuthenticationFailed(
                "نقش حساب کاربری معتبر نیست.",
                code="invalid_user_role",
            )

        # 6. Handle administrator accounts.
        if role in ("SUPER_ADMIN", "ORGANIZATION_ADMIN"):

            if not is_active:
                raise AuthenticationFailed(
                    "حساب کاربری غیرفعال است.",
                    code="user_inactive",
                )

            if (
                role == "ORGANIZATION_ADMIN"
                and not has_active_membership
            ):
                raise AuthenticationFailed(
                    "مدیر به هیچ مجموعه فعالی دسترسی ندارد.",
                    code="no_active_membership",
                )

            if not check_password(password, password_hash):
                raise invalid_credentials()

        # 7. Handle student accounts.
        elif role == "STUDENT":

            # Retrieve all registry records linked to this student.
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        national_id_hash,
                        verification_status

                    FROM public.student_registry

                    WHERE user_id = %s

                    ORDER BY id

                    FOR UPDATE
                    """,
                    [user_id],
                )

                registry_records = cursor.fetchall()

            # A student must have at least one valid registry record.
            if not registry_records:
                raise invalid_credentials()

            valid_records = [
                record
                for record in registry_records
                if record[2] == "VERIFIED"
            ]

            # FIRST LOGIN
            if not is_active:

                if not must_change_password:
                    raise AuthenticationFailed(
                        "حساب کاربری غیرفعال است.",
                        code="user_inactive",
                    )

                pending_records = [
                    record
                    for record in registry_records
                    if record[2] == "PENDING"
                ]

                if not pending_records:
                    raise invalid_credentials()

                # National ID is the temporary password.
                try:
                    initial_national_id = normalize_national_id(
                        password
                    )

                    expected_hash = hash_national_id(
                        initial_national_id
                    )

                except ValueError:
                    raise invalid_credentials()

                # Verify the temporary password.
                if not check_password(
                    initial_national_id,
                    password_hash,
                ):
                    raise invalid_credentials()

                # Verify the stored national ID hash.
                if not hmac.compare_digest(
                    db_username,
                    "STU:" + expected_hash,
                ):
                    raise invalid_credentials()

                matching_pending_records = [
                    record
                    for record in pending_records
                    if hmac.compare_digest(
                        record[1].strip(),
                        expected_hash,
                    )
                ]

                if not matching_pending_records:
                    raise invalid_credentials()

                # Activate matching registry records.
                with connection.cursor() as cursor:

                    cursor.execute(
                        """
                        UPDATE public.student_registry

                        SET
                            verification_status = 'VERIFIED',
                            claimed_at = CURRENT_TIMESTAMP,
                            updated_at = CURRENT_TIMESTAMP

                        WHERE user_id = %s
                          AND verification_status = 'PENDING'
                          AND national_id_hash = %s
                        """,
                        [user_id, expected_hash],
                    )

                    if cursor.rowcount == 0:
                        raise invalid_credentials()

                    # Activate student account.
                    cursor.execute(
                        """
                        UPDATE public.users

                        SET
                            is_active = TRUE,
                            last_login_at = CURRENT_TIMESTAMP,
                            updated_at = CURRENT_TIMESTAMP

                        WHERE id = %s
                        """,
                        [user_id],
                    )

                is_active = True

            # NORMAL LOGIN OR FIRST LOGIN AFTER ACTIVATION
            else:

                if not valid_records:
                    raise AuthenticationFailed(
                        "مجوز دانشجویی فعالی برای این حساب وجود ندارد.",
                        code="student_access_revoked",
                    )

                if not check_password(password, password_hash):
                    raise invalid_credentials()

            # must_change_password remains TRUE until password changes.

        # 8. Update last login for administrators.
        if role != "STUDENT" or is_active:
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    UPDATE public.users
                    SET
                        last_login_at = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    [user_id],
                )

        # 9. Return lightweight SQL user.
        return SQLUser(
            user_id=user_id,
            username=db_username,
            first_name=first_name,
            last_name=last_name,
            email=db_email,
            role=role,
            is_active=is_active,
            must_change_password=must_change_password,
        )

def change_user_password(*, user_id, current_password, new_password):
    with transaction.atomic():
        with connection.cursor() as cursor:
            # دریافت رمز فعلی و قفل‌کردن رکورد تا پایان تراکنش
            cursor.execute(
                """
                SELECT password_hash, is_active
                FROM public.users
                WHERE id = %s
                FOR UPDATE
                """,
                [user_id],
            )

            user = cursor.fetchone()

            if user is None:
                raise AuthenticationFailed(
                    "حساب کاربری پیدا نشد.",
                    code="user_not_found",
                )

            password_hash, is_active = user

            if not is_active:
                raise AuthenticationFailed(
                    "حساب کاربری غیرفعال است.",
                    code="user_inactive",
                )

            # بررسی رمز عبور فعلی
            if not check_password(current_password, password_hash):
                raise ValidationError({
                    "current_password": {
                        "message": "رمز عبور فعلی اشتباه است.",
                        "code": "current_password_invalid",
                    }
                })

            # هش‌کردن رمز جدید
            new_password_hash = make_password(new_password)

            # ثبت رمز جدید و برداشتن الزام تغییر رمز
            cursor.execute(
                """
                UPDATE public.users
                SET
                    password_hash = %s,
                    must_change_password = FALSE,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                [new_password_hash, user_id],
            )

    return True
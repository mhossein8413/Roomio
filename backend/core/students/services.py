
from django.contrib.auth.hashers import make_password
from django.db import connection, transaction, IntegrityError

from rest_framework.exceptions import (
    PermissionDenied,
    ValidationError,
)

from accounts.security import hash_national_id, normalize_national_id


def _row_to_dict(cursor, row):
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def create_student(
    *,
    organization_id,
    created_by,
    data,
):
    """
    Create a student account and student registry record
    using raw SQL in one atomic transaction.
    """

    national_id = normalize_national_id(data["national_id"])
    national_id_hash = hash_national_id(national_id)

    # Student login identifier: STU + HMAC national ID
    username = "STU:" + national_id_hash

    # National ID is the temporary password.
    password_hash = make_password(national_id)

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:

                # 1. Verify organization and local admin access.
                cursor.execute(
                    """
                    SELECT o.id
                    FROM public.organizations o
                    JOIN public.organization_memberships om
                        ON om.organization_id = o.id
                    JOIN public.users u
                        ON u.id = om.user_id
                    WHERE o.id = %s
                      AND o.is_active = TRUE
                      AND om.user_id = %s
                      AND om.is_active = TRUE
                      AND om.membership_role = 'ADMIN'
                      AND u.role = 'ORGANIZATION_ADMIN'
                      AND u.is_active = TRUE
                    FOR UPDATE OF o, om
                    """,
                    [organization_id, created_by],
                )

                if cursor.fetchone() is None:
                    raise PermissionDenied(
                        "شما دسترسی فعال برای ثبت دانشجو در این مجموعه ندارید."
                    )

                # 2. Check duplicate student information in organization.
                cursor.execute(
                    """
                    SELECT
                        EXISTS (
                            SELECT 1
                            FROM public.student_registry
                            WHERE organization_id = %s
                              AND student_number = %s
                        ),
                        EXISTS (
                            SELECT 1
                            FROM public.student_registry
                            WHERE organization_id = %s
                              AND national_id_hash = %s
                        ),
                        EXISTS (
                            SELECT 1
                            FROM public.student_registry
                            WHERE organization_id = %s
                              AND LOWER(TRIM(student_email)) =
                                  LOWER(TRIM(%s))
                        )
                    """,
                    [
                        organization_id,
                        data["student_number"],
                        organization_id,
                        national_id_hash,
                        organization_id,
                        data["student_email"],
                    ],
                )

                number_exists, national_id_exists, email_exists = (
                    cursor.fetchone()
                )

                if number_exists:
                    raise ValidationError({
                        "student_number": "این شماره دانشجویی قبلاً ثبت شده است."
                    })

                if national_id_exists:
                    raise ValidationError({
                        "national_id": "این کد ملی قبلاً در این مجموعه ثبت شده است."
                    })

                if email_exists:
                    raise ValidationError({
                        "student_email": "این ایمیل قبلاً در این مجموعه ثبت شده است."
                    })

                # 3. Check whether this national ID already has an account.
                cursor.execute(
                    """
                    SELECT id
                    FROM public.users
                    WHERE username = %s
                    """,
                    [username],
                )

                if cursor.fetchone():
                    raise ValidationError({
                        "national_id": "این کد ملی قبلاً برای یک حساب دانشجویی استفاده شده است."
                    })

                # 4. Check global email uniqueness.
                cursor.execute(
                    """
                    SELECT id
                    FROM public.users
                    WHERE LOWER(TRIM(email)) =
                          LOWER(TRIM(%s))
                    """,
                    [data["student_email"]],
                )

                if cursor.fetchone():
                    raise ValidationError({
                        "student_email": "این ایمیل قبلاً برای یک حساب کاربری ثبت شده است."
                    })

                # 5. Create student user account.
                cursor.execute(
                    """
                    INSERT INTO public.users (
                        first_name,
                        last_name,
                        email,
                        password_hash,
                        is_super_admin,
                        is_active,
                        username,
                        role,
                        must_change_password
                    )
                    VALUES (
                        %s, %s, %s, %s,
                        FALSE, FALSE, %s,
                        'STUDENT', TRUE
                    )
                    RETURNING id
                    """,
                    [
                        data["first_name"],
                        data["last_name"],
                        data["student_email"],
                        password_hash,
                        username,
                    ],
                )

                user_id = cursor.fetchone()[0]

                # 6. Create student registry record.
                cursor.execute(
                    """
                    INSERT INTO public.student_registry (
                        organization_id,
                        first_name,
                        last_name,
                        student_number,
                        national_id_hash,
                        phone_number,
                        student_email,
                        user_id,
                        verification_status,
                        created_by,
                        claimed_at
                    )
                    VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s,
                        'PENDING',
                        %s,
                        NULL
                    )
                    RETURNING
                        id,
                        organization_id,
                        first_name,
                        last_name,
                        student_number,
                        phone_number,
                        student_email,
                        user_id,
                        verification_status,
                        created_by,
                        claimed_at,
                        created_at,
                        updated_at
                    """,
                    [
                        organization_id,
                        data["first_name"],
                        data["last_name"],
                        data["student_number"],
                        national_id_hash,
                        data["phone_number"],
                        data["student_email"],
                        user_id,
                        created_by,
                    ],
                )

                student = _row_to_dict(
                    cursor,
                    cursor.fetchone(),
                )

                # National ID and password hash are never returned.
                student["username"] = username
                student["must_change_password"] = True
                student["user_is_active"] = False

                return student

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        diagnostic = getattr(cause, "diag", None)
        constraint = getattr(
            diagnostic,
            "constraint_name",
            None,
        )

        if constraint == "uq_users_username":
            raise ValidationError({
                "national_id": "برای این کد ملی حساب کاربری وجود دارد."
            }) from exc

        if constraint == "uq_users_email":
            raise ValidationError({
                "student_email": "این ایمیل قبلاً ثبت شده است."
            }) from exc

        if constraint == "uq_student_registry_org_number":
            raise ValidationError({
                "student_number": "این شماره دانشجویی قبلاً ثبت شده است."
            }) from exc

        if constraint == "uq_student_registry_org_national_id":
            raise ValidationError({
                "national_id": "این کد ملی قبلاً ثبت شده است."
            }) from exc

        raise


def get_organization_students(
    *,
    organization_id,
    page=1,
    page_size=10,
):
    """
    Retrieve students belonging to an organization.
    Supports pagination and uses raw SQL.
    """

    # 1. Validate pagination.
    if page < 1:
        raise ValueError("Page must be greater than zero.")

    if not 1 <= page_size <= 100:
        raise ValueError(
            "Page size must be between 1 and 100."
        )

    offset = (page - 1) * page_size

    with connection.cursor() as cursor:

        # 2. Count students in the organization.
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM public.student_registry
            WHERE organization_id = %s
            """,
            [organization_id],
        )

        total_count = cursor.fetchone()[0]

        # 3. Retrieve students and their account status.
        cursor.execute(
            """
            SELECT
                sr.id,
                sr.organization_id,
                sr.first_name,
                sr.last_name,
                sr.student_number,
                sr.phone_number,
                sr.student_email,
                sr.user_id,
                sr.verification_status,
                u.is_active AS user_is_active,
                u.must_change_password,
                sr.created_by,
                sr.claimed_at,
                sr.created_at,
                sr.updated_at

            FROM public.student_registry sr

            INNER JOIN public.users u
                ON u.id = sr.user_id

            WHERE sr.organization_id = %s

            ORDER BY
                sr.created_at DESC,
                sr.id DESC

            LIMIT %s
            OFFSET %s
            """,
            [organization_id, page_size, offset],
        )

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        students = [
            dict(zip(columns, row))
            for row in rows
        ]

    # 4. Calculate pagination metadata.
    total_pages = (
        (total_count + page_size - 1) // page_size
    )

    return {
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": (
            page + 1 if page < total_pages else None
        ),
        "previous_page": (
            page - 1 if 1 < page <= total_pages else None
        ),
        "students": students,
    }

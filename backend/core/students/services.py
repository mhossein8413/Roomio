import json
from django.contrib.auth.hashers import make_password
from django.db import connection, transaction, IntegrityError

from rest_framework.exceptions import (
    PermissionDenied,
    ValidationError,
    NotFound,
)

from accounts.security import hash_national_id, normalize_national_id
from tenants.audit import log_activity

PROFILE_FIELDS = (
    "major",
    "degree",
    "entry_year",
    "gender",
    "description",
    "father_name",
    "birth_date",
    "sibling_count",
    "profile_image",
)

LIFESTYLE_FIELDS = (
    "sleep_schedule",
    "cleanliness_sensitivity",
    "noise_tolerance",
    "study_habits",
    "social_level",
    "guest_policy",
    "smoking_habit",
    "sensitivities",
    "interests",
)

REQUIRED_PROFILE_FIELDS = (
    "major",
    "degree",
    "entry_year",
)

REQUIRED_LIFESTYLE_FIELDS = (
    "sleep_schedule",
    "cleanliness_sensitivity",
    "noise_tolerance",
    "study_habits",
    "social_level",
    "smoking_habit",
)

def _jsonb_array(value):
    if value is None:
        return []

    if isinstance(value, str):
        value = json.loads(value)

    if not isinstance(value, list):
        raise ValueError("Expected a JSON array from database.")

    return value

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

def _ensure_student_account(cursor, user_id, lock=False):
    """
    Ensure that the account belongs to an active student
    with a verified registry record.
    """

    lock_clause = "FOR UPDATE" if lock else ""

    cursor.execute(
        f"""
        SELECT id
        FROM public.users
        WHERE id = %s
          AND role = 'STUDENT'
          AND is_active = TRUE
        {lock_clause}
        """,
        [user_id],
    )

    if cursor.fetchone() is None:
        raise PermissionDenied(
            "این عملیات فقط برای حساب فعال دانشجویی امکان‌پذیر است."
        )

    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM public.student_registry
            WHERE user_id = %s
              AND verification_status = 'VERIFIED'
        )
        """,
        [user_id],
    )

    if not cursor.fetchone()[0]:
        raise NotFound(
            "رکورد تأییدشده‌ای برای این دانشجو پیدا نشد."
        )


def _get_profile_completion(profile, lifestyle):
    """
    Calculate profile completion using required database fields.
    The client cannot determine or override this status.
    """

    missing_fields = []

    for field in REQUIRED_PROFILE_FIELDS:
        value = profile.get(field)

        if value is None or (
            isinstance(value, str) and not value.strip()
        ):
            missing_fields.append(f"profile.{field}")

    for field in REQUIRED_LIFESTYLE_FIELDS:
        value = lifestyle.get(field)

        if value is None or (
            isinstance(value, str) and not value.strip()
        ):
            missing_fields.append(f"lifestyle.{field}")

    return {
        "is_completed": len(missing_fields) == 0,
        "missing_fields": missing_fields,
    }


def get_student_profile(*, user_id):
    """
    Retrieve the authenticated student's profile.
    Uses raw SQL without Django ORM.
    """

    with connection.cursor() as cursor:

        # 1. Verify student account.
        _ensure_student_account(
            cursor=cursor,
            user_id=user_id,
        )

        # 2. Retrieve account, registry and profile information.
        cursor.execute(
            """
            SELECT
                u.id AS user_id,
                u.first_name,
                u.last_name,
                u.email,

                sr.student_number,
                sr.phone_number,

                sp.id AS student_profile_id,
                sp.major,
                sp.degree,
                sp.entry_year,
                sp.gender,
                sp.description,
                sp.father_name,
                sp.birth_date,
                sp.sibling_count,
                sp.profile_image,

                lp.id AS lifestyle_profile_id,
                lp.sleep_schedule,
                lp.cleanliness_sensitivity,
                lp.noise_tolerance,
                lp.study_habits,
                lp.social_level,
                lp.guest_policy,
                lp.smoking_habit,
                lp.sensitivities,
                lp.interests,
                lp.is_completed AS lifestyle_is_completed,
                lp.completed_at

            FROM public.users u

            LEFT JOIN LATERAL (
                SELECT
                    student_number,
                    phone_number
                FROM public.student_registry
                WHERE user_id = u.id
                  AND verification_status = 'VERIFIED'
                ORDER BY created_at DESC, id DESC
                LIMIT 1
            ) sr ON TRUE

            LEFT JOIN public.student_profiles sp
                ON sp.user_id = u.id

            LEFT JOIN public.lifestyle_profiles lp
                ON lp.student_profile_id = sp.id

            WHERE u.id = %s
              AND u.role = 'STUDENT'
            """,
            [user_id],
        )

        row = cursor.fetchone()

        if row is None:
            raise NotFound(
                "اطلاعات پروفایل دانشجو پیدا نشد."
            )

        data = _row_to_dict(cursor, row)

    # 3. Prepare personal profile response.
    profile = {
        "first_name": data["first_name"],
        "last_name": data["last_name"],
        "email": data["email"],
        "student_number": data["student_number"],
        "phone_number": data["phone_number"],
        "major": data["major"],
        "degree": data["degree"],
        "entry_year": data["entry_year"],
        "gender": data["gender"],
        "description": data["description"],
        "father_name": data["father_name"],
        "birth_date": data["birth_date"],
        "sibling_count": data["sibling_count"],
        "profile_image": data["profile_image"],
    }

    # 4. Prepare lifestyle response.
    lifestyle = {
        "sleep_schedule": data["sleep_schedule"],
        "cleanliness_sensitivity": data["cleanliness_sensitivity"],
        "noise_tolerance": data["noise_tolerance"],
        "study_habits": data["study_habits"],
        "social_level": data["social_level"],
        "guest_policy": data["guest_policy"],
        "smoking_habit": data["smoking_habit"],
        "sensitivities": _jsonb_array(data["sensitivities"]),
        "interests": _jsonb_array(data["interests"]),
        "is_completed": bool(data["lifestyle_is_completed"]),
        "completed_at": data["completed_at"],
    }

    # 5. Calculate overall completion.
    completion = _get_profile_completion(
        profile=profile,
        lifestyle=lifestyle,
    )

    return {
        "student": {
            "id": data["user_id"],
        },
        "profile": profile,
        "lifestyle": lifestyle,
        "profile_completion": completion,
    }


def save_student_profile(
    *,
    user_id,
    profile_data=None,
    lifestyle_data=None,
):
    """
    Create or update student and lifestyle profiles atomically.
    Automatically calculates profile completion.
    """

    profile_data = profile_data or {}
    lifestyle_data = lifestyle_data or {}

    # 1. Reject unsupported fields.
    invalid_profile_fields = (
        set(profile_data.keys()) - set(PROFILE_FIELDS)
    )

    invalid_lifestyle_fields = (
        set(lifestyle_data.keys()) - set(LIFESTYLE_FIELDS)
    )

    if invalid_profile_fields or invalid_lifestyle_fields:
        raise ValidationError({
            "detail": "فیلدهای ارسالی معتبر نیستند."
        })

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 2. Lock and verify the student account.
            _ensure_student_account(
                cursor=cursor,
                user_id=user_id,
                lock=True,
            )

            # 3. Ensure student profile exists.
            cursor.execute(
                """
                INSERT INTO public.student_profiles (user_id)
                VALUES (%s)
                ON CONFLICT (user_id) DO NOTHING
                """,
                [user_id],
            )

            cursor.execute(
                """
                SELECT *
                FROM public.student_profiles
                WHERE user_id = %s
                FOR UPDATE
                """,
                [user_id],
            )

            profile_row = _row_to_dict(
                cursor,
                cursor.fetchone(),
            )

            profile_id = profile_row["id"]

            # 4. Ensure lifestyle profile exists.
            cursor.execute(
                """
                INSERT INTO public.lifestyle_profiles (
                    student_profile_id
                )
                VALUES (%s)
                ON CONFLICT (student_profile_id) DO NOTHING
                """,
                [profile_id],
            )

            cursor.execute(
                """
                SELECT *
                FROM public.lifestyle_profiles
                WHERE student_profile_id = %s
                FOR UPDATE
                """,
                [profile_id],
            )

            lifestyle_row = _row_to_dict(
                cursor,
                cursor.fetchone(),
            )

            # 5. Merge personal profile values.
            updated_profile = {
                field: profile_data.get(
                    field,
                    profile_row[field],
                )
                for field in PROFILE_FIELDS
            }

            # 6. Update personal profile.
            cursor.execute(
                """
                UPDATE public.student_profiles
                SET
                    major = %s,
                    degree = %s,
                    entry_year = %s,
                    gender = %s,
                    description = %s,
                    father_name = %s,
                    birth_date = %s,
                    sibling_count = %s,
                    profile_image = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                [
                    updated_profile["major"],
                    updated_profile["degree"],
                    updated_profile["entry_year"],
                    updated_profile["gender"],
                    updated_profile["description"],
                    updated_profile["father_name"],
                    updated_profile["birth_date"],
                    updated_profile["sibling_count"],
                    updated_profile["profile_image"],
                    profile_id,
                ],
            )

            # 7. Merge lifestyle values.
            updated_lifestyle = {
                field: lifestyle_data.get(
                    field,
                    lifestyle_row[field],
                )
                for field in LIFESTYLE_FIELDS
            }

            # 8. Calculate completion.
            completion = _get_profile_completion(
                profile=updated_profile,
                lifestyle=updated_lifestyle,
            )

            is_completed = completion["is_completed"]

            # 9. Update lifestyle profile.
            cursor.execute(
                """
                UPDATE public.lifestyle_profiles
                SET
                    sleep_schedule = %s,
                    cleanliness_sensitivity = %s,
                    noise_tolerance = %s,
                    study_habits = %s,
                    social_level = %s,
                    guest_policy = %s,
                    smoking_habit = %s,
                    sensitivities = %s::jsonb,
                    interests = %s::jsonb,
                    is_completed = %s,
                    completed_at = CASE
                        WHEN %s = TRUE
                            THEN COALESCE(
                                completed_at,
                                CURRENT_TIMESTAMP
                            )
                        ELSE NULL
                    END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE student_profile_id = %s
                """,
                [
                    updated_lifestyle["sleep_schedule"],
                    updated_lifestyle["cleanliness_sensitivity"],
                    updated_lifestyle["noise_tolerance"],
                    updated_lifestyle["study_habits"],
                    updated_lifestyle["social_level"],
                    updated_lifestyle["guest_policy"],
                    updated_lifestyle["smoking_habit"],
                    json.dumps(
                        updated_lifestyle["sensitivities"],
                        ensure_ascii=False,
                    ),
                    json.dumps(
                        updated_lifestyle["interests"],
                        ensure_ascii=False,
                    ),
                    is_completed,
                    is_completed,
                    profile_id,
                ],
            )

    # 10. Return the final saved profile.
    return get_student_profile(user_id=user_id)

def block_organization_student(
    *,
    organization_id,
    student_id,
    actor_user_id,
    actor_role,
):
    """
    Block a verified student account by an active administrator
    of the same organization.
    """

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Verify organization administrator access.
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.organizations o
                    JOIN public.organization_memberships om
                        ON om.organization_id = o.id
                    JOIN public.users admin
                        ON admin.id = om.user_id
                    WHERE o.id = %s
                      AND o.is_active = TRUE
                      AND om.user_id = %s
                      AND om.is_active = TRUE
                      AND om.membership_role = 'ADMIN'
                      AND admin.role = 'ORGANIZATION_ADMIN'
                      AND admin.is_active = TRUE
                )
                """,
                [organization_id, actor_user_id],
            )

            if not cursor.fetchone()[0]:
                raise PermissionDenied(
                    "شما دسترسی فعال برای مسدودسازی دانشجویان این مجموعه ندارید."
                )

            # 2. Lock the verified student account.
            cursor.execute(
                """
                SELECT
                    sr.id,
                    sr.organization_id,
                    sr.user_id,
                    sr.first_name,
                    sr.last_name,
                    sr.student_number,
                    sr.verification_status,
                    u.is_active AS user_is_active

                FROM public.student_registry sr

                INNER JOIN public.users u
                    ON u.id = sr.user_id

                WHERE sr.id = %s
                  AND sr.organization_id = %s
                  AND sr.verification_status = 'VERIFIED'
                  AND u.role = 'STUDENT'

                FOR UPDATE OF sr, u
                """,
                [student_id, organization_id],
            )

            row = cursor.fetchone()

            if row is None:
                raise NotFound(
                    "دانشجوی تأییدشده‌ای با این شناسه در مجموعه پیدا نشد."
                )

            student = _row_to_dict(cursor, row)

            # 3. Avoid duplicate blocking operations.
            if not student["user_is_active"]:
                return {
                    "id": student["id"],
                    "organization_id": student["organization_id"],
                    "user_id": student["user_id"],
                    "first_name": student["first_name"],
                    "last_name": student["last_name"],
                    "student_number": student["student_number"],
                    "verification_status": student["verification_status"],
                    "user_is_active": False,
                    "already_blocked": True,
                }

            # 4. Block student account.
            cursor.execute(
                """
                UPDATE public.users
                SET
                    is_active = FALSE,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                  AND role = 'STUDENT'
                  AND is_active = TRUE
                RETURNING id
                """,
                [student["user_id"]],
            )

            if cursor.fetchone() is None:
                raise ValidationError(
                    "وضعیت حساب دانشجو تغییر کرده است؛ دوباره تلاش کنید."
                )

            # 5. Record the blocking operation.
            log_activity(
                cursor=cursor,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
                action="ORGANIZATION_STUDENT_BLOCKED",
                entity_type="STUDENT",
                entity_id=student["user_id"],
                organization_id=organization_id,
                changes={
                    "is_active": {
                        "old": True,
                        "new": False,
                    }
                },
            )

            return {
                "id": student["id"],
                "organization_id": student["organization_id"],
                "user_id": student["user_id"],
                "first_name": student["first_name"],
                "last_name": student["last_name"],
                "student_number": student["student_number"],
                "verification_status": student["verification_status"],
                "user_is_active": False,
                "already_blocked": False,
            }
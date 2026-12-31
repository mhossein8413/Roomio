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
    Create a student account, organization registry record and immutable
    manager-assigned academic profile in one transaction.

    Student status mapping:
      active    -> VERIFIED + active account
      inactive  -> PENDING + inactive account
      suspended -> VERIFIED + inactive account
    """

    national_id = normalize_national_id(data["national_id"])
    national_id_hash = hash_national_id(national_id)
    username = "STU:" + national_id_hash
    password_hash = make_password(national_id)

    requested_status = data.get("status", "active")
    status_values = {
        "active": ("VERIFIED", True, True),
        "inactive": ("PENDING", False, False),
        "suspended": ("VERIFIED", False, True),
    }

    if requested_status not in status_values:
        raise ValidationError({"status": "وضعیت دانشجو معتبر نیست."})

    verification_status, user_is_active, has_claimed = status_values[
        requested_status
    ]

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                # Verify active administrator membership for this organization.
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

                # Uniqueness checks inside the organization.
                cursor.execute(
                    """
                    SELECT
                        EXISTS (
                            SELECT 1 FROM public.student_registry
                            WHERE organization_id = %s AND student_number = %s
                        ),
                        EXISTS (
                            SELECT 1 FROM public.student_registry
                            WHERE organization_id = %s AND national_id_hash = %s
                        ),
                        EXISTS (
                            SELECT 1 FROM public.student_registry
                            WHERE organization_id = %s
                              AND LOWER(TRIM(student_email)) = LOWER(TRIM(%s))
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
                number_exists, national_id_exists, email_exists = cursor.fetchone()

                if number_exists:
                    raise ValidationError({
                        "studentNumber": "این شماره دانشجویی قبلاً ثبت شده است."
                    })
                if national_id_exists:
                    raise ValidationError({
                        "nationalId": "این کد ملی قبلاً در این مجموعه ثبت شده است."
                    })
                if email_exists:
                    raise ValidationError({
                        "email": "این ایمیل قبلاً در این مجموعه ثبت شده است."
                    })

                cursor.execute(
                    "SELECT id FROM public.users WHERE username = %s",
                    [username],
                )
                if cursor.fetchone():
                    raise ValidationError({
                        "nationalId": "این کد ملی قبلاً برای یک حساب دانشجویی استفاده شده است."
                    })

                cursor.execute(
                    """
                    SELECT id
                    FROM public.users
                    WHERE LOWER(TRIM(email)) = LOWER(TRIM(%s))
                    """,
                    [data["student_email"]],
                )
                if cursor.fetchone():
                    raise ValidationError({
                        "email": "این ایمیل قبلاً برای یک حساب کاربری ثبت شده است."
                    })

                # Create the account. The initial password remains the national ID.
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
                    VALUES (%s, %s, %s, %s, FALSE, %s, %s, 'STUDENT', TRUE)
                    RETURNING id
                    """,
                    [
                        data["first_name"],
                        data["last_name"],
                        data["student_email"],
                        password_hash,
                        user_is_active,
                        username,
                    ],
                )
                user_id = cursor.fetchone()[0]

                # Create the registry row. VERIFIED rows require claimed_at.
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
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        CASE WHEN %s THEN CURRENT_TIMESTAMP ELSE NULL END
                    )
                    RETURNING id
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
                        verification_status,
                        created_by,
                        has_claimed,
                    ],
                )
                student_id = cursor.fetchone()[0]

                # Gender and academic data are assigned by the organization admin.
                cursor.execute(
                    """
                    INSERT INTO public.student_profiles (
                        user_id,
                        major,
                        degree,
                        entry_year,
                        gender
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    [
                        user_id,
                        data["major"],
                        data["degree"],
                        data["entry_year"],
                        data["gender"],
                    ],
                )

                log_activity(
                    cursor=cursor,
                    actor_user_id=created_by,
                    actor_role="ORGANIZATION_ADMIN",
                    action="ORGANIZATION_STUDENT_CREATED",
                    entity_type="STUDENT_REGISTRY",
                    entity_id=student_id,
                    organization_id=organization_id,
                    changes={
                        "status": {"old": None, "new": requested_status},
                        "gender": {"old": None, "new": data["gender"]},
                    },
                )

        return get_organization_student(
            organization_id=organization_id,
            student_id=student_id,
        )

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        diagnostic = getattr(cause, "diag", None)
        constraint = getattr(diagnostic, "constraint_name", None)

        if constraint == "uq_users_username":
            raise ValidationError({
                "nationalId": "برای این کد ملی حساب کاربری وجود دارد."
            }) from exc
        if constraint == "uq_users_email":
            raise ValidationError({
                "email": "این ایمیل قبلاً ثبت شده است."
            }) from exc
        if constraint == "uq_student_registry_org_number":
            raise ValidationError({
                "studentNumber": "این شماره دانشجویی قبلاً ثبت شده است."
            }) from exc
        if constraint == "uq_student_registry_org_national_id":
            raise ValidationError({
                "nationalId": "این کد ملی قبلاً ثبت شده است."
            }) from exc
        raise

_ORGANIZATION_STUDENT_FROM_SQL = """
    FROM public.student_registry sr
    INNER JOIN public.users u
        ON u.id = sr.user_id
    LEFT JOIN public.student_profiles sp
        ON sp.user_id = sr.user_id
    LEFT JOIN LATERAL (
        SELECT
            br.id AS reservation_id,
            r.room_number,
            b.name AS building_name
        FROM public.bed_reservations br
        INNER JOIN public.beds bd ON bd.id = br.bed_id
        INNER JOIN public.rooms r ON r.id = bd.room_id
        INNER JOIN public.blocks b ON b.id = r.block_id
        WHERE br.student_profile_id = sp.id
          AND br.status = 'APPROVED'
          AND br.start_date <= CURRENT_DATE
          AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
        ORDER BY br.start_date DESC, br.id DESC
        LIMIT 1
    ) active_stay ON TRUE
    LEFT JOIN LATERAL (
        SELECT br.id AS reservation_id
        FROM public.bed_reservations br
        WHERE br.student_profile_id = sp.id
          AND br.status = 'PENDING'
        ORDER BY br.created_at DESC, br.id DESC
        LIMIT 1
    ) pending_stay ON TRUE
"""

_ORGANIZATION_STUDENT_SELECT_SQL = """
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
        sr.created_at,
        sr.updated_at,
        u.is_active AS user_is_active,
        u.must_change_password,
        sp.major,
        sp.degree,
        sp.entry_year,
        sp.gender,
        active_stay.reservation_id AS active_reservation_id,
        active_stay.room_number,
        active_stay.building_name,
        pending_stay.reservation_id AS pending_reservation_id
"""

_DEGREE_LABELS = {
    "ASSOCIATE": "کاردانی",
    "BACHELOR": "کارشناسی",
    "MASTER": "کارشناسی ارشد",
    "DOCTORATE": "دکتری",
}


def _organization_student_payload(row):
    """Convert database columns to the exact camelCase student UI contract."""

    verification_status = row["verification_status"]
    user_is_active = bool(row["user_is_active"])

    if verification_status in ("PENDING", "REVOKED"):
        status = "inactive"
    elif user_is_active:
        status = "active"
    else:
        status = "suspended"

    if row.get("active_reservation_id") is not None:
        accommodation_status = "accommodated"
    elif row.get("pending_reservation_id") is not None:
        accommodation_status = "waiting"
    else:
        accommodation_status = "not-accommodated"

    gender_value = row.get("gender")
    gender = (
        gender_value.lower()
        if gender_value in ("MALE", "FEMALE")
        else None
    )

    created_at = row.get("created_at")
    if created_at is not None and hasattr(created_at, "isoformat"):
        created_at = created_at.isoformat()

    payload = {
        "id": str(row["id"]),
        "studentNumber": row["student_number"],
        "firstName": row["first_name"],
        "lastName": row["last_name"],
        "email": row["student_email"],
        "phone": row["phone_number"],
        "gender": gender,
        "major": row.get("major") or "",
        "degree": _DEGREE_LABELS.get(row.get("degree"), ""),
        "entryYear": row.get("entry_year"),
        "status": status,
        "accommodationStatus": accommodation_status,
        "createdAt": created_at,
    }

    if row.get("building_name") is not None:
        payload["buildingName"] = row["building_name"]
    if row.get("room_number") is not None:
        payload["roomNumber"] = row["room_number"]

    # nationalId is intentionally omitted: only its HMAC is stored.
    return payload


def _organization_student_where(filters):
    # Revoked registrations are soft-deleted and stay out of the active admin list.
    clauses = [
        "sr.organization_id = %s",
        "sr.verification_status <> 'REVOKED'",
    ]
    params = [filters["organization_id"]]

    search = filters.get("search")
    if search:
        clauses.append(
            """(
                sr.first_name ILIKE %s
                OR sr.last_name ILIKE %s
                OR (sr.first_name || ' ' || sr.last_name) ILIKE %s
                OR sr.student_number ILIKE %s
                OR sr.phone_number ILIKE %s
                OR sr.student_email ILIKE %s
            )"""
        )
        term = f"%{search}%"
        params.extend([term, term, term, term, term, term])

    status_filter = filters.get("status")
    if status_filter == "active":
        clauses.append(
            "sr.verification_status = 'VERIFIED' AND u.is_active = TRUE"
        )
    elif status_filter == "suspended":
        clauses.append(
            "sr.verification_status = 'VERIFIED' AND u.is_active = FALSE"
        )
    elif status_filter == "inactive":
        clauses.append("sr.verification_status = 'PENDING'")

    gender = filters.get("gender")
    if gender:
        clauses.append("sp.gender = %s")
        params.append(gender.upper())

    accommodation = filters.get("accommodation")
    if accommodation == "accommodated":
        clauses.append("active_stay.reservation_id IS NOT NULL")
    elif accommodation == "waiting":
        clauses.append(
            "active_stay.reservation_id IS NULL "
            "AND pending_stay.reservation_id IS NOT NULL"
        )
    elif accommodation == "not-accommodated":
        clauses.append(
            "active_stay.reservation_id IS NULL "
            "AND pending_stay.reservation_id IS NULL"
        )

    return " AND ".join(clauses), params


def get_organization_students(
    *,
    organization_id,
    page=1,
    page_size=10,
    search=None,
    status=None,
    accommodation=None,
    gender=None,
):
    """Return paginated organization students in camelCase UI format."""

    if page < 1:
        raise ValueError("Page must be greater than zero.")
    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")

    where_sql, params = _organization_student_where({
        "organization_id": organization_id,
        "search": search,
        "status": status,
        "accommodation": accommodation,
        "gender": gender,
    })
    offset = (page - 1) * page_size

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT COUNT(*) " + _ORGANIZATION_STUDENT_FROM_SQL
            + " WHERE " + where_sql,
            params,
        )
        total_count = cursor.fetchone()[0]

        cursor.execute(
            _ORGANIZATION_STUDENT_SELECT_SQL
            + _ORGANIZATION_STUDENT_FROM_SQL
            + " WHERE " + where_sql
            + " ORDER BY sr.created_at DESC, sr.id DESC LIMIT %s OFFSET %s",
            [*params, page_size, offset],
        )
        columns = [column[0] for column in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "count": total_count,
        "page": page,
        "pageSize": page_size,
        "totalPages": total_pages,
        "nextPage": page + 1 if page < total_pages else None,
        "previousPage": page - 1 if 1 < page <= total_pages else None,
        "students": [_organization_student_payload(row) for row in rows],
    }


def get_organization_student(*, organization_id, student_id):
    """Retrieve one student registry record within the requested organization."""

    with connection.cursor() as cursor:
        cursor.execute(
            _ORGANIZATION_STUDENT_SELECT_SQL
            + _ORGANIZATION_STUDENT_FROM_SQL
            + " WHERE sr.organization_id = %s AND sr.id = %s",
            [organization_id, student_id],
        )
        row = cursor.fetchone()
        if row is None:
            raise NotFound("دانشجو در این مجموعه پیدا نشد.")
        columns = [column[0] for column in cursor.description]
        return _organization_student_payload(dict(zip(columns, row)))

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


def _build_room_assignment(data):
    """Build the profile page's residence card contract from a query row."""
    residence_status = data.get("residence_status")
    if residence_status not in {"active", "inactive"}:
        return None

    return {
        "building": str(data.get("residence_building") or ""),
        "floor": str(data.get("residence_floor") or ""),
        "room": str(data.get("residence_room") or ""),
        "bed": str(data.get("residence_bed") or ""),
        "status": residence_status,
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
                lp.completed_at,

                residence.building AS residence_building,
                residence.floor AS residence_floor,
                residence.room AS residence_room,
                residence.bed AS residence_bed,
                residence.status AS residence_status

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

            LEFT JOIN LATERAL (
                SELECT
                    residence_block.name AS building,
                    residence_room.floor_number AS floor,
                    residence_room.room_number AS room,
                    residence_bed.bed_number AS bed,
                    CASE
                        WHEN residence_reservation.status = 'APPROVED'
                         AND residence_reservation.start_date <= CURRENT_DATE
                         AND (
                            residence_reservation.end_date IS NULL
                            OR residence_reservation.end_date > CURRENT_DATE
                         )
                        THEN 'active'
                        ELSE 'inactive'
                    END AS status
                FROM public.bed_reservations residence_reservation
                JOIN public.beds residence_bed
                    ON residence_bed.id = residence_reservation.bed_id
                JOIN public.rooms residence_room
                    ON residence_room.id = residence_bed.room_id
                JOIN public.blocks residence_block
                    ON residence_block.id = residence_room.block_id
                WHERE residence_reservation.student_profile_id = sp.id
                  AND residence_reservation.status IN ('APPROVED', 'COMPLETED')
                ORDER BY
                    CASE
                        WHEN residence_reservation.status = 'APPROVED'
                         AND residence_reservation.start_date <= CURRENT_DATE
                         AND (
                            residence_reservation.end_date IS NULL
                            OR residence_reservation.end_date > CURRENT_DATE
                         )
                        THEN 0
                        ELSE 1
                    END,
                    residence_reservation.start_date DESC,
                    residence_reservation.id DESC
                LIMIT 1
            ) residence ON TRUE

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

    residence = _build_room_assignment(data)

    # Keep the profile endpoint's completion result consistent with the
    # authentication and /me checks. The save path calculates the desired
    # value before writing; this read path also verifies the persisted flag.
    if not lifestyle["is_completed"] or lifestyle["completed_at"] is None:
        if "lifestyle.is_completed" not in completion["missing_fields"]:
            completion["missing_fields"].append("lifestyle.is_completed")
        completion["is_completed"] = False

    return {
        "student": {
            "id": data["user_id"],
        },
        "profile": profile,
        "lifestyle": lifestyle,
        "residence": residence,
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

            # 7.1 Normalize JSONB array fields.
# Database JSONB values may be returned as JSON strings.
            for field in ("sensitivities", "interests"):
                try:
                    updated_lifestyle[field] = _jsonb_array(
                        updated_lifestyle[field]
                    )
                except (ValueError, TypeError, json.JSONDecodeError):
                    raise ValidationError({
                        f"lifestyle.{field}": (
                            "مقدار این فیلد باید یک آرایه معتبر باشد."
                        )
                    })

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

def update_organization_student(
    *,
    organization_id,
    student_id,
    data,
    actor_user_id,
    actor_role,
):
    """Update editable registration/academic data and status for one org student."""

    registry_fields = {
        "first_name",
        "last_name",
        "student_number",
        "phone_number",
        "student_email",
    }
    profile_fields = {"major", "degree", "entry_year", "gender"}
    requested_status = data.get("status")
    updates = {key: value for key, value in data.items() if key in registry_fields | profile_fields}

    if not updates and requested_status is None:
        raise ValidationError("حداقل یک فیلد برای ویرایش ارسال کنید.")

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        sr.id, sr.user_id, sr.first_name, sr.last_name,
                        sr.student_number, sr.phone_number, sr.student_email,
                        sr.verification_status, sr.claimed_at,
                        u.is_active AS user_is_active,
                        u.email AS user_email,
                        u.must_change_password,
                        sp.id AS student_profile_id,
                        sp.major, sp.degree, sp.entry_year, sp.gender
                    FROM public.student_registry sr
                    JOIN public.users u ON u.id = sr.user_id
                    LEFT JOIN public.student_profiles sp ON sp.user_id = sr.user_id
                    WHERE sr.organization_id = %s AND sr.id = %s
                    FOR UPDATE OF sr, u
                    """,
                    [organization_id, student_id],
                )
                row = cursor.fetchone()
                if row is None:
                    raise NotFound("دانشجو در این مجموعه پیدا نشد.")
                old = _row_to_dict(cursor, row)

                if old["verification_status"] == "REVOKED":
                    raise ValidationError(
                        "ثبت‌نام این دانشجو از مجموعه حذف شده است و از مسیر ویرایش قابل فعال‌سازی نیست."
                    )

                # Gender is assigned by the organization admin. It may be set
                # once for legacy rows where it is NULL, but never changed later.
                if "gender" in updates:
                    current_gender = old.get("gender")
                    requested_gender = updates["gender"]
                    if current_gender is not None and current_gender != requested_gender:
                        raise ValidationError({
                            "gender": "جنسیت پس از ثبت اولیه قابل تغییر نیست."
                        })

                actual_updates = {
                    key: value for key, value in updates.items()
                    if old.get(key) != value
                }

                if "student_number" in actual_updates:
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1 FROM public.student_registry
                            WHERE organization_id = %s
                              AND student_number = %s
                              AND id <> %s
                        )
                        """,
                        [organization_id, actual_updates["student_number"], student_id],
                    )
                    if cursor.fetchone()[0]:
                        raise ValidationError({
                            "studentNumber": "این شماره دانشجویی قبلاً در این مجموعه ثبت شده است."
                        })

                if "student_email" in actual_updates:
                    new_email = actual_updates["student_email"]
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1 FROM public.student_registry
                            WHERE organization_id = %s
                              AND LOWER(TRIM(student_email)) = LOWER(TRIM(%s))
                              AND id <> %s
                        )
                        """,
                        [organization_id, new_email, student_id],
                    )
                    if cursor.fetchone()[0]:
                        raise ValidationError({
                            "email": "این ایمیل قبلاً در این مجموعه ثبت شده است."
                        })

                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1 FROM public.users
                            WHERE LOWER(TRIM(email)) = LOWER(TRIM(%s))
                              AND id <> %s
                        )
                        """,
                        [new_email, old["user_id"]],
                    )
                    if cursor.fetchone()[0]:
                        raise ValidationError({
                            "email": "این ایمیل قبلاً برای حساب دیگری ثبت شده است."
                        })

                registry_updates = {
                    key: value for key, value in actual_updates.items()
                    if key in registry_fields
                }
                if requested_status is not None:
                    status_map = {
                        "active": ("VERIFIED", True, True),
                        "inactive": ("PENDING", False, False),
                        "suspended": ("VERIFIED", False, True),
                    }
                    if requested_status not in status_map:
                        raise ValidationError({"status": "وضعیت دانشجو معتبر نیست."})
                    verification_status, is_active, has_claimed = status_map[requested_status]
                    cursor.execute(
                        """
                        UPDATE public.student_registry
                        SET verification_status = %s,
                            claimed_at = CASE
                                WHEN %s THEN COALESCE(claimed_at, CURRENT_TIMESTAMP)
                                ELSE NULL
                            END,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s AND organization_id = %s
                        """,
                        [verification_status, has_claimed, student_id, organization_id],
                    )
                    cursor.execute(
                        """
                        UPDATE public.users
                        SET is_active = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s AND role = 'STUDENT'
                        """,
                        [is_active, old["user_id"]],
                    )

                if registry_updates:
                    set_clause = ", ".join(
                        f"{column} = %s" for column in registry_updates
                    )
                    cursor.execute(
                        f"""
                        UPDATE public.student_registry
                        SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s AND organization_id = %s
                        """,
                        [*registry_updates.values(), student_id, organization_id],
                    )

                account_updates = {}
                if "first_name" in actual_updates:
                    account_updates["first_name"] = actual_updates["first_name"]
                if "last_name" in actual_updates:
                    account_updates["last_name"] = actual_updates["last_name"]
                if "student_email" in actual_updates:
                    account_updates["email"] = actual_updates["student_email"]

                if account_updates:
                    set_clause = ", ".join(
                        f"{column} = %s" for column in account_updates
                    )
                    cursor.execute(
                        f"""
                        UPDATE public.users
                        SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s AND role = 'STUDENT'
                        """,
                        [*account_updates.values(), old["user_id"]],
                    )

                profile_updates = {
                    key: value for key, value in actual_updates.items()
                    if key in profile_fields
                }
                if profile_updates:
                    cursor.execute(
                        """
                        INSERT INTO public.student_profiles (user_id)
                        VALUES (%s)
                        ON CONFLICT (user_id) DO NOTHING
                        """,
                        [old["user_id"]],
                    )
                    set_clause = ", ".join(
                        f"{column} = %s" for column in profile_updates
                    )
                    cursor.execute(
                        f"""
                        UPDATE public.student_profiles
                        SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                        WHERE user_id = %s
                        """,
                        [*profile_updates.values(), old["user_id"]],
                    )

                changes = {
                    key: {"old": old.get(key), "new": value}
                    for key, value in actual_updates.items()
                }
                if requested_status is not None:
                    old_status = (
                        "inactive" if old["verification_status"] in ("PENDING", "REVOKED")
                        else "active" if old["user_is_active"]
                        else "suspended"
                    )
                    changes["status"] = {"old": old_status, "new": requested_status}

                if changes:
                    log_activity(
                        cursor=cursor,
                        actor_user_id=actor_user_id,
                        actor_role=actor_role,
                        action="ORGANIZATION_STUDENT_UPDATED",
                        entity_type="STUDENT_REGISTRY",
                        entity_id=student_id,
                        organization_id=organization_id,
                        changes=changes,
                    )

        return get_organization_student(
            organization_id=organization_id,
            student_id=student_id,
        )

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        diagnostic = getattr(cause, "diag", None)
        constraint = getattr(diagnostic, "constraint_name", None)
        if constraint == "uq_student_registry_org_number":
            raise ValidationError({
                "studentNumber": "این شماره دانشجویی قبلاً ثبت شده است."
            }) from exc
        if constraint == "uq_student_registry_org_email":
            raise ValidationError({
                "email": "این ایمیل قبلاً ثبت شده است."
            }) from exc
        if constraint == "uq_users_email":
            raise ValidationError({
                "email": "این ایمیل قبلاً برای حساب دیگری ثبت شده است."
            }) from exc
        raise


def delete_organization_student(
    *, organization_id, student_id, actor_user_id, actor_role
):
    """Soft-delete a student registry record without destroying history."""

    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT sr.user_id, sr.verification_status, sp.id AS student_profile_id
                FROM public.student_registry sr
                LEFT JOIN public.student_profiles sp ON sp.user_id = sr.user_id
                WHERE sr.organization_id = %s AND sr.id = %s
                FOR UPDATE OF sr
                """,
                [organization_id, student_id],
            )
            row = cursor.fetchone()
            if row is None:
                raise NotFound("دانشجو در این مجموعه پیدا نشد.")
            student = _row_to_dict(cursor, row)

            if student["verification_status"] == "REVOKED":
                return {"studentId": str(student_id), "alreadyDeleted": True}

            if student["student_profile_id"] is not None:
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.bed_reservations br
                        WHERE br.student_profile_id = %s
                          AND (
                              br.status = 'PENDING'
                              OR (
                                  br.status = 'APPROVED'
                                  AND (
                                      br.end_date IS NULL
                                      OR br.end_date >= CURRENT_DATE
                                  )
                              )
                          )
                    )
                    """,
                    [student["student_profile_id"]],
                )
                if cursor.fetchone()[0]:
                    raise ValidationError(
                        "دانشجو رزرو در انتظار یا رزرو تأییدشده جاری/آینده دارد؛ ابتدا وضعیت رزرو را تعیین کنید."
                    )

            cursor.execute(
                """
                UPDATE public.student_registry
                SET verification_status = 'REVOKED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s AND organization_id = %s
                """,
                [student_id, organization_id],
            )

            # Because users.is_active is account-wide, do not disable an account
            # if it still has another VERIFIED organization registration.
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.student_registry
                    WHERE user_id = %s
                      AND verification_status = 'VERIFIED'
                )
                """,
                [student["user_id"]],
            )
            has_other_verified_registration = cursor.fetchone()[0]
            if not has_other_verified_registration:
                cursor.execute(
                    """
                    UPDATE public.users
                    SET is_active = FALSE, updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s AND role = 'STUDENT'
                    """,
                    [student["user_id"]],
                )

            log_activity(
                cursor=cursor,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
                action="ORGANIZATION_STUDENT_DELETED",
                entity_type="STUDENT_REGISTRY",
                entity_id=student_id,
                organization_id=organization_id,
                changes={"verification_status": {
                    "old": student["verification_status"],
                    "new": "REVOKED",
                }},
            )

    return {"studentId": str(student_id), "alreadyDeleted": False}


def unblock_organization_student(
    *, organization_id, student_id, actor_user_id, actor_role
):
    """Reactivate a VERIFIED student account blocked by an organization admin."""

    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT sr.user_id, sr.verification_status, u.is_active
                FROM public.student_registry sr
                JOIN public.users u ON u.id = sr.user_id
                WHERE sr.organization_id = %s AND sr.id = %s
                FOR UPDATE OF sr, u
                """,
                [organization_id, student_id],
            )
            row = cursor.fetchone()
            if row is None:
                raise NotFound("دانشجو در این مجموعه پیدا نشد.")
            student = _row_to_dict(cursor, row)

            if student["verification_status"] != "VERIFIED":
                raise ValidationError(
                    "فقط دانشجوی تأییدشده‌ای که مسدود شده باشد قابل رفع مسدودی است."
                )

            already_active = bool(student["is_active"])
            if not already_active:
                cursor.execute(
                    """
                    UPDATE public.users
                    SET is_active = TRUE, updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s AND role = 'STUDENT'
                    """,
                    [student["user_id"]],
                )
                log_activity(
                    cursor=cursor,
                    actor_user_id=actor_user_id,
                    actor_role=actor_role,
                    action="ORGANIZATION_STUDENT_UNBLOCKED",
                    entity_type="STUDENT_REGISTRY",
                    entity_id=student_id,
                    organization_id=organization_id,
                    changes={"is_active": {"old": False, "new": True}},
                )

    return {"studentId": str(student_id), "alreadyActive": already_active}
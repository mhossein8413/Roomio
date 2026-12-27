import json

from django.db import connection, transaction
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from accounts.events import create_user_event, notify_organization_admins


def _row_to_dict(cursor, row):
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))



def _jsonb_array(value):
    """Normalize PostgreSQL JSONB array values to a Python list."""
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
    return value if isinstance(value, list) else []


def _reservation_payload(cursor, reservation_id, organization_id=None):
    """Build the camelCase reservation contract consumed by the frontend.

    Compatibility is intentionally null until the real AI matching feature
    exists. Tracking code is a stable deterministic representation of the
    reservation primary key; it is not a separate database column.
    """
    scope_sql = "" if organization_id is None else "AND b.organization_id = %s"
    params = [reservation_id]
    if organization_id is not None:
        params.append(organization_id)

    cursor.execute(
        f"""
        SELECT
            br.id,
            br.student_profile_id,
            br.bed_id,
            br.start_date,
            br.end_date,
            br.status,
            br.reviewed_by,
            br.reviewed_at,
            br.decision_note,
            br.created_at,
            br.updated_at,

            sp.user_id AS student_user_id,
            registry.id AS student_registry_id,
            u.first_name AS student_first_name,
            u.last_name AS student_last_name,
            u.email AS student_email,
            registry.student_number,
            registry.phone_number,
            sp.major,
            sp.degree,
            sp.entry_year,
            sp.profile_image,

            lp.sleep_schedule,
            lp.cleanliness_sensitivity,
            lp.noise_tolerance,
            lp.study_habits,
            lp.social_level,
            lp.smoking_habit,
            lp.sensitivities,

            bd.bed_number,
            r.id AS room_id,
            r.room_number,
            r.floor_number,
            b.id AS block_id,
            b.name AS building_name,

            (
                SELECT COUNT(*)
                FROM public.beds room_bed
                WHERE room_bed.room_id = r.id
                  AND room_bed.is_active = TRUE
            ) AS room_capacity,

            (
                SELECT COUNT(DISTINCT occupied_bed.id)
                FROM public.beds occupied_bed
                JOIN public.bed_reservations occupied_reservation
                  ON occupied_reservation.bed_id = occupied_bed.id
                WHERE occupied_bed.room_id = r.id
                  AND occupied_bed.is_active = TRUE
                  AND occupied_reservation.status = 'APPROVED'
                  AND occupied_reservation.start_date <= CURRENT_DATE
                  AND (
                      occupied_reservation.end_date IS NULL
                      OR occupied_reservation.end_date > CURRENT_DATE
                  )
            ) AS room_occupied,

            (
                SELECT COUNT(DISTINCT pending_bed.id)
                FROM public.beds pending_bed
                JOIN public.bed_reservations pending_reservation
                  ON pending_reservation.bed_id = pending_bed.id
                WHERE pending_bed.room_id = r.id
                  AND pending_bed.is_active = TRUE
                  AND pending_reservation.status = 'PENDING'
                  AND pending_reservation.start_date <= CURRENT_DATE
                  AND (
                      pending_reservation.end_date IS NULL
                      OR pending_reservation.end_date > CURRENT_DATE
                  )
            ) AS room_pending,

            (
                SELECT COUNT(*)
                FROM public.beds available_bed
                WHERE available_bed.room_id = r.id
                  AND available_bed.is_active = TRUE
                  AND NOT EXISTS (
                      SELECT 1
                      FROM public.bed_reservations active_reservation
                      WHERE active_reservation.bed_id = available_bed.id
                        AND active_reservation.status IN ('PENDING', 'APPROVED')
                        AND active_reservation.start_date <= CURRENT_DATE
                        AND (
                            active_reservation.end_date IS NULL
                            OR active_reservation.end_date > CURRENT_DATE
                        )
                  )
            ) AS room_available_beds

        FROM public.bed_reservations br
        JOIN public.student_profiles sp
          ON sp.id = br.student_profile_id
        JOIN public.users u
          ON u.id = sp.user_id
        LEFT JOIN LATERAL (
            SELECT sr.id, sr.student_number, sr.phone_number
            FROM public.student_registry sr
            WHERE sr.user_id = u.id
              AND sr.organization_id = (
                  SELECT block.organization_id
                  FROM public.blocks block
                  JOIN public.rooms block_room ON block_room.block_id = block.id
                  JOIN public.beds block_bed ON block_bed.room_id = block_room.id
                  WHERE block_bed.id = br.bed_id
              )
            ORDER BY sr.created_at DESC, sr.id DESC
            LIMIT 1
        ) registry ON TRUE
        LEFT JOIN public.lifestyle_profiles lp
          ON lp.student_profile_id = sp.id
        JOIN public.beds bd
          ON bd.id = br.bed_id
        JOIN public.rooms r
          ON r.id = bd.room_id
        JOIN public.blocks b
          ON b.id = r.block_id
        WHERE br.id = %s
        {scope_sql}
        """,
        params,
    )
    row = cursor.fetchone()
    if row is None:
        return None

    data = _row_to_dict(cursor, row)
    status_value = str(data["status"]).lower()
    reservation_id_value = int(data["id"])
    reviewed_at = data["reviewed_at"]
    decision_note = data["decision_note"]

    student_id = data["student_registry_id"] or data["student_profile_id"]
    lifestyle = {
        "sleepSchedule": data["sleep_schedule"] or "",
        "cleanliness": "" if data["cleanliness_sensitivity"] is None else str(data["cleanliness_sensitivity"]),
        "noiseTolerance": "" if data["noise_tolerance"] is None else str(data["noise_tolerance"]),
        "studyHabit": data["study_habits"] or "",
        "socialPersonality": "" if data["social_level"] is None else str(data["social_level"]),
        "smoking": data["smoking_habit"] or "",
        "sensitivities": _jsonb_array(data["sensitivities"]),
    }

    return {
        "id": reservation_id_value,
        "trackingCode": f"RSV-{reservation_id_value:08d}",
        "student": {
            "id": int(student_id),
            "firstName": data["student_first_name"] or "",
            "lastName": data["student_last_name"] or "",
            "studentNumber": data["student_number"] or "",
            "phone": data["phone_number"] or "",
            "email": data["student_email"] or "",
            "major": data["major"] or "",
            "degree": data["degree"] or "",
            "entryYear": data["entry_year"],
            "avatar": data["profile_image"],
            "lifestyle": lifestyle,
        },
        "room": {
            "id": int(data["room_id"]),
            "building": data["building_name"] or "",
            "roomNumber": data["room_number"],
            "floor": data["floor_number"],
            "capacity": int(data["room_capacity"] or 0),
            "occupied": int(data["room_occupied"] or 0),
            "availableBeds": int(data["room_available_beds"] or 0),
            # There is no room-configuration column in the current schema.
            "configuration": None,
            "pending": int(data["room_pending"] or 0),
        },
        # Never fabricate a compatibility score before the AI feature exists.
        "compatibility": None,
        "status": status_value,
        "requestedAt": data["created_at"],
        "reviewedAt": reviewed_at,
        "rejectionReason": decision_note if status_value == "rejected" else None,
        "bedId": int(data["bed_id"]),
        "bedNumber": data["bed_number"],
        "startDate": data["start_date"],
        "endDate": data["end_date"],
        "reviewedBy": data["reviewed_by"] if status_value in {"approved", "rejected"} else None,
        "decisionNote": decision_note,
        "cancelledBy": data["reviewed_by"] if status_value == "cancelled" else None,
        "cancelledAt": reviewed_at if status_value == "cancelled" else None,
        "cancellationReason": decision_note if status_value == "cancelled" else None,
        "createdAt": data["created_at"],
        "updatedAt": data["updated_at"],
    }


def create_bed_reservation(*, user_id, data):
    """Create a pending reservation request for an available bed.

    All database operations use raw SQL. The student profile and bed rows are
    locked in a consistent order so concurrent requests cannot both reserve
    the same bed or create overlapping active reservations for one student.
    """

    requested_start_date = data.get("start_date")
    requested_end_date = data.get("end_date")

    with transaction.atomic():
        with connection.cursor() as cursor:
            # 1. Find and lock the authenticated student's profile, and resolve
            #    the organization from the student's verified registry record.
            cursor.execute(
                """
                SELECT
                    sp.id AS student_profile_id,
                    sr.organization_id,
                    sp.gender AS student_gender
                FROM public.student_profiles sp
                JOIN public.users u
                    ON u.id = sp.user_id
                JOIN LATERAL (
                    SELECT
                        student_registry.organization_id,
                        student_registry.claimed_at,
                        student_registry.id
                    FROM public.student_registry
                    WHERE student_registry.user_id = u.id
                      AND student_registry.verification_status = 'VERIFIED'
                      AND student_registry.claimed_at IS NOT NULL
                    ORDER BY
                        student_registry.claimed_at DESC,
                        student_registry.id DESC
                    LIMIT 1
                ) sr ON TRUE
                JOIN public.organizations o
                    ON o.id = sr.organization_id
                   AND o.is_active = TRUE
                WHERE sp.user_id = %s
                  AND u.role = 'STUDENT'
                  AND u.is_active = TRUE
                FOR UPDATE OF sp
                """,
                [user_id],
            )
            student_row = cursor.fetchone()

            if student_row is None:
                raise PermissionDenied(
                    "برای حساب دانشجویی شما پروفایل فعال و تأییدشده‌ای پیدا نشد."
                )

            student_profile_id, student_organization_id, student_gender = student_row
            student_gender = (student_gender or "").upper()
            if student_gender not in {"MALE", "FEMALE"}:
                raise ValidationError({
                    "gender": "جنسیت حساب شما توسط مدیر مجموعه تعیین نشده است. امکان رزرو وجود ندارد."
                })

            # 2. Lock the target bed and ensure it belongs to the student's
            #    active organization and is itself active.
            cursor.execute(
                """
                SELECT
                    bd.id,
                    bd.bed_number,
                    r.id AS room_id,
                    r.room_number,
                    r.floor_number,
                    b.name AS building,
                    b.organization_id,
                    b.gender AS block_gender
                FROM public.beds bd
                JOIN public.rooms r
                    ON r.id = bd.room_id
                JOIN public.blocks b
                    ON b.id = r.block_id
                WHERE bd.id = %s
                  AND bd.is_active = TRUE
                  AND r.is_active = TRUE
                  AND b.is_active = TRUE
                FOR UPDATE OF bd
                """,
                [data["bed_id"]],
            )
            bed_row = cursor.fetchone()

            if bed_row is None:
                raise NotFound("تخت موردنظر پیدا نشد یا غیرفعال است.")

            bed = _row_to_dict(cursor, bed_row)

            if bed["organization_id"] != student_organization_id:
                # Do not reveal rooms or beds that belong to another tenant.
                raise NotFound("تخت موردنظر در مجموعه شما پیدا نشد.")
            if bed["block_gender"] != student_gender:
                # Do not reveal whether an opposite-gender block/bed exists.
                raise NotFound("تخت موردنظر در مجموعه شما پیدا نشد.")

            # 3. Check whether this bed already has an overlapping pending,
            #    approved, or completed reservation for the requested period.
            #    Pending rows are checked here because the DB exclusion
            #    constraint intentionally covers only APPROVED/COMPLETED.
            cursor.execute(
                """
                SELECT id, status
                FROM public.bed_reservations
                WHERE bed_id = %s
                  AND status IN ('PENDING', 'APPROVED', 'COMPLETED')
                  AND daterange(start_date, end_date, '[)') &&
                      daterange(
                          COALESCE(%s::date, CURRENT_DATE),
                          %s::date,
                          '[)'
                      )
                ORDER BY
                    CASE status
                        WHEN 'PENDING' THEN 1
                        WHEN 'APPROVED' THEN 2
                        ELSE 3
                    END,
                    id DESC
                LIMIT 1
                """,
                [data["bed_id"], requested_start_date, requested_end_date],
            )
            bed_conflict = cursor.fetchone()

            if bed_conflict is not None:
                conflict_status = bed_conflict[1]
                if conflict_status == "PENDING":
                    raise ValidationError({
                        "bed_id": "برای این تخت در بازه انتخاب‌شده درخواست دیگری در حال بررسی است."
                    })

                raise ValidationError({
                    "bed_id": "این تخت در بازه انتخاب‌شده قابل رزرو نیست."
                })

            # 4. A student may have only one overlapping pending or active
            #    reservation at a time, even if the request targets another bed.
            cursor.execute(
                """
                SELECT id, status
                FROM public.bed_reservations
                WHERE student_profile_id = %s
                  AND status IN ('PENDING', 'APPROVED', 'COMPLETED')
                  AND daterange(start_date, end_date, '[)') &&
                      daterange(
                          COALESCE(%s::date, CURRENT_DATE),
                          %s::date,
                          '[)'
                      )
                ORDER BY
                    CASE status
                        WHEN 'PENDING' THEN 1
                        WHEN 'APPROVED' THEN 2
                        ELSE 3
                    END,
                    id DESC
                LIMIT 1
                """,
                [student_profile_id, requested_start_date, requested_end_date],
            )
            student_conflict = cursor.fetchone()

            if student_conflict is not None:
                if student_conflict[1] == "PENDING":
                    raise ValidationError({
                        "bed_id": "شما برای یک بازه زمانی هم‌پوشان، درخواست رزرو در حال بررسی دارید."
                    })

                raise ValidationError({
                    "bed_id": "شما در بازه انتخاب‌شده یک رزرو فعال دارید."
                })

            # 5. Create a pending request. If the client omits start_date, the
            #    reservation starts today. A NULL end_date means no end date yet.
            cursor.execute(
                """
                INSERT INTO public.bed_reservations (
                    student_profile_id,
                    bed_id,
                    start_date,
                    end_date,
                    status
                )
                VALUES (
                    %s,
                    %s,
                    COALESCE(%s::date, CURRENT_DATE),
                    %s,
                    'PENDING'
                )
                RETURNING
                    id,
                    start_date,
                    end_date,
                    status,
                    created_at
                """,
                [
                    student_profile_id,
                    data["bed_id"],
                    requested_start_date,
                    requested_end_date,
                ],
            )
            reservation = _row_to_dict(cursor, cursor.fetchone())

            # 6. Return the reservation with useful room and bed details.
            reservation.update({
                "bed_id": bed["id"],
                "bed_number": bed["bed_number"],
                "room_id": bed["room_id"],
                "room_number": bed["room_number"],
                "floor_number": bed["floor_number"],
                "building": bed["building"],
            })

            create_user_event(
                cursor=cursor,
                recipient_user_id=user_id,
                actor_user_id=user_id,
                organization_id=student_organization_id,
                kind="ACTIVITY",
                event_type="RESERVATION_REQUESTED",
                title="درخواست رزرو ثبت شد",
                body=f"درخواست رزرو شما برای اتاق {bed['room_number']} ثبت و برای بررسی ارسال شد.",
                entity_type="RESERVATION",
                entity_id=reservation["id"],
                payload={
                    "reservationId": int(reservation["id"]),
                    "roomId": int(bed["room_id"]),
                    "roomNumber": str(bed["room_number"]),
                    "bedId": int(bed["id"]),
                    "bedNumber": str(bed["bed_number"]),
                    "status": "pending",
                },
            )
            notify_organization_admins(
                cursor=cursor,
                organization_id=student_organization_id,
                actor_user_id=user_id,
                event_type="RESERVATION_REVIEW_REQUIRED",
                title="درخواست رزرو جدید",
                body=f"برای اتاق {bed['room_number']} یک درخواست رزرو جدید ثبت شده است.",
                entity_type="RESERVATION",
                entity_id=reservation["id"],
                payload={
                    "reservationId": int(reservation["id"]),
                    "roomId": int(bed["room_id"]),
                    "roomNumber": str(bed["room_number"]),
                    "status": "pending",
                },
            )

            return _reservation_payload(cursor, reservation["id"], student_organization_id)



def get_organization_bed_reservations(
    *,
    organization_id,
    status_filter="PENDING",
    page=1,
    page_size=20,
    search=None,
):
    """List organization reservations using the frontend camelCase contract."""
    if page < 1:
        raise ValueError("Page must be greater than zero.")
    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")

    allowed_statuses = {"ALL", "PENDING", "APPROVED", "REJECTED", "CANCELLED", "COMPLETED"}
    status_filter = (status_filter or "PENDING").upper()
    if status_filter not in allowed_statuses:
        raise ValueError("Unsupported reservation status filter.")

    conditions = ["b.organization_id = %s"]
    params = [organization_id]
    if status_filter != "ALL":
        conditions.append("br.status = %s")
        params.append(status_filter)

    search_value = (search or "").strip()
    if search_value:
        conditions.append(
            """(
                u.first_name ILIKE %s
                OR u.last_name ILIKE %s
                OR CONCAT_WS(' ', u.first_name, u.last_name) ILIKE %s
                OR COALESCE(registry.student_number, '') ILIKE %s
                OR r.room_number ILIKE %s
                OR b.name ILIKE %s
                OR br.id::text ILIKE %s
            )"""
        )
        pattern = f"%{search_value}%"
        params.extend([pattern] * 7)

    where_sql = " AND ".join(conditions)
    base_from = f"""
        FROM public.bed_reservations br
        JOIN public.beds bd ON bd.id = br.bed_id
        JOIN public.rooms r ON r.id = bd.room_id
        JOIN public.blocks b ON b.id = r.block_id
        JOIN public.student_profiles sp ON sp.id = br.student_profile_id
        JOIN public.users u ON u.id = sp.user_id
        LEFT JOIN LATERAL (
            SELECT sr.id, sr.student_number
            FROM public.student_registry sr
            WHERE sr.user_id = u.id
              AND sr.organization_id = b.organization_id
            ORDER BY sr.created_at DESC, sr.id DESC
            LIMIT 1
        ) registry ON TRUE
        WHERE {where_sql}
    """

    offset = (page - 1) * page_size
    with connection.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) " + base_from, params)
        total_count = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT br.id
            """ + base_from + """
            ORDER BY
                CASE br.status
                    WHEN 'PENDING' THEN 0
                    WHEN 'APPROVED' THEN 1
                    ELSE 2
                END,
                br.created_at DESC,
                br.id DESC
            LIMIT %s OFFSET %s
            """,
            [*params, page_size, offset],
        )
        reservation_ids = [row[0] for row in cursor.fetchall()]
        reservations = [
            _reservation_payload(cursor, reservation_id, organization_id)
            for reservation_id in reservation_ids
        ]

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "count": total_count,
        "page": page,
        "pageSize": page_size,
        "totalPages": total_pages,
        "nextPage": page + 1 if page < total_pages else None,
        "previousPage": page - 1 if page > 1 else None,
        "reservations": reservations,
    }


def get_organization_bed_reservation_detail(*, organization_id, reservation_id):
    """Retrieve one reservation scoped to the administrator's organization."""
    with connection.cursor() as cursor:
        payload = _reservation_payload(cursor, reservation_id, organization_id)
    if payload is None:
        from rest_framework.exceptions import NotFound
        raise NotFound("رزرو موردنظر در این مجموعه پیدا نشد.")
    return payload


def review_bed_reservation(
    *,
    organization_id,
    reservation_id,
    actor_user_id,
    action,
    decision_note=None,
):
    """Approve or reject a pending reservation, scoped to an organization.

    Locks are acquired in the same order as create_bed_reservation:
    student profile first, then bed, then reservation. This serializes
    competing requests and reviews without changing the existing schema.
    """

    action = (action or "").upper()
    if action not in {"APPROVE", "REJECT"}:
        raise ValidationError({"action": "عملیات باید APPROVE یا REJECT باشد."})

    note = (decision_note or "").strip() or None
    if action == "REJECT" and not note:
        raise ValidationError({
            "decision_note": "برای رد درخواست، ثبت دلیل تصمیم الزامی است."
        })

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                # Resolve identifiers and enforce organization scope first.
                cursor.execute(
                    """
                    SELECT br.student_profile_id, br.bed_id
                    FROM public.bed_reservations br
                    JOIN public.beds bd ON bd.id = br.bed_id
                    JOIN public.rooms r ON r.id = bd.room_id
                    JOIN public.blocks b ON b.id = r.block_id
                    WHERE br.id = %s
                      AND b.organization_id = %s
                    """,
                    [reservation_id, organization_id],
                )
                target = cursor.fetchone()
                if target is None:
                    raise NotFound("درخواست رزرو در این مجموعه پیدا نشد.")

                student_profile_id, bed_id = target

                # Lock order matches the create-request service.
                cursor.execute(
                    """
                    SELECT id
                    FROM public.student_profiles
                    WHERE id = %s
                    FOR UPDATE
                    """,
                    [student_profile_id],
                )
                if cursor.fetchone() is None:
                    raise NotFound("پروفایل دانشجو پیدا نشد.")
                cursor.execute(
                    "SELECT gender FROM public.student_profiles WHERE id = %s",
                    [student_profile_id],
                )
                student_gender_row = cursor.fetchone()
                student_gender = (
                    (student_gender_row[0] or "").upper()
                    if student_gender_row else ""
                )

                cursor.execute(
                    """
                    SELECT
                        bd.id,
                        bd.bed_number,
                        bd.is_active AS bed_is_active,
                        r.id AS room_id,
                        r.room_number,
                        r.floor_number,
                        r.is_active AS room_is_active,
                        b.name AS building,
                        b.is_active AS block_is_active,
                        b.organization_id,
                        b.gender AS block_gender
                    FROM public.beds bd
                    JOIN public.rooms r ON r.id = bd.room_id
                    JOIN public.blocks b ON b.id = r.block_id
                    WHERE bd.id = %s
                      AND b.organization_id = %s
                    FOR UPDATE OF bd
                    """,
                    [bed_id, organization_id],
                )
                bed_row = cursor.fetchone()
                if bed_row is None:
                    raise NotFound("تخت درخواست‌شده در این مجموعه پیدا نشد.")
                bed = _row_to_dict(cursor, bed_row)

                cursor.execute(
                    """
                    SELECT
                        br.id,
                        br.student_profile_id,
                        br.bed_id,
                        br.start_date,
                        br.end_date,
                        br.status,
                        br.created_at
                    FROM public.bed_reservations br
                    JOIN public.beds bd ON bd.id = br.bed_id
                    JOIN public.rooms r ON r.id = bd.room_id
                    JOIN public.blocks b ON b.id = r.block_id
                    WHERE br.id = %s
                      AND b.organization_id = %s
                    FOR UPDATE OF br
                    """,
                    [reservation_id, organization_id],
                )
                reservation_row = cursor.fetchone()
                if reservation_row is None:
                    raise NotFound("درخواست رزرو در این مجموعه پیدا نشد.")
                reservation = _row_to_dict(cursor, reservation_row)

                if reservation["status"] != "PENDING":
                    raise ValidationError({
                        "status": "این درخواست قبلاً بررسی شده و دیگر در انتظار تصمیم نیست."
                    })

                if action == "APPROVE":
                    if student_gender not in {"MALE", "FEMALE"} or bed["block_gender"] != student_gender:
                        raise ValidationError({
                            "reservation": "جنسیت دانشجو با جنسیت بلوک مقصد مطابقت ندارد؛ رزرو قابل تأیید نیست."
                        })
                    if not (
                        bed["bed_is_active"]
                        and bed["room_is_active"]
                        and bed["block_is_active"]
                    ):
                        raise ValidationError({
                            "bed_id": "تخت، اتاق یا بلوک غیرفعال است و امکان تأیید رزرو وجود ندارد."
                        })

                    # Check overlapping requests/reservations for this bed.
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1
                            FROM public.bed_reservations other
                            WHERE other.bed_id = %s
                              AND other.id <> %s
                              AND other.status IN ('PENDING', 'APPROVED', 'COMPLETED')
                              AND daterange(other.start_date, other.end_date, '[)')
                                  && daterange(%s, %s, '[)')
                        )
                        """,
                        [
                            bed_id,
                            reservation_id,
                            reservation["start_date"],
                            reservation["end_date"],
                        ],
                    )
                    if cursor.fetchone()[0]:
                        raise ValidationError({
                            "reservation": "این تخت در بازه زمانی درخواست، درخواست یا رزرو متعارض دیگری دارد."
                        })

                    # Check overlapping requests/reservations for this student.
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1
                            FROM public.bed_reservations other
                            WHERE other.student_profile_id = %s
                              AND other.id <> %s
                              AND other.status IN ('PENDING', 'APPROVED', 'COMPLETED')
                              AND daterange(other.start_date, other.end_date, '[)')
                                  && daterange(%s, %s, '[)')
                        )
                        """,
                        [
                            student_profile_id,
                            reservation_id,
                            reservation["start_date"],
                            reservation["end_date"],
                        ],
                    )
                    if cursor.fetchone()[0]:
                        raise ValidationError({
                            "reservation": "دانشجو در این بازه زمانی درخواست یا رزرو متعارض دیگری دارد."
                        })

                    new_status = "APPROVED"
                else:
                    new_status = "REJECTED"

                cursor.execute(
                    """
                    UPDATE public.bed_reservations
                    SET status = %s,
                        reviewed_by = %s,
                        reviewed_at = CURRENT_TIMESTAMP,
                        decision_note = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    RETURNING
                        id,
                        student_profile_id,
                        bed_id,
                        start_date,
                        end_date,
                        status,
                        reviewed_by,
                        reviewed_at,
                        decision_note,
                        created_at,
                        updated_at
                    """,
                    [new_status, actor_user_id, note, reservation_id],
                )
                reviewed = _row_to_dict(cursor, cursor.fetchone())

                cursor.execute(
                    """
                    SELECT
                        u.id AS student_user_id,
                        u.first_name AS student_first_name,
                        u.last_name AS student_last_name,
                        registry.student_number
                    FROM public.student_profiles sp
                    JOIN public.users u ON u.id = sp.user_id
                    LEFT JOIN LATERAL (
                        SELECT sr.student_number
                        FROM public.student_registry sr
                        WHERE sr.user_id = u.id
                          AND sr.organization_id = %s
                        ORDER BY sr.created_at DESC, sr.id DESC
                        LIMIT 1
                    ) registry ON TRUE
                    WHERE sp.id = %s
                    """,
                    [organization_id, student_profile_id],
                )
                student_row = cursor.fetchone()
                student_columns = [column[0] for column in cursor.description]
                student = dict(zip(student_columns, student_row)) if student_row else {}

                new_status_lower = new_status.lower()
                if student.get("student_user_id"):
                    create_user_event(
                        cursor=cursor,
                        recipient_user_id=student["student_user_id"],
                        actor_user_id=actor_user_id,
                        organization_id=organization_id,
                        kind="NOTIFICATION",
                        event_type=(
                            "RESERVATION_APPROVED"
                            if new_status == "APPROVED"
                            else "RESERVATION_REJECTED"
                        ),
                        title=(
                            "درخواست رزرو تأیید شد"
                            if new_status == "APPROVED"
                            else "درخواست رزرو رد شد"
                        ),
                        body=(
                            f"درخواست رزرو اتاق {bed['room_number']} تأیید شد."
                            if new_status == "APPROVED"
                            else f"درخواست رزرو اتاق {bed['room_number']} رد شد."
                        ),
                        entity_type="RESERVATION",
                        entity_id=reservation_id,
                        payload={
                            "reservationId": int(reservation_id),
                            "roomId": int(bed["room_id"]),
                            "roomNumber": str(bed["room_number"]),
                            "status": new_status_lower,
                            "decisionNote": note,
                        },
                    )
                create_user_event(
                    cursor=cursor,
                    recipient_user_id=actor_user_id,
                    actor_user_id=actor_user_id,
                    organization_id=organization_id,
                    kind="ACTIVITY",
                    event_type="RESERVATION_REVIEWED",
                    title=(
                        "درخواست رزرو تأیید شد"
                        if new_status == "APPROVED"
                        else "درخواست رزرو رد شد"
                    ),
                    body=f"درخواست رزرو اتاق {bed['room_number']} بررسی شد.",
                    entity_type="RESERVATION",
                    entity_id=reservation_id,
                    payload={
                        "reservationId": int(reservation_id),
                        "roomId": int(bed["room_id"]),
                        "roomNumber": str(bed["room_number"]),
                        "status": new_status_lower,
                    },
                )

                reviewed.update({
                    "bed_number": bed["bed_number"],
                    "room_id": bed["room_id"],
                    "room_number": bed["room_number"],
                    "floor_number": bed["floor_number"],
                    "building": bed["building"],
                    **student,
                })
                return _reservation_payload(cursor, reservation_id, organization_id)

    except Exception as exc:
        # Translate database exclusion-constraint failures into a useful API error.
        from django.db import IntegrityError

        if isinstance(exc, IntegrityError):
            cause = getattr(exc, "__cause__", None)
            diagnostic = getattr(cause, "diag", None)
            constraint_name = getattr(diagnostic, "constraint_name", None)
            if constraint_name == "ex_bed_reservations_bed_period":
                raise ValidationError({
                    "reservation": "این تخت در بازه زمانی درخواست قبلاً رزرو شده است."
                }) from exc
            if constraint_name == "ex_bed_reservations_student_period":
                raise ValidationError({
                    "reservation": "دانشجو در بازه زمانی درخواست، رزرو دیگری دارد."
                }) from exc
        raise



def get_student_bed_reservations(
    *,
    user_id,
    status_filter="ALL",
    page=1,
    page_size=20,
):
    """List reservations for the authenticated student in camelCase."""
    if page < 1:
        raise ValueError("Page must be greater than zero.")
    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")

    allowed_statuses = {"ALL", "PENDING", "APPROVED", "REJECTED", "CANCELLED", "COMPLETED"}
    status_filter = (status_filter or "ALL").upper()
    if status_filter not in allowed_statuses:
        raise ValueError("Unsupported reservation status filter.")

    status_clause = "" if status_filter == "ALL" else "AND br.status = %s"
    offset = (page - 1) * page_size

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT sp.id
            FROM public.student_profiles sp
            JOIN public.users u ON u.id = sp.user_id
            WHERE sp.user_id = %s
              AND u.role = 'STUDENT'
              AND u.is_active = TRUE
            LIMIT 1
            """,
            [user_id],
        )
        profile_row = cursor.fetchone()
        if profile_row is None:
            raise PermissionDenied("برای حساب دانشجویی شما پروفایل فعالی پیدا نشد.")
        student_profile_id = profile_row[0]

        params = [student_profile_id]
        if status_filter != "ALL":
            params.append(status_filter)

        base_from = f"""
            FROM public.bed_reservations br
            WHERE br.student_profile_id = %s
            {status_clause}
        """
        cursor.execute("SELECT COUNT(*) " + base_from, params)
        total_count = cursor.fetchone()[0]

        cursor.execute(
            "SELECT br.id " + base_from +
            " ORDER BY br.created_at DESC, br.id DESC LIMIT %s OFFSET %s",
            [*params, page_size, offset],
        )
        reservation_ids = [row[0] for row in cursor.fetchall()]
        reservations = [
            _reservation_payload(cursor, reservation_id)
            for reservation_id in reservation_ids
        ]

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "count": total_count,
        "page": page,
        "pageSize": page_size,
        "totalPages": total_pages,
        "nextPage": page + 1 if page < total_pages else None,
        "previousPage": page - 1 if page > 1 else None,
        "reservations": reservations,
    }


def cancel_bed_reservation(*, user_id, reservation_id):
    """Cancel a pending reservation owned by the authenticated student.

    Locks are acquired in the same order used by create and review:
    student profile -> bed -> reservation. This prevents a race between
    student cancellation and an administrator's approval/rejection.
    """

    with transaction.atomic():
        with connection.cursor() as cursor:
            # Resolve the reservation only if it belongs to this user.
            cursor.execute(
                """
                SELECT br.student_profile_id, br.bed_id
                FROM public.bed_reservations br
                JOIN public.student_profiles sp
                    ON sp.id = br.student_profile_id
                JOIN public.users u
                    ON u.id = sp.user_id
                WHERE br.id = %s
                  AND sp.user_id = %s
                  AND u.role = 'STUDENT'
                  AND u.is_active = TRUE
                """,
                [reservation_id, user_id],
            )
            target = cursor.fetchone()
            if target is None:
                raise NotFound("درخواست رزرو موردنظر پیدا نشد.")

            student_profile_id, bed_id = target

            # Lock the student profile first (same lock order as create/review).
            cursor.execute(
                """
                SELECT id
                FROM public.student_profiles
                WHERE id = %s AND user_id = %s
                FOR UPDATE
                """,
                [student_profile_id, user_id],
            )
            if cursor.fetchone() is None:
                raise NotFound("پروفایل دانشجو پیدا نشد.")

            # Lock the bed even if it has since been deactivated; cancellation
            # must remain possible for an existing pending request.
            cursor.execute(
                """
                SELECT
                    bd.id,
                    bd.bed_number,
                    r.id AS room_id,
                    r.room_number,
                    r.floor_number,
                    b.name AS building,
                    b.organization_id
                FROM public.beds bd
                JOIN public.rooms r ON r.id = bd.room_id
                JOIN public.blocks b ON b.id = r.block_id
                WHERE bd.id = %s
                FOR UPDATE OF bd
                """,
                [bed_id],
            )
            bed_row = cursor.fetchone()
            if bed_row is None:
                raise NotFound("تخت درخواست‌شده پیدا نشد.")
            bed = _row_to_dict(cursor, bed_row)

            # Re-read and lock the reservation after acquiring parent locks.
            cursor.execute(
                """
                SELECT id, status
                FROM public.bed_reservations
                WHERE id = %s
                  AND student_profile_id = %s
                FOR UPDATE
                """,
                [reservation_id, student_profile_id],
            )
            reservation_row = cursor.fetchone()
            if reservation_row is None:
                raise NotFound("درخواست رزرو موردنظر پیدا نشد.")

            if reservation_row[1] != "PENDING":
                raise ValidationError({
                    "status": "فقط درخواست‌های در انتظار بررسی قابل لغو هستند."
                })

            cursor.execute(
                """
                UPDATE public.bed_reservations
                SET status = 'CANCELLED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING
                    id,
                    student_profile_id,
                    bed_id,
                    start_date,
                    end_date,
                    status,
                    reviewed_by,
                    reviewed_at,
                    decision_note,
                    created_at,
                    updated_at
                """,
                [reservation_id],
            )
            reservation = _row_to_dict(cursor, cursor.fetchone())
            reservation.update({
                "bed_number": bed["bed_number"],
                "room_id": bed["room_id"],
                "room_number": bed["room_number"],
                "floor_number": bed["floor_number"],
                "building": bed["building"],
            })
            organization_id = bed["organization_id"]
            create_user_event(
                cursor=cursor,
                recipient_user_id=user_id,
                actor_user_id=user_id,
                organization_id=organization_id,
                kind="ACTIVITY",
                event_type="RESERVATION_CANCELLED_BY_STUDENT",
                title="درخواست رزرو لغو شد",
                body=f"درخواست رزرو اتاق {bed['room_number']} توسط شما لغو شد.",
                entity_type="RESERVATION",
                entity_id=reservation_id,
                payload={"reservationId": int(reservation_id), "roomNumber": str(bed["room_number"]), "status": "cancelled"},
            )
            notify_organization_admins(
                cursor=cursor,
                organization_id=organization_id,
                actor_user_id=user_id,
                event_type="RESERVATION_CANCELLED_BY_STUDENT",
                title="درخواست رزرو لغو شد",
                body=f"درخواست رزرو اتاق {bed['room_number']} توسط دانشجو لغو شد.",
                entity_type="RESERVATION",
                entity_id=reservation_id,
                payload={"reservationId": int(reservation_id), "roomNumber": str(bed["room_number"]), "status": "cancelled"},
            )
            return _reservation_payload(cursor, reservation_id)



def cancel_organization_bed_reservation(
    *,
    organization_id,
    reservation_id,
    actor_user_id,
    cancellation_reason=None,
):
    """Cancel a pending or approved reservation by its own organization admin.

    This is a soft state transition only. Reservation history and all related
    records are preserved. Admin identity/time are stored in the existing
    reviewed_by/reviewed_at columns, while the reason is stored in
    decision_note. Lock order follows create/review/student-cancel services:
    student profile -> bed -> reservation.
    """

    note = (cancellation_reason or "").strip() or None

    with transaction.atomic():
        with connection.cursor() as cursor:
            # Resolve the tenant-scoped reservation before acquiring locks.
            cursor.execute(
                """
                SELECT
                    br.student_profile_id,
                    br.bed_id
                FROM public.bed_reservations br
                JOIN public.beds bd
                    ON bd.id = br.bed_id
                JOIN public.rooms r
                    ON r.id = bd.room_id
                JOIN public.blocks b
                    ON b.id = r.block_id
                WHERE br.id = %s
                  AND b.organization_id = %s
                """,
                [reservation_id, organization_id],
            )
            target = cursor.fetchone()
            if target is None:
                raise NotFound("رزرو موردنظر در این مجموعه پیدا نشد.")

            student_profile_id, bed_id = target

            # Keep the same lock order as reservation create/review/cancel.
            cursor.execute(
                """
                SELECT id
                FROM public.student_profiles
                WHERE id = %s
                FOR UPDATE
                """,
                [student_profile_id],
            )
            if cursor.fetchone() is None:
                raise NotFound("پروفایل دانشجوی رزرو پیدا نشد.")

            # Lock the bed even if it is inactive; admin cancellation must
            # remain possible after a room/bed has been soft-deactivated.
            cursor.execute(
                """
                SELECT
                    bd.id,
                    bd.bed_number,
                    r.id AS room_id,
                    r.room_number,
                    r.floor_number,
                    b.id AS block_id,
                    b.name AS building_name
                FROM public.beds bd
                JOIN public.rooms r
                    ON r.id = bd.room_id
                JOIN public.blocks b
                    ON b.id = r.block_id
                WHERE bd.id = %s
                FOR UPDATE OF bd
                """,
                [bed_id],
            )
            bed_row = cursor.fetchone()
            if bed_row is None:
                raise NotFound("تخت رزرو موردنظر پیدا نشد.")
            bed = _row_to_dict(cursor, bed_row)

            # Lock and re-read the reservation after parent locks.
            cursor.execute(
                """
                SELECT
                    id,
                    student_profile_id,
                    bed_id,
                    start_date,
                    end_date,
                    status
                FROM public.bed_reservations
                WHERE id = %s
                  AND student_profile_id = %s
                  AND bed_id = %s
                FOR UPDATE
                """,
                [reservation_id, student_profile_id, bed_id],
            )
            reservation_row = cursor.fetchone()
            if reservation_row is None:
                raise NotFound("رزرو موردنظر در این مجموعه پیدا نشد.")
            reservation = _row_to_dict(cursor, reservation_row)

            if reservation["status"] == "CANCELLED":
                raise ValidationError({
                    "status": "این رزرو قبلاً لغو شده است."
                })

            if reservation["status"] not in {"PENDING", "APPROVED"}:
                raise ValidationError({
                    "status": "فقط رزروهای در انتظار یا تأییدشده قابل لغو توسط مدیر مجموعه هستند."
                })

            # Do not cancel a reservation while an active relocation depends
            # on it as the source, target occupant, or requested destination.
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.relocation_requests lr
                    WHERE lr.status IN ('PENDING', 'WAITING_STUDENT')
                      AND (
                          lr.current_reservation_id = %s
                          OR lr.target_reservation_id = %s
                          OR lr.requested_bed_id = %s
                      )
                )
                """,
                [reservation_id, reservation_id, bed_id],
            )
            if cursor.fetchone()[0]:
                raise ValidationError({
                    "reservation": (
                        "این رزرو در یک درخواست جابه‌جایی فعال استفاده شده است؛ "
                        "ابتدا درخواست جابه‌جایی را تعیین تکلیف کنید."
                    )
                })

            # Store admin identity/time using the existing review metadata.
            cursor.execute(
                """
                UPDATE public.bed_reservations
                SET
                    status = 'CANCELLED',
                    reviewed_by = %s,
                    reviewed_at = CURRENT_TIMESTAMP,
                    decision_note = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING
                    id,
                    student_profile_id,
                    bed_id,
                    start_date,
                    end_date,
                    status,
                    reviewed_by,
                    reviewed_at,
                    decision_note,
                    created_at,
                    updated_at
                """,
                [actor_user_id, note, reservation_id],
            )
            cancelled = _row_to_dict(cursor, cursor.fetchone())

            cursor.execute(
                "SELECT user_id FROM public.student_profiles WHERE id = %s",
                [student_profile_id],
            )
            student_user_row = cursor.fetchone()
            student_user_id = student_user_row[0] if student_user_row else None
            if student_user_id:
                create_user_event(
                    cursor=cursor,
                    recipient_user_id=student_user_id,
                    actor_user_id=actor_user_id,
                    organization_id=organization_id,
                    kind="NOTIFICATION",
                    event_type="RESERVATION_CANCELLED_BY_ADMIN",
                    title="رزرو شما توسط مدیر لغو شد",
                    body=f"رزرو اتاق {bed['room_number']} توسط مدیر مجموعه لغو شد.",
                    entity_type="RESERVATION",
                    entity_id=reservation_id,
                    payload={
                        "reservationId": int(reservation_id),
                        "roomId": int(bed["room_id"]),
                        "roomNumber": str(bed["room_number"]),
                        "status": "cancelled",
                        "cancellationReason": note,
                    },
                )
            create_user_event(
                cursor=cursor,
                recipient_user_id=actor_user_id,
                actor_user_id=actor_user_id,
                organization_id=organization_id,
                kind="ACTIVITY",
                event_type="RESERVATION_CANCELLED_BY_ADMIN",
                title="رزرو لغو شد",
                body=f"رزرو اتاق {bed['room_number']} توسط شما لغو شد.",
                entity_type="RESERVATION",
                entity_id=reservation_id,
                payload={"reservationId": int(reservation_id), "roomNumber": str(bed["room_number"]), "status": "cancelled"},
            )

            return _reservation_payload(cursor, reservation_id, organization_id)

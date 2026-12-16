from django.db import connection, transaction
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError


def _row_to_dict(cursor, row):
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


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
                    sr.organization_id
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

            student_profile_id, student_organization_id = student_row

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
                    b.organization_id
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

            return reservation



def get_organization_bed_reservations(
    *,
    organization_id,
    status_filter="PENDING",
    page=1,
    page_size=20,
):
    """List bed reservation requests belonging to one organization."""

    if page < 1:
        raise ValueError("Page must be greater than zero.")
    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")

    allowed_statuses = {
        "ALL", "PENDING", "APPROVED", "REJECTED", "CANCELLED", "COMPLETED"
    }
    status_filter = (status_filter or "PENDING").upper()
    if status_filter not in allowed_statuses:
        raise ValueError("Unsupported reservation status filter.")

    offset = (page - 1) * page_size
    status_sql = "" if status_filter == "ALL" else "AND br.status = %s"
    params = [organization_id]
    if status_filter != "ALL":
        params.append(status_filter)

    base_from = f"""
        FROM public.bed_reservations br
        JOIN public.beds bd ON bd.id = br.bed_id
        JOIN public.rooms r ON r.id = bd.room_id
        JOIN public.blocks b ON b.id = r.block_id
        JOIN public.student_profiles sp ON sp.id = br.student_profile_id
        JOIN public.users u ON u.id = sp.user_id
        LEFT JOIN LATERAL (
            SELECT sr.student_number
            FROM public.student_registry sr
            WHERE sr.user_id = u.id
              AND sr.organization_id = b.organization_id
            ORDER BY sr.created_at DESC, sr.id DESC
            LIMIT 1
        ) registry ON TRUE
        WHERE b.organization_id = %s
        {status_sql}
    """

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT COUNT(*) " + base_from,
            params,
        )
        total_count = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT
                br.id,
                br.student_profile_id,
                u.id AS student_user_id,
                u.first_name AS student_first_name,
                u.last_name AS student_last_name,
                registry.student_number,
                br.bed_id,
                bd.bed_number,
                r.id AS room_id,
                r.room_number,
                r.floor_number,
                b.name AS building,
                br.start_date,
                br.end_date,
                br.status,
                br.reviewed_by,
                br.reviewed_at,
                br.decision_note,
                br.created_at,
                br.updated_at
            """ + base_from + """
            ORDER BY
                CASE br.status WHEN 'PENDING' THEN 0 ELSE 1 END,
                br.created_at DESC,
                br.id DESC
            LIMIT %s OFFSET %s
            """,
            [*params, page_size, offset],
        )
        columns = [column[0] for column in cursor.description]
        reservations = [
            dict(zip(columns, row)) for row in cursor.fetchall()
        ]

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": page + 1 if page < total_pages else None,
        "previous_page": page - 1 if page > 1 else None,
        "reservations": reservations,
    }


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
                        b.organization_id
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

                reviewed.update({
                    "bed_number": bed["bed_number"],
                    "room_id": bed["room_id"],
                    "room_number": bed["room_number"],
                    "floor_number": bed["floor_number"],
                    "building": bed["building"],
                    **student,
                })
                return reviewed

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
    """List all bed reservations belonging to the authenticated student."""

    if page < 1:
        raise ValueError("Page must be greater than zero.")
    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")

    allowed_statuses = {
        "ALL", "PENDING", "APPROVED", "REJECTED", "CANCELLED", "COMPLETED"
    }
    status_filter = (status_filter or "ALL").upper()
    if status_filter not in allowed_statuses:
        raise ValueError("Unsupported reservation status filter.")

    offset = (page - 1) * page_size
    status_sql = "" if status_filter == "ALL" else "AND br.status = %s"

    with connection.cursor() as cursor:
        # Resolve the profile from the authenticated user. The client never
        # supplies a student_profile_id, preventing horizontal data access.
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
            raise PermissionDenied(
                "برای حساب دانشجویی شما پروفایل فعالی پیدا نشد."
            )
        student_profile_id = profile_row[0]

        base_from = f"""
            FROM public.bed_reservations br
            JOIN public.student_profiles sp
                ON sp.id = br.student_profile_id
            JOIN public.users u
                ON u.id = sp.user_id
            JOIN public.beds bd
                ON bd.id = br.bed_id
            JOIN public.rooms r
                ON r.id = bd.room_id
            JOIN public.blocks b
                ON b.id = r.block_id
            LEFT JOIN public.users reviewer
                ON reviewer.id = br.reviewed_by
            LEFT JOIN LATERAL (
                SELECT sr.student_number
                FROM public.student_registry sr
                WHERE sr.user_id = u.id
                  AND sr.organization_id = b.organization_id
                ORDER BY sr.created_at DESC, sr.id DESC
                LIMIT 1
            ) registry ON TRUE
            WHERE br.student_profile_id = %s
            {status_sql}
        """
        params = [student_profile_id]
        if status_filter != "ALL":
            params.append(status_filter)

        cursor.execute("SELECT COUNT(*) " + base_from, params)
        total_count = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT
                br.id,
                br.student_profile_id,
                br.bed_id,
                bd.bed_number,
                r.id AS room_id,
                r.room_number,
                r.floor_number,
                b.id AS block_id,
                b.organization_id,
                b.name AS building,
                registry.student_number,
                br.start_date,
                br.end_date,
                br.status,
                br.reviewed_by,
                CASE
                    WHEN reviewer.id IS NULL THEN NULL
                    ELSE CONCAT_WS(' ', reviewer.first_name, reviewer.last_name)
                END AS reviewer_name,
                br.reviewed_at,
                br.decision_note,
                br.created_at,
                br.updated_at
            """ + base_from + """
            ORDER BY br.created_at DESC, br.id DESC
            LIMIT %s OFFSET %s
            """,
            [*params, page_size, offset],
        )
        columns = [column[0] for column in cursor.description]
        reservations = [
            dict(zip(columns, row)) for row in cursor.fetchall()
        ]

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": page + 1 if page < total_pages else None,
        "previous_page": page - 1 if page > 1 else None,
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
                    b.name AS building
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
            return reservation

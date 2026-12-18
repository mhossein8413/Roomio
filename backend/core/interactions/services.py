from django.db import IntegrityError, connection, transaction
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from django.utils.timezone import localdate


def _row_to_dict(cursor, row):
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def _date_range_overlaps(cursor, *, bed_id, start_date, end_date, exclude_reservation_id):
    """Return whether another reservation overlaps the requested stay period."""
    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM public.bed_reservations br
            WHERE br.bed_id = %s
              AND br.id <> %s
              AND br.status IN ('PENDING', 'APPROVED', 'COMPLETED')
              AND daterange(br.start_date, br.end_date, '[)')
                  && daterange(%s::date, %s::date, '[)')
        )
        """,
        [bed_id, exclude_reservation_id, start_date, end_date],
    )
    return cursor.fetchone()[0]


def _student_has_overlapping_reservation(
    cursor,
    *,
    student_profile_id,
    start_date,
    end_date,
    exclude_reservation_id,
):
    """Pending rows need an explicit check; exclusion constraints cover approved rows."""
    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM public.bed_reservations br
            WHERE br.student_profile_id = %s
              AND br.id <> %s
              AND br.status IN ('PENDING', 'APPROVED', 'COMPLETED')
              AND daterange(br.start_date, br.end_date, '[)')
                  && daterange(%s::date, %s::date, '[)')
        )
        """,
        [student_profile_id, exclude_reservation_id, start_date, end_date],
    )
    return cursor.fetchone()[0]


def _get_relocation_request_summary(cursor, relocation_request_id):
    cursor.execute(
        """
        SELECT
            rr.id,
            rr.current_reservation_id,
            rr.requested_bed_id,
            rr.target_reservation_id,
            rr.requested_move_date,
            rr.reason,
            rr.status,
            rr.target_student_response,
            rr.target_student_responded_at,
            rr.target_student_note,
            rr.reviewed_by,
            rr.reviewed_at,
            rr.decision_note,
            rr.resulting_reservation_id,
            rr.resulting_target_reservation_id,
            rr.created_at,
            rr.updated_at,
            requester.id AS requester_user_id,
            requester.first_name AS requester_first_name,
            requester.last_name AS requester_last_name,
            requester_registry.student_number AS requester_student_number,
            current_bed.id AS current_bed_id,
            current_bed.bed_number AS current_bed_number,
            current_room.id AS current_room_id,
            current_room.room_number AS current_room_number,
            current_room.floor_number AS current_floor_number,
            current_block.id AS current_block_id,
            current_block.name AS current_building,
            target_bed.id AS target_bed_id,
            target_bed.bed_number AS target_bed_number,
            target_room.id AS target_room_id,
            target_room.room_number AS target_room_number,
            target_room.floor_number AS target_floor_number,
            target_block.id AS target_block_id,
            target_block.name AS target_building,
            target_user.id AS target_student_user_id,
            target_user.first_name AS target_student_first_name,
            target_user.last_name AS target_student_last_name,
            target_registry.student_number AS target_student_number
        FROM public.relocation_requests rr
        JOIN public.bed_reservations current_reservation
            ON current_reservation.id = rr.current_reservation_id
        JOIN public.student_profiles requester_profile
            ON requester_profile.id = current_reservation.student_profile_id
        JOIN public.users requester
            ON requester.id = requester_profile.user_id
        LEFT JOIN LATERAL (
            SELECT sr.student_number
            FROM public.student_registry sr
            WHERE sr.user_id = requester.id
            ORDER BY sr.claimed_at DESC NULLS LAST, sr.id DESC
            LIMIT 1
        ) requester_registry ON TRUE
        JOIN public.beds current_bed
            ON current_bed.id = current_reservation.bed_id
        JOIN public.rooms current_room
            ON current_room.id = current_bed.room_id
        JOIN public.blocks current_block
            ON current_block.id = current_room.block_id
        JOIN public.beds target_bed
            ON target_bed.id = rr.requested_bed_id
        JOIN public.rooms target_room
            ON target_room.id = target_bed.room_id
        JOIN public.blocks target_block
            ON target_block.id = target_room.block_id
        LEFT JOIN public.bed_reservations target_reservation
            ON target_reservation.id = rr.target_reservation_id
        LEFT JOIN public.student_profiles target_profile
            ON target_profile.id = target_reservation.student_profile_id
        LEFT JOIN public.users target_user
            ON target_user.id = target_profile.user_id
        LEFT JOIN LATERAL (
            SELECT sr.student_number
            FROM public.student_registry sr
            WHERE sr.user_id = target_user.id
            ORDER BY sr.claimed_at DESC NULLS LAST, sr.id DESC
            LIMIT 1
        ) target_registry ON TRUE
        WHERE rr.id = %s
        """,
        [relocation_request_id],
    )
    row = cursor.fetchone()
    if row is None:
        raise NotFound("درخواست جابه‌جایی پیدا نشد.")

    result = _row_to_dict(cursor, row)
    target_student = None
    if result["target_student_user_id"] is not None:
        target_student = {
            "user_id": result["target_student_user_id"],
            "first_name": result["target_student_first_name"],
            "last_name": result["target_student_last_name"],
            "student_number": result["target_student_number"],
        }

    return {
        "id": result["id"],
        "current_reservation_id": result["current_reservation_id"],
        "requested_bed_id": result["requested_bed_id"],
        "target_reservation_id": result["target_reservation_id"],
        "requested_move_date": result["requested_move_date"],
        "reason": result["reason"],
        "status": result["status"],
        "target_student_response": result["target_student_response"],
        "target_student_responded_at": result["target_student_responded_at"],
        "target_student_note": result["target_student_note"],
        "reviewed_by": result["reviewed_by"],
        "reviewed_at": result["reviewed_at"],
        "decision_note": result["decision_note"],
        "resulting_reservation_id": result["resulting_reservation_id"],
        "resulting_target_reservation_id": result["resulting_target_reservation_id"],
        "created_at": result["created_at"],
        "updated_at": result["updated_at"],
        "requester": {
            "user_id": result["requester_user_id"],
            "first_name": result["requester_first_name"],
            "last_name": result["requester_last_name"],
            "student_number": result["requester_student_number"],
        },
        "target_student": target_student,
        "current_location": {
            "bed_id": result["current_bed_id"],
            "bed_number": result["current_bed_number"],
            "room_id": result["current_room_id"],
            "room_number": result["current_room_number"],
            "floor_number": result["current_floor_number"],
            "block_id": result["current_block_id"],
            "building": result["current_building"],
        },
        "target_location": {
            "bed_id": result["target_bed_id"],
            "bed_number": result["target_bed_number"],
            "room_id": result["target_room_id"],
            "room_number": result["target_room_number"],
            "floor_number": result["target_floor_number"],
            "block_id": result["target_block_id"],
            "building": result["target_building"],
        },
    }


def create_relocation_request(*, user_id, data):
    """Create a student's bed-relocation request using raw SQL.

    Empty destination bed:
        status=PENDING, target_student_response=NOT_REQUIRED.
    Occupied destination bed:
        status=WAITING_STUDENT, target_student_response=PENDING.

    The authenticated student's currently approved reservation is resolved
    server-side; the client cannot choose another student's current reservation.
    """
    requested_bed_id = data["requested_bed_id"]
    reason = (data.get("reason") or "").strip()
    requested_move_date = data.get("requested_move_date")

    if not reason:
        raise ValidationError({"reason": "دلیل درخواست الزامی است."})

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                # 1. Resolve the authenticated student's verified organization.
                cursor.execute(
                    """
                    SELECT
                        sp.id AS student_profile_id,
                        sr.organization_id
                    FROM public.student_profiles sp
                    JOIN public.users u ON u.id = sp.user_id
                    JOIN LATERAL (
                        SELECT
                            registry.organization_id,
                            registry.claimed_at,
                            registry.id
                        FROM public.student_registry registry
                        WHERE registry.user_id = u.id
                          AND registry.verification_status = 'VERIFIED'
                          AND registry.claimed_at IS NOT NULL
                        ORDER BY registry.claimed_at DESC, registry.id DESC
                        LIMIT 1
                    ) sr ON TRUE
                    JOIN public.organizations o
                        ON o.id = sr.organization_id
                       AND o.is_active = TRUE
                    WHERE sp.user_id = %s
                      AND u.role = 'STUDENT'
                      AND u.is_active = TRUE
                    LIMIT 1
                    """,
                    [user_id],
                )
                student_row = cursor.fetchone()
                if student_row is None:
                    raise PermissionDenied(
                        "حساب دانشجویی فعال و تأییدشده‌ای برای شما پیدا نشد."
                    )
                student_profile_id, organization_id = student_row

                # 2. Find the student's current approved stay.
                cursor.execute(
                    """
                    SELECT
                        br.id,
                        br.bed_id,
                        br.start_date,
                        br.end_date,
                        b.organization_id
                    FROM public.bed_reservations br
                    JOIN public.beds bd ON bd.id = br.bed_id
                    JOIN public.rooms r ON r.id = bd.room_id
                    JOIN public.blocks b ON b.id = r.block_id
                    WHERE br.student_profile_id = %s
                      AND br.status = 'APPROVED'
                      AND br.start_date <= CURRENT_DATE
                      AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                      AND b.organization_id = %s
                    ORDER BY br.start_date DESC, br.id DESC
                    LIMIT 1
                    """,
                    [student_profile_id, organization_id],
                )
                source_row = cursor.fetchone()
                if source_row is None:
                    raise ValidationError(
                        "برای ثبت جابه‌جایی باید در حال حاضر تخت تأییدشده داشته باشید."
                    )
                source_reservation_id, source_bed_id, _, _, _ = source_row

                if source_bed_id == requested_bed_id:
                    raise ValidationError({
                        "requested_bed_id": "تخت مقصد نمی‌تواند تخت فعلی شما باشد."
                    })

                # 3. Read the destination and its current occupant before locking.
                cursor.execute(
                    """
                    SELECT
                        bd.id,
                        bd.is_active AS bed_is_active,
                        r.is_active AS room_is_active,
                        b.is_active AS block_is_active,
                        b.organization_id
                    FROM public.beds bd
                    JOIN public.rooms r ON r.id = bd.room_id
                    JOIN public.blocks b ON b.id = r.block_id
                    WHERE bd.id = %s
                    """,
                    [requested_bed_id],
                )
                destination_row = cursor.fetchone()
                if destination_row is None:
                    raise NotFound("تخت مقصد پیدا نشد.")
                if destination_row[4] != organization_id:
                    raise NotFound("تخت مقصد در مجموعه شما پیدا نشد.")
                if not all(destination_row[1:4]):
                    raise ValidationError({
                        "requested_bed_id": "تخت، اتاق یا بلوک مقصد غیرفعال است."
                    })

                # Resolve the current occupant on the requested move date.
                move_date = requested_move_date
                cursor.execute(
                    """
                    SELECT CURRENT_DATE
                    """
                )
                today = cursor.fetchone()[0]
                if move_date is None:
                    move_date = today
                if move_date < today:
                    raise ValidationError({
                        "requested_move_date": "تاریخ جابه‌جایی نمی‌تواند در گذشته باشد."
                    })

                cursor.execute(
                    """
                    SELECT
                        br.id,
                        br.student_profile_id,
                        br.start_date,
                        br.end_date
                    FROM public.bed_reservations br
                    WHERE br.bed_id = %s
                      AND br.status = 'APPROVED'
                      AND br.start_date <= %s
                      AND (br.end_date IS NULL OR br.end_date > %s)
                    ORDER BY br.start_date DESC, br.id DESC
                    LIMIT 1
                    """,
                    [requested_bed_id, move_date, move_date],
                )
                initial_target_reservation = cursor.fetchone()
                target_profile_id = (
                    initial_target_reservation[1]
                    if initial_target_reservation
                    else None
                )

                # 4. Acquire row locks in a stable order: student profiles,
                #    beds, then reservations. Re-read all records after locking.
                profile_ids = sorted({
                    profile_id
                    for profile_id in (student_profile_id, target_profile_id)
                    if profile_id is not None
                })
                cursor.execute(
                    """
                    SELECT id
                    FROM public.student_profiles
                    WHERE id = ANY(%s)
                    ORDER BY id
                    FOR UPDATE
                    """,
                    [profile_ids],
                )
                locked_profiles = {row[0] for row in cursor.fetchall()}
                if locked_profiles != set(profile_ids):
                    raise ValidationError("اطلاعات اقامت دانشجوی مقصد تغییر کرده است؛ دوباره تلاش کنید.")

                bed_ids = sorted({source_bed_id, requested_bed_id})
                cursor.execute(
                    """
                    SELECT id
                    FROM public.beds
                    WHERE id = ANY(%s)
                    ORDER BY id
                    FOR UPDATE
                    """,
                    [bed_ids],
                )
                locked_beds = {row[0] for row in cursor.fetchall()}
                if locked_beds != set(bed_ids):
                    raise ValidationError("اطلاعات تخت‌ها تغییر کرده است؛ دوباره تلاش کنید.")

                reservation_ids = [source_reservation_id]
                if initial_target_reservation:
                    reservation_ids.append(initial_target_reservation[0])
                reservation_ids = sorted(set(reservation_ids))
                cursor.execute(
                    """
                    SELECT id
                    FROM public.bed_reservations
                    WHERE id = ANY(%s)
                    ORDER BY id
                    FOR UPDATE
                    """,
                    [reservation_ids],
                )
                locked_reservations = {row[0] for row in cursor.fetchall()}
                if locked_reservations != set(reservation_ids):
                    raise ValidationError("رزرو فعلی تغییر کرده است؛ صفحه را تازه‌سازی و دوباره تلاش کنید.")

                # Re-read the current reservation and make sure it still
                # belongs to the authenticated student and is valid on move_date.
                cursor.execute(
                    """
                    SELECT br.id, br.bed_id, br.start_date, br.end_date
                    FROM public.bed_reservations br
                    WHERE br.id = %s
                      AND br.student_profile_id = %s
                      AND br.status = 'APPROVED'
                      AND br.start_date <= %s
                      AND (br.end_date IS NULL OR br.end_date > %s)
                    FOR UPDATE
                    """,
                    [source_reservation_id, student_profile_id, move_date, move_date],
                )
                source_reservation = cursor.fetchone()
                if source_reservation is None or source_reservation[1] != source_bed_id:
                    raise ValidationError("رزرو فعلی شما تا تاریخ انتخاب‌شده معتبر نیست.")
                source_end_date = source_reservation[3]

                # Re-read the destination bed and its occupant after acquiring
                # the bed lock; a concurrent allocation cannot change it now.
                cursor.execute(
                    """
                    SELECT
                        bd.is_active,
                        r.is_active,
                        b.is_active,
                        b.organization_id
                    FROM public.beds bd
                    JOIN public.rooms r ON r.id = bd.room_id
                    JOIN public.blocks b ON b.id = r.block_id
                    WHERE bd.id = %s
                    """,
                    [requested_bed_id],
                )
                current_bed = cursor.fetchone()
                if (
                    current_bed is None
                    or current_bed[3] != organization_id
                    or not all(current_bed[:3])
                ):
                    raise ValidationError("تخت مقصد دیگر در دسترس نیست یا غیرفعال شده است.")

                cursor.execute(
                    """
                    SELECT br.id, br.student_profile_id, br.start_date, br.end_date
                    FROM public.bed_reservations br
                    WHERE br.bed_id = %s
                      AND br.status = 'APPROVED'
                      AND br.start_date <= %s
                      AND (br.end_date IS NULL OR br.end_date > %s)
                    ORDER BY br.start_date DESC, br.id DESC
                    LIMIT 1
                    """,
                    [requested_bed_id, move_date, move_date],
                )
                target_reservation = cursor.fetchone()
                current_target_id = target_reservation[0] if target_reservation else None
                initial_target_id = (
                    initial_target_reservation[0]
                    if initial_target_reservation
                    else None
                )
                if current_target_id != initial_target_id:
                    raise ValidationError("وضعیت تخت مقصد هم‌زمان تغییر کرده است؛ صفحه را تازه‌سازی کنید.")

                if target_reservation and target_reservation[1] == student_profile_id:
                    raise ValidationError({
                        "requested_bed_id": "این تخت هم‌اکنون به حساب شما تعلق دارد."
                    })

                if target_reservation is not None:
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1
                            FROM public.student_profiles sp
                            JOIN public.users u ON u.id = sp.user_id
                            JOIN public.student_registry sr
                                ON sr.user_id = u.id
                               AND sr.organization_id = %s
                               AND sr.verification_status = 'VERIFIED'
                               AND sr.claimed_at IS NOT NULL
                            WHERE sp.id = %s
                              AND u.role = 'STUDENT'
                              AND u.is_active = TRUE
                        )
                        """,
                        [organization_id, target_profile_id],
                    )
                    if not cursor.fetchone()[0]:
                        raise ValidationError(
                            "وضعیت حساب دانشجوی ساکن تخت مقصد معتبر نیست."
                        )

                # A pending reservation must not be mistaken for an empty bed.
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.bed_reservations br
                        WHERE br.bed_id = %s
                          AND br.status = 'PENDING'
                          AND daterange(br.start_date, br.end_date, '[)')
                              && daterange(%s::date, %s::date, '[)')
                    )
                    """,
                    [requested_bed_id, move_date, source_end_date],
                )
                if cursor.fetchone()[0]:
                    raise ValidationError({
                        "requested_bed_id": "برای تخت مقصد یک درخواست رزرو در بازهٔ موردنظر در حال بررسی است."
                    })

                target_reservation_id = (
                    target_reservation[0] if target_reservation else None
                )
                target_end_date = target_reservation[3] if target_reservation else None

                # Prevent a destination bed or either student's future stay
                # from overlapping another pending/approved reservation.
                if _date_range_overlaps(
                    cursor,
                    bed_id=requested_bed_id,
                    start_date=move_date,
                    end_date=source_end_date,
                    exclude_reservation_id=target_reservation_id or 0,
                ):
                    raise ValidationError({
                        "requested_bed_id": "تخت مقصد در ادامهٔ بازهٔ اقامت شما رزرو یا درخواست متعارض دارد."
                    })

                if _student_has_overlapping_reservation(
                    cursor,
                    student_profile_id=student_profile_id,
                    start_date=move_date,
                    end_date=source_end_date,
                    exclude_reservation_id=source_reservation_id,
                ):
                    raise ValidationError({
                        "requested_bed_id": "برای شما در بازهٔ انتخاب‌شده رزرو یا درخواست دیگری وجود دارد."
                    })

                if target_reservation_id is not None:
                    if _date_range_overlaps(
                        cursor,
                        bed_id=source_bed_id,
                        start_date=move_date,
                        end_date=target_end_date,
                        exclude_reservation_id=source_reservation_id,
                    ):
                        raise ValidationError({
                            "requested_bed_id": "تخت فعلی شما برای ادامهٔ اقامت دانشجوی مقصد رزرو یا درخواست متعارض دارد."
                        })

                    if _student_has_overlapping_reservation(
                        cursor,
                        student_profile_id=target_profile_id,
                        start_date=move_date,
                        end_date=target_end_date,
                        exclude_reservation_id=target_reservation_id,
                    ):
                        raise ValidationError({
                            "requested_bed_id": "دانشجوی ساکن تخت مقصد برای این بازه درخواست یا رزرو دیگری دارد."
                        })

                # Neither participating reservation may already be involved
                # in another active relocation request.
                related_reservation_ids = [source_reservation_id]
                if target_reservation_id is not None:
                    related_reservation_ids.append(target_reservation_id)
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.relocation_requests rr
                        WHERE rr.status IN ('WAITING_STUDENT', 'PENDING')
                          AND (
                              rr.current_reservation_id = ANY(%s)
                              OR rr.target_reservation_id = ANY(%s)
                          )
                    )
                    """,
                    [related_reservation_ids, related_reservation_ids],
                )
                if cursor.fetchone()[0]:
                    raise ValidationError(
                        "یکی از تخت‌های درگیر، درخواست جابه‌جایی فعال دیگری دارد."
                    )

                if target_reservation_id is None:
                    request_status = "PENDING"
                    target_response = "NOT_REQUIRED"
                else:
                    request_status = "WAITING_STUDENT"
                    target_response = "PENDING"

                cursor.execute(
                    """
                    INSERT INTO public.relocation_requests (
                        current_reservation_id,
                        requested_bed_id,
                        target_reservation_id,
                        requested_move_date,
                        reason,
                        status,
                        target_student_response
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    [
                        source_reservation_id,
                        requested_bed_id,
                        target_reservation_id,
                        move_date,
                        reason,
                        request_status,
                        target_response,
                    ],
                )
                relocation_request_id = cursor.fetchone()[0]

                return _get_relocation_request_summary(
                    cursor,
                    relocation_request_id,
                )

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        constraint_name = getattr(
            getattr(cause, "diag", None),
            "constraint_name",
            None,
        )
        if constraint_name == "uq_relocation_pending_reservation":
            raise ValidationError(
                "برای رزرو فعلی شما یک درخواست جابه‌جایی فعال وجود دارد."
            ) from exc
        raise


def get_student_relocation_requests(
    *,
    user_id,
    direction_filter="ALL",
    status_filter="ALL",
    page=1,
    page_size=20,
):
    """List relocation requests sent or received by the authenticated student."""
    direction_filter = (direction_filter or "ALL").upper()
    status_filter = (status_filter or "ALL").upper()
    allowed_directions = {"ALL", "SENT", "RECEIVED"}
    allowed_statuses = {
        "ALL", "WAITING_STUDENT", "PENDING", "APPROVED", "REJECTED", "CANCELLED"
    }

    if direction_filter not in allowed_directions:
        raise ValidationError({"direction": "فیلتر جهت درخواست معتبر نیست."})
    if status_filter not in allowed_statuses:
        raise ValidationError({"status": "فیلتر وضعیت درخواست معتبر نیست."})
    if page < 1:
        raise ValidationError({"page": "شماره صفحه باید حداقل ۱ باشد."})
    if not 1 <= page_size <= 100:
        raise ValidationError({"page_size": "تعداد در هر صفحه باید بین ۱ تا ۱۰۰ باشد."})

    conditions = []
    params = []
    if direction_filter == "SENT":
        conditions.append("requester.id = %s")
        params.append(user_id)
    elif direction_filter == "RECEIVED":
        conditions.append("target_user.id = %s")
        params.append(user_id)
    else:
        conditions.append("(requester.id = %s OR target_user.id = %s)")
        params.extend([user_id, user_id])

    if status_filter != "ALL":
        conditions.append("rr.status = %s")
        params.append(status_filter)

    where_sql = " AND ".join(conditions)
    joins_sql = """
        FROM public.relocation_requests rr
        JOIN public.bed_reservations source_reservation
            ON source_reservation.id = rr.current_reservation_id
        JOIN public.student_profiles source_profile
            ON source_profile.id = source_reservation.student_profile_id
        JOIN public.users requester
            ON requester.id = source_profile.user_id
        LEFT JOIN public.bed_reservations target_reservation
            ON target_reservation.id = rr.target_reservation_id
        LEFT JOIN public.student_profiles target_profile
            ON target_profile.id = target_reservation.student_profile_id
        LEFT JOIN public.users target_user
            ON target_user.id = target_profile.user_id
    """

    offset = (page - 1) * page_size
    with connection.cursor() as cursor:
        cursor.execute(
            f"SELECT COUNT(DISTINCT rr.id) {joins_sql} WHERE {where_sql}",
            params,
        )
        total_count = cursor.fetchone()[0]

        cursor.execute(
            f"""
            SELECT DISTINCT rr.id, rr.created_at
            {joins_sql}
            WHERE {where_sql}
            ORDER BY rr.created_at DESC, rr.id DESC
            LIMIT %s OFFSET %s
            """,
            [*params, page_size, offset],
        )
        request_ids = [row[0] for row in cursor.fetchall()]

        requests = []
        for request_id in request_ids:
            item = _get_relocation_request_summary(cursor, request_id)
            if item["requester"]["user_id"] == user_id:
                item["direction"] = "SENT"
            elif item["target_student"] and item["target_student"]["user_id"] == user_id:
                item["direction"] = "RECEIVED"
            else:
                # Protect against an account/relationship change between the
                # page query and the detail query.
                continue
            requests.append(item)

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": page + 1 if page < total_pages else None,
        "previous_page": page - 1 if page > 1 else None,
        "relocation_requests": requests,
    }


def respond_to_relocation_request(*, user_id, relocation_request_id, response, note=None):
    """Allow only the current resident of the target bed to accept/reject a swap."""
    response = (response or "").upper()
    if response not in {"ACCEPT", "REJECT"}:
        raise ValidationError({"response": "پاسخ باید ACCEPT یا REJECT باشد."})
    normalized_note = (note or "").strip() or None

    with transaction.atomic():
        with connection.cursor() as cursor:
            # Resolve all rows needed for locks without exposing request data.
            cursor.execute(
                """
                SELECT
                    rr.current_reservation_id,
                    rr.target_reservation_id,
                    source_reservation.student_profile_id AS source_profile_id,
                    source_reservation.bed_id AS source_bed_id,
                    target_reservation.student_profile_id AS target_profile_id,
                    target_reservation.bed_id AS target_bed_id
                FROM public.relocation_requests rr
                JOIN public.bed_reservations source_reservation
                    ON source_reservation.id = rr.current_reservation_id
                LEFT JOIN public.bed_reservations target_reservation
                    ON target_reservation.id = rr.target_reservation_id
                WHERE rr.id = %s
                """,
                [relocation_request_id],
            )
            lock_info = cursor.fetchone()
            if lock_info is None:
                raise NotFound("درخواست جابه‌جایی پیدا نشد.")

            source_reservation_id, target_reservation_id, source_profile_id, source_bed_id, target_profile_id, target_bed_id = lock_info
            if target_reservation_id is None or target_profile_id is None or target_bed_id is None:
                raise ValidationError("این درخواست برای تخت خالی ثبت شده و به پاسخ دانشجوی دیگری نیاز ندارد.")

            profile_ids = sorted({source_profile_id, target_profile_id})
            cursor.execute(
                """
                SELECT id
                FROM public.student_profiles
                WHERE id = ANY(%s)
                ORDER BY id
                FOR UPDATE
                """,
                [profile_ids],
            )
            if {row[0] for row in cursor.fetchall()} != set(profile_ids):
                raise ValidationError("اطلاعات پروفایل دانشجویان تغییر کرده است؛ دوباره تلاش کنید.")

            bed_ids = sorted({source_bed_id, target_bed_id})
            cursor.execute(
                """
                SELECT id
                FROM public.beds
                WHERE id = ANY(%s)
                ORDER BY id
                FOR UPDATE
                """,
                [bed_ids],
            )
            if {row[0] for row in cursor.fetchall()} != set(bed_ids):
                raise ValidationError("اطلاعات تخت‌ها تغییر کرده است؛ دوباره تلاش کنید.")

            reservation_ids = sorted({source_reservation_id, target_reservation_id})
            cursor.execute(
                """
                SELECT id
                FROM public.bed_reservations
                WHERE id = ANY(%s)
                ORDER BY id
                FOR UPDATE
                """,
                [reservation_ids],
            )
            if {row[0] for row in cursor.fetchall()} != set(reservation_ids):
                raise ValidationError("رزرو یکی از دانشجویان تغییر کرده است؛ دوباره تلاش کنید.")

            # Lock the request after acquiring related rows in the same order
            # used by the creation service.
            cursor.execute(
                """
                SELECT
                    rr.status,
                    rr.target_student_response,
                    rr.current_reservation_id,
                    rr.target_reservation_id,
                    rr.requested_move_date,
                    source_reservation.status AS source_status,
                    source_reservation.student_profile_id AS source_profile_id,
                    target_reservation.status AS target_status,
                    target_reservation.student_profile_id AS target_profile_id,
                    target_profile.user_id AS target_user_id
                FROM public.relocation_requests rr
                JOIN public.bed_reservations source_reservation
                    ON source_reservation.id = rr.current_reservation_id
                JOIN public.bed_reservations target_reservation
                    ON target_reservation.id = rr.target_reservation_id
                JOIN public.student_profiles target_profile
                    ON target_profile.id = target_reservation.student_profile_id
                WHERE rr.id = %s
                FOR UPDATE OF rr
                """,
                [relocation_request_id],
            )
            row = cursor.fetchone()
            if row is None:
                raise NotFound("درخواست جابه‌جایی پیدا نشد.")

            (
                request_status,
                target_student_response,
                current_reservation_id,
                current_target_reservation_id,
                requested_move_date,
                source_status,
                current_source_profile_id,
                target_status,
                current_target_profile_id,
                target_user_id,
            ) = row

            if target_user_id != user_id:
                raise PermissionDenied("شما اجازه پاسخ به این درخواست را ندارید.")
            if request_status != "WAITING_STUDENT" or target_student_response != "PENDING":
                raise ValidationError("این درخواست دیگر منتظر پاسخ شما نیست.")
            if current_source_profile_id != source_profile_id or current_target_profile_id != target_profile_id:
                raise ValidationError("اطلاعات دانشجویان درخواست تغییر کرده است؛ دوباره تلاش کنید.")
            if source_status != "APPROVED" or target_status != "APPROVED":
                raise ValidationError("یکی از رزروهای مرتبط دیگر فعال و تأییدشده نیست.")

            # Both stays must still cover the requested move date.
            cursor.execute(
                """
                SELECT
                    EXISTS (
                        SELECT 1 FROM public.bed_reservations
                        WHERE id = %s
                          AND start_date <= %s
                          AND (end_date IS NULL OR end_date > %s)
                    ),
                    EXISTS (
                        SELECT 1 FROM public.bed_reservations
                        WHERE id = %s
                          AND start_date <= %s
                          AND (end_date IS NULL OR end_date > %s)
                    )
                """,
                [
                    current_reservation_id,
                    requested_move_date,
                    requested_move_date,
                    current_target_reservation_id,
                    requested_move_date,
                    requested_move_date,
                ],
            )
            source_covers_date, target_covers_date = cursor.fetchone()
            if not source_covers_date or not target_covers_date:
                raise ValidationError("بازه رزرو یکی از دانشجویان دیگر تاریخ جابه‌جایی را پوشش نمی‌دهد.")

            new_status = "PENDING" if response == "ACCEPT" else "REJECTED"
            new_response = "ACCEPTED" if response == "ACCEPT" else "REJECTED"
            cursor.execute(
                """
                UPDATE public.relocation_requests
                SET
                    status = %s,
                    target_student_response = %s,
                    target_student_responded_at = CURRENT_TIMESTAMP,
                    target_student_note = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                [new_status, new_response, normalized_note, relocation_request_id],
            )

            return _get_relocation_request_summary(cursor, relocation_request_id)


def get_organization_relocation_requests(
    *,
    organization_id,
    status_filter="ALL",
    page=1,
    page_size=20,
):
    """List relocation requests whose current and target beds belong to an organization."""
    status_filter = (status_filter or "ALL").upper()
    allowed_statuses = {
        "ALL", "WAITING_STUDENT", "PENDING", "APPROVED", "REJECTED", "CANCELLED"
    }
    if status_filter not in allowed_statuses:
        raise ValidationError({"status": "فیلتر وضعیت درخواست معتبر نیست."})
    if page < 1:
        raise ValidationError({"page": "شماره صفحه باید حداقل ۱ باشد."})
    if not 1 <= page_size <= 100:
        raise ValidationError({"page_size": "تعداد در هر صفحه باید بین ۱ تا ۱۰۰ باشد."})

    where = [
        "current_block.organization_id = %s",
        "target_block.organization_id = %s",
    ]
    params = [organization_id, organization_id]
    if status_filter != "ALL":
        where.append("rr.status = %s")
        params.append(status_filter)
    where_sql = " AND ".join(where)
    joins = """
        FROM public.relocation_requests rr
        JOIN public.bed_reservations current_reservation
            ON current_reservation.id = rr.current_reservation_id
        JOIN public.beds current_bed
            ON current_bed.id = current_reservation.bed_id
        JOIN public.rooms current_room
            ON current_room.id = current_bed.room_id
        JOIN public.blocks current_block
            ON current_block.id = current_room.block_id
        JOIN public.beds target_bed
            ON target_bed.id = rr.requested_bed_id
        JOIN public.rooms target_room
            ON target_room.id = target_bed.room_id
        JOIN public.blocks target_block
            ON target_block.id = target_room.block_id
    """
    offset = (page - 1) * page_size

    with connection.cursor() as cursor:
        cursor.execute(
            f"SELECT COUNT(*) {joins} WHERE {where_sql}",
            params,
        )
        total_count = cursor.fetchone()[0]

        cursor.execute(
            f"""
            SELECT rr.id, rr.created_at, rr.status
            {joins}
            WHERE {where_sql}
            ORDER BY
                CASE rr.status
                    WHEN 'PENDING' THEN 0
                    WHEN 'WAITING_STUDENT' THEN 1
                    ELSE 2
                END,
                rr.created_at DESC,
                rr.id DESC
            LIMIT %s OFFSET %s
            """,
            [*params, page_size, offset],
        )
        request_ids = [row[0] for row in cursor.fetchall()]

        requests = [
            _get_relocation_request_summary(cursor, request_id)
            for request_id in request_ids
        ]

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": page + 1 if page < total_pages else None,
        "previous_page": page - 1 if page > 1 else None,
        "relocation_requests": requests,
    }


def review_relocation_request(
    *,
    organization_id,
    relocation_request_id,
    actor_user_id,
    action,
    decision_note=None,
):
    """Approve or reject a pending relocation; an approval atomically moves the involved residents."""
    action = (action or "").upper()
    if action not in {"APPROVE", "REJECT"}:
        raise ValidationError({"action": "عملیات باید APPROVE یا REJECT باشد."})

    note = (decision_note or "").strip() or None
    if action == "REJECT" and not note:
        raise ValidationError({"decision_note": "برای رد درخواست، ثبت دلیل تصمیم الزامی است."})

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                # Resolve involved rows and tenant scope before taking locks.
                cursor.execute(
                    """
                    SELECT
                        rr.current_reservation_id,
                        rr.target_reservation_id,
                        rr.requested_bed_id,
                        rr.requested_move_date,
                        source.student_profile_id AS source_profile_id,
                        source.bed_id AS source_bed_id,
                        source.start_date AS source_start_date,
                        source.end_date AS source_end_date,
                        target.student_profile_id AS target_profile_id,
                        target.bed_id AS target_bed_id,
                        target.start_date AS target_start_date,
                        target.end_date AS target_end_date,
                        current_block.organization_id AS current_organization_id,
                        destination_block.organization_id AS destination_organization_id
                    FROM public.relocation_requests rr
                    JOIN public.bed_reservations source
                        ON source.id = rr.current_reservation_id
                    JOIN public.beds current_bed
                        ON current_bed.id = source.bed_id
                    JOIN public.rooms current_room
                        ON current_room.id = current_bed.room_id
                    JOIN public.blocks current_block
                        ON current_block.id = current_room.block_id
                    JOIN public.beds destination_bed
                        ON destination_bed.id = rr.requested_bed_id
                    JOIN public.rooms destination_room
                        ON destination_room.id = destination_bed.room_id
                    JOIN public.blocks destination_block
                        ON destination_block.id = destination_room.block_id
                    LEFT JOIN public.bed_reservations target
                        ON target.id = rr.target_reservation_id
                    WHERE rr.id = %s
                    """,
                    [relocation_request_id],
                )
                lock_row = cursor.fetchone()
                if lock_row is None:
                    raise NotFound("درخواست جابه‌جایی پیدا نشد.")

                (
                    source_reservation_id,
                    target_reservation_id,
                    destination_bed_id,
                    move_date,
                    source_profile_id,
                    source_bed_id,
                    source_start_date,
                    source_end_date,
                    target_profile_id,
                    target_bed_id,
                    target_start_date,
                    target_end_date,
                    current_organization_id,
                    destination_organization_id,
                ) = lock_row

                if (
                    current_organization_id != organization_id
                    or destination_organization_id != organization_id
                ):
                    raise NotFound("درخواست جابه‌جایی در این مجموعه پیدا نشد.")

                is_swap = target_reservation_id is not None
                if is_swap and (target_profile_id is None or target_bed_id is None):
                    raise ValidationError("اطلاعات رزرو دانشجوی مقصد معتبر نیست.")

                # Stable global lock order: profiles, beds, reservations, request.
                profile_ids = sorted({
                    value for value in (source_profile_id, target_profile_id)
                    if value is not None
                })
                cursor.execute(
                    """
                    SELECT id FROM public.student_profiles
                    WHERE id = ANY(%s)
                    ORDER BY id
                    FOR UPDATE
                    """,
                    [profile_ids],
                )
                if {row[0] for row in cursor.fetchall()} != set(profile_ids):
                    raise ValidationError("پروفایل یکی از دانشجویان تغییر کرده است؛ دوباره تلاش کنید.")

                bed_ids = sorted({source_bed_id, destination_bed_id})
                cursor.execute(
                    """
                    SELECT id FROM public.beds
                    WHERE id = ANY(%s)
                    ORDER BY id
                    FOR UPDATE
                    """,
                    [bed_ids],
                )
                if {row[0] for row in cursor.fetchall()} != set(bed_ids):
                    raise ValidationError("یکی از تخت‌های درخواست دیگر موجود نیست.")

                reservation_ids = [source_reservation_id]
                if is_swap:
                    reservation_ids.append(target_reservation_id)
                reservation_ids = sorted(set(reservation_ids))
                cursor.execute(
                    """
                    SELECT id FROM public.bed_reservations
                    WHERE id = ANY(%s)
                    ORDER BY id
                    FOR UPDATE
                    """,
                    [reservation_ids],
                )
                if {row[0] for row in cursor.fetchall()} != set(reservation_ids):
                    raise ValidationError("یکی از رزروهای مرتبط تغییر کرده است؛ دوباره تلاش کنید.")

                cursor.execute(
                    """
                    SELECT
                        rr.status,
                        rr.target_student_response,
                        rr.current_reservation_id,
                        rr.target_reservation_id,
                        rr.requested_bed_id,
                        rr.requested_move_date,
                        source.status AS source_status,
                        source.student_profile_id AS source_profile_id,
                        source.bed_id AS source_bed_id,
                        source.start_date AS source_start_date,
                        source.end_date AS source_end_date,
                        target.status AS target_status,
                        target.student_profile_id AS target_profile_id,
                        target.bed_id AS target_bed_id,
                        target.start_date AS target_start_date,
                        target.end_date AS target_end_date,
                        destination_bed.is_active AS destination_bed_active,
                        destination_room.is_active AS destination_room_active,
                        destination_block.is_active AS destination_block_active
                    FROM public.relocation_requests rr
                    JOIN public.bed_reservations source
                        ON source.id = rr.current_reservation_id
                    JOIN public.beds destination_bed
                        ON destination_bed.id = rr.requested_bed_id
                    JOIN public.rooms destination_room
                        ON destination_room.id = destination_bed.room_id
                    JOIN public.blocks destination_block
                        ON destination_block.id = destination_room.block_id
                    LEFT JOIN public.bed_reservations target
                        ON target.id = rr.target_reservation_id
                    WHERE rr.id = %s
                    FOR UPDATE OF rr
                    """,
                    [relocation_request_id],
                )
                row = cursor.fetchone()
                if row is None:
                    raise NotFound("درخواست جابه‌جایی پیدا نشد.")

                (
                    request_status,
                    target_response,
                    current_source_id,
                    current_target_id,
                    current_destination_bed_id,
                    current_move_date,
                    source_status,
                    current_source_profile_id,
                    current_source_bed_id,
                    current_source_start,
                    current_source_end,
                    target_status,
                    current_target_profile_id,
                    current_target_bed_id,
                    current_target_start,
                    current_target_end,
                    destination_bed_active,
                    destination_room_active,
                    destination_block_active,
                ) = row

                if request_status != "PENDING":
                    raise ValidationError({"status": "فقط درخواست‌های در انتظار بررسی مدیر قابل تصمیم‌گیری هستند."})
                if target_response not in {"NOT_REQUIRED", "ACCEPTED"}:
                    raise ValidationError("دانشجوی ساکن تخت مقصد هنوز موافقت نکرده است.")
                if action == "REJECT":
                    cursor.execute(
                        """
                        UPDATE public.relocation_requests
                        SET
                            status = 'REJECTED',
                            reviewed_by = %s,
                            reviewed_at = CURRENT_TIMESTAMP,
                            decision_note = %s,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                        """,
                        [actor_user_id, note, relocation_request_id],
                    )
                    return _get_relocation_request_summary(cursor, relocation_request_id)
                if current_source_id != source_reservation_id or current_target_id != target_reservation_id:
                    raise ValidationError("رزروهای درخواست تغییر کرده‌اند؛ دوباره تلاش کنید.")
                if current_destination_bed_id != destination_bed_id or current_move_date != move_date:
                    raise ValidationError("اطلاعات تخت مقصد یا تاریخ جابه‌جایی تغییر کرده است.")
                if source_status != "APPROVED" or current_source_profile_id != source_profile_id:
                    raise ValidationError("رزرو فعلی درخواست‌دهنده دیگر فعال و تأییدشده نیست.")
                if is_swap and (target_status != "APPROVED" or current_target_profile_id != target_profile_id):
                    raise ValidationError("رزرو دانشجوی مقصد دیگر فعال و تأییدشده نیست.")
                if not all((destination_bed_active, destination_room_active, destination_block_active)):
                    raise ValidationError("تخت، اتاق یا بلوک مقصد غیرفعال است.")
                if move_date is None or move_date < localdate():
                    raise ValidationError({"requested_move_date": "تاریخ جابه‌جایی گذشته یا نامعتبر است."})

                # A completed reservation must have end_date > start_date.
                if move_date <= current_source_start or (is_swap and move_date <= current_target_start):
                    raise ValidationError({
                        "requested_move_date": "تاریخ جابه‌جایی باید بعد از تاریخ شروع رزرو فعلی هر دو دانشجو باشد."
                    })

                # Both current stays must cover the selected move date.
                if current_source_end is not None and current_source_end <= move_date:
                    raise ValidationError("رزرو فعلی درخواست‌دهنده در تاریخ جابه‌جایی معتبر نیست.")
                if is_swap and current_target_end is not None and current_target_end <= move_date:
                    raise ValidationError("رزرو دانشجوی مقصد در تاریخ جابه‌جایی معتبر نیست.")

                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1 FROM public.bed_reservations
                        WHERE id = %s
                          AND start_date <= %s
                          AND (end_date IS NULL OR end_date > %s)
                    )
                    """,
                    [source_reservation_id, move_date, move_date],
                )
                if not cursor.fetchone()[0]:
                    raise ValidationError("رزرو فعلی درخواست‌دهنده تاریخ جابه‌جایی را پوشش نمی‌دهد.")
                if is_swap:
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1 FROM public.bed_reservations
                            WHERE id = %s
                              AND start_date <= %s
                              AND (end_date IS NULL OR end_date > %s)
                        )
                        """,
                        [target_reservation_id, move_date, move_date],
                    )
                    if not cursor.fetchone()[0]:
                        raise ValidationError("رزرو دانشجوی مقصد تاریخ جابه‌جایی را پوشش نمی‌دهد.")

                # Revalidate conflicts after locks; the old stays are excluded.
                if _date_range_overlaps(
                    cursor,
                    bed_id=destination_bed_id,
                    start_date=move_date,
                    end_date=current_source_end,
                    exclude_reservation_id=target_reservation_id or 0,
                ):
                    raise ValidationError("تخت مقصد برای ادامهٔ بازهٔ اقامت رزرو یا درخواست متعارض دارد.")
                if _student_has_overlapping_reservation(
                    cursor,
                    student_profile_id=source_profile_id,
                    start_date=move_date,
                    end_date=current_source_end,
                    exclude_reservation_id=source_reservation_id,
                ):
                    raise ValidationError("درخواست‌دهنده در بازهٔ انتقال رزرو یا درخواست متعارض دیگری دارد.")

                if is_swap:
                    if _date_range_overlaps(
                        cursor,
                        bed_id=current_source_bed_id,
                        start_date=move_date,
                        end_date=current_target_end,
                        exclude_reservation_id=source_reservation_id,
                    ):
                        raise ValidationError("تخت فعلی درخواست‌دهنده برای مدت ادامهٔ اقامت دانشجوی مقصد در دسترس نیست.")
                    if _student_has_overlapping_reservation(
                        cursor,
                        student_profile_id=target_profile_id,
                        start_date=move_date,
                        end_date=current_target_end,
                        exclude_reservation_id=target_reservation_id,
                    ):
                        raise ValidationError("دانشجوی مقصد در بازهٔ انتقال رزرو یا درخواست متعارض دیگری دارد.")

                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.relocation_requests other
                        WHERE other.id <> %s
                          AND other.status IN ('WAITING_STUDENT', 'PENDING')
                          AND (
                              other.current_reservation_id = ANY(%s)
                              OR other.target_reservation_id = ANY(%s)
                          )
                    )
                    """,
                    [relocation_request_id, reservation_ids, reservation_ids],
                )
                if cursor.fetchone()[0]:
                    raise ValidationError("یکی از رزروهای درگیر درخواست جابه‌جایی فعال دیگری دارد.")

                # End the existing approved stays at the move date.
                # For a move effective today, the old stay is completed now.
                # For a future move, keep it APPROVED with a scheduled end_date
                # so the resident continues to occupy the current bed until then.
                cursor.execute(
                    """
                    UPDATE public.bed_reservations
                    SET
                        status = CASE
                            WHEN %s <= CURRENT_DATE THEN 'COMPLETED'
                            ELSE status
                        END,
                        end_date = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    [move_date, move_date, source_reservation_id],
                )
                if is_swap:
                    cursor.execute(
                        """
                        UPDATE public.bed_reservations
                        SET
                            status = CASE
                                WHEN %s <= CURRENT_DATE THEN 'COMPLETED'
                                ELSE status
                            END,
                            end_date = %s,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                        """,
                        [move_date, move_date, target_reservation_id],
                    )

                # Create the requester's new approved stay on the destination bed.
                cursor.execute(
                    """
                    INSERT INTO public.bed_reservations (
                        student_profile_id, bed_id, start_date, end_date,
                        status, reviewed_by, reviewed_at, decision_note
                    )
                    VALUES (%s, %s, %s, %s, 'APPROVED', %s, CURRENT_TIMESTAMP, %s)
                    RETURNING id
                    """,
                    [source_profile_id, destination_bed_id, move_date, current_source_end, actor_user_id, note],
                )
                resulting_reservation_id = cursor.fetchone()[0]

                resulting_target_reservation_id = None
                if is_swap:
                    cursor.execute(
                        """
                        INSERT INTO public.bed_reservations (
                            student_profile_id, bed_id, start_date, end_date,
                            status, reviewed_by, reviewed_at, decision_note
                        )
                        VALUES (%s, %s, %s, %s, 'APPROVED', %s, CURRENT_TIMESTAMP, %s)
                        RETURNING id
                        """,
                        [target_profile_id, current_source_bed_id, move_date, current_target_end, actor_user_id, note],
                    )
                    resulting_target_reservation_id = cursor.fetchone()[0]

                cursor.execute(
                    """
                    UPDATE public.relocation_requests
                    SET
                        status = 'APPROVED',
                        reviewed_by = %s,
                        reviewed_at = CURRENT_TIMESTAMP,
                        decision_note = %s,
                        resulting_reservation_id = %s,
                        resulting_target_reservation_id = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    [actor_user_id, note, resulting_reservation_id, resulting_target_reservation_id, relocation_request_id],
                )

                return _get_relocation_request_summary(cursor, relocation_request_id)

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        constraint_name = getattr(getattr(cause, "diag", None), "constraint_name", None)
        if constraint_name in {
            "ex_bed_reservations_bed_period",
            "ex_bed_reservations_student_period",
        }:
            raise ValidationError("در بازهٔ انتخاب‌شده تداخل در رزرو تخت یا اقامت دانشجو وجود دارد.") from exc
        raise

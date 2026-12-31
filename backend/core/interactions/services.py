from django.db import IntegrityError, connection, transaction
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from django.utils.timezone import localdate
from accounts.events import create_user_event, notify_organization_admins


def _row_to_dict(cursor, row):
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def _emit_relocation_decision_events(
    cursor,
    *,
    relocation_request_id,
    organization_id,
    actor_user_id,
    approved,
    note=None,
):
    """Notify relocation participants and write the manager's activity entry."""
    cursor.execute(
        """
        SELECT
            source_profile.user_id AS requester_user_id,
            target_profile.user_id AS target_user_id,
            destination_room.room_number,
            destination_block.name AS building_name
        FROM public.relocation_requests rr
        JOIN public.bed_reservations source_reservation
          ON source_reservation.id = rr.current_reservation_id
        JOIN public.student_profiles source_profile
          ON source_profile.id = source_reservation.student_profile_id
        JOIN public.beds destination_bed
          ON destination_bed.id = rr.requested_bed_id
        JOIN public.rooms destination_room
          ON destination_room.id = destination_bed.room_id
        JOIN public.blocks destination_block
          ON destination_block.id = destination_room.block_id
        LEFT JOIN public.bed_reservations target_reservation
          ON target_reservation.id = rr.target_reservation_id
        LEFT JOIN public.student_profiles target_profile
          ON target_profile.id = target_reservation.student_profile_id
        WHERE rr.id = %s
          AND destination_block.organization_id = %s
        """,
        [relocation_request_id, organization_id],
    )
    row = cursor.fetchone()
    if row is None:
        return

    requester_user_id, target_user_id, room_number, building_name = row
    event_type = "RELOCATION_APPROVED" if approved else "RELOCATION_REJECTED"
    title = "درخواست جابه‌جایی تأیید شد" if approved else "درخواست جابه‌جایی رد شد"
    body = (
        f"درخواست جابه‌جایی شما به اتاق {room_number} در ساختمان {building_name} تأیید شد."
        if approved
        else f"درخواست جابه‌جایی شما به اتاق {room_number} رد شد."
    )
    payload = {
        "relocationRequestId": int(relocation_request_id),
        "roomNumber": str(room_number),
        "buildingName": building_name,
        "status": "approved" if approved else "rejected",
        "decisionNote": note,
    }

    participant_ids = []
    for participant_id in (requester_user_id, target_user_id):
        if participant_id and participant_id not in participant_ids:
            participant_ids.append(participant_id)

    for participant_id in participant_ids:
        create_user_event(
            cursor=cursor,
            recipient_user_id=participant_id,
            actor_user_id=actor_user_id,
            organization_id=organization_id,
            kind="NOTIFICATION",
            event_type=event_type,
            title=title,
            body=body,
            entity_type="RELOCATION",
            entity_id=relocation_request_id,
            payload=payload,
        )

    create_user_event(
        cursor=cursor,
        recipient_user_id=actor_user_id,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        kind="ACTIVITY",
        event_type="RELOCATION_REVIEWED",
        title=title,
        body=f"درخواست جابه‌جایی اتاق {room_number} بررسی شد.",
        entity_type="RELOCATION",
        entity_id=relocation_request_id,
        payload=payload,
    )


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
            requester_registry.phone_number AS requester_phone_number,
            requester_profile.profile_image AS requester_avatar,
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
            SELECT sr.student_number, sr.phone_number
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
            "phone_number": result["requester_phone_number"],
            "avatar": result["requester_avatar"],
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
    requested_room_id = data["room_id"]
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
                        sr.organization_id,
                        sp.gender AS student_gender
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
                student_profile_id, organization_id, student_gender = student_row
                student_gender = (student_gender or "").upper()
                if student_gender not in {"MALE", "FEMALE"}:
                    raise ValidationError({
                        "gender": "جنسیت حساب شما توسط مدیر مجموعه تعیین نشده است. امکان جابه‌جایی وجود ندارد."
                    })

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
                        b.organization_id,
                        b.gender AS block_gender,
                        r.id AS room_id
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
                if destination_row[6] != requested_room_id:
                    raise ValidationError({
                        "room_id": "اتاق انتخاب‌شده با اتاق تخت مقصد مطابقت ندارد."
                    })
                if destination_row[4] != organization_id:
                    raise NotFound("تخت مقصد در مجموعه شما پیدا نشد.")
                if destination_row[5] != student_gender:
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

                # The initiating student receives an activity item in their history.
                create_user_event(
                    cursor=cursor,
                    recipient_user_id=user_id,
                    actor_user_id=user_id,
                    organization_id=organization_id,
                    kind="ACTIVITY",
                    event_type="RELOCATION_REQUESTED",
                    title="درخواست جابه‌جایی ثبت شد",
                    body="درخواست جابه‌جایی شما با موفقیت ثبت شد.",
                    entity_type="RELOCATION",
                    entity_id=relocation_request_id,
                    payload={
                        "relocationRequestId": int(relocation_request_id),
                        "status": request_status.lower(),
                        "requestedBedId": int(requested_bed_id),
                    },
                )

                if request_status == "WAITING_STUDENT" and target_profile_id is not None:
                    cursor.execute(
                        "SELECT user_id FROM public.student_profiles WHERE id = %s",
                        [target_profile_id],
                    )
                    target_user_row = cursor.fetchone()
                    if target_user_row:
                        create_user_event(
                            cursor=cursor,
                            recipient_user_id=target_user_row[0],
                            actor_user_id=user_id,
                            organization_id=organization_id,
                            kind="NOTIFICATION",
                            event_type="RELOCATION_RESPONSE_REQUIRED",
                            title="درخواست جابه‌جایی برای پاسخ شما",
                            body="یک دانشجو درخواست جابه‌جایی به تخت فعلی شما ثبت کرده است.",
                            entity_type="RELOCATION",
                            entity_id=relocation_request_id,
                            payload={"relocationRequestId": int(relocation_request_id)},
                        )
                else:
                    notify_organization_admins(
                        cursor=cursor,
                        organization_id=organization_id,
                        actor_user_id=user_id,
                        event_type="RELOCATION_REVIEW_REQUIRED",
                        title="درخواست جابه‌جایی جدید",
                        body="یک درخواست جابه‌جایی جدید برای بررسی مدیر ثبت شده است.",
                        entity_type="RELOCATION",
                        entity_id=relocation_request_id,
                        payload={"relocationRequestId": int(relocation_request_id)},
                    )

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
        "ALL", "WAITING_STUDENT", "PENDING", "PENDING_ADMIN", "APPROVED", "REJECTED", "CANCELLED"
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

    if status_filter == "WAITING_STUDENT":
        conditions.append("rr.status = 'WAITING_STUDENT'")
    elif status_filter == "PENDING_ADMIN":
        conditions.append(
            "rr.status = 'PENDING' AND rr.target_student_response = 'ACCEPTED'"
        )
    elif status_filter == "PENDING":
        conditions.append(
            "rr.status = 'PENDING' AND rr.target_student_response = 'NOT_REQUIRED'"
        )
    elif status_filter != "ALL":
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

            cursor.execute(
                """
                SELECT
                    source_profile.user_id,
                    current_block.organization_id,
                    destination_room.room_number,
                    destination_block.name
                FROM public.relocation_requests rr
                JOIN public.bed_reservations source_reservation
                  ON source_reservation.id = rr.current_reservation_id
                JOIN public.student_profiles source_profile
                  ON source_profile.id = source_reservation.student_profile_id
                JOIN public.beds destination_bed
                  ON destination_bed.id = rr.requested_bed_id
                JOIN public.rooms destination_room
                  ON destination_room.id = destination_bed.room_id
                JOIN public.blocks destination_block
                  ON destination_block.id = destination_room.block_id
                JOIN public.beds current_bed
                  ON current_bed.id = source_reservation.bed_id
                JOIN public.rooms current_room
                  ON current_room.id = current_bed.room_id
                JOIN public.blocks current_block
                  ON current_block.id = current_room.block_id
                WHERE rr.id = %s
                """,
                [relocation_request_id],
            )
            event_context = cursor.fetchone()
            if event_context:
                requester_user_id, organization_id, room_number, building_name = event_context
                accepted = response == "ACCEPT"
                create_user_event(
                    cursor=cursor,
                    recipient_user_id=user_id,
                    actor_user_id=user_id,
                    organization_id=organization_id,
                    kind="ACTIVITY",
                    event_type="RELOCATION_RESPONSE_SUBMITTED",
                    title="پاسخ درخواست جابه‌جایی ثبت شد",
                    body="پاسخ شما به درخواست جابه‌جایی ثبت شد.",
                    entity_type="RELOCATION",
                    entity_id=relocation_request_id,
                    payload={"relocationRequestId": int(relocation_request_id), "accepted": accepted},
                )
                create_user_event(
                    cursor=cursor,
                    recipient_user_id=requester_user_id,
                    actor_user_id=user_id,
                    organization_id=organization_id,
                    kind="NOTIFICATION",
                    event_type=("RELOCATION_TARGET_ACCEPTED" if accepted else "RELOCATION_TARGET_REJECTED"),
                    title=("دانشجوی مقصد با جابه‌جایی موافقت کرد" if accepted else "دانشجوی مقصد با جابه‌جایی موافقت نکرد"),
                    body=(
                        f"درخواست جابه‌جایی به اتاق {room_number} پذیرفته شد و برای بررسی مدیر ارسال شد."
                        if accepted else f"درخواست جابه‌جایی به اتاق {room_number} توسط دانشجوی ساکن رد شد."
                    ),
                    entity_type="RELOCATION",
                    entity_id=relocation_request_id,
                    payload={"relocationRequestId": int(relocation_request_id), "status": new_status.lower()},
                )
                if accepted:
                    notify_organization_admins(
                        cursor=cursor,
                        organization_id=organization_id,
                        actor_user_id=user_id,
                        event_type="RELOCATION_REVIEW_REQUIRED",
                        title="درخواست جابه‌جایی آماده بررسی مدیر است",
                        body=f"دانشجوی مقصد با جابه‌جایی به اتاق {room_number} موافقت کرده است.",
                        entity_type="RELOCATION",
                        entity_id=relocation_request_id,
                        payload={"relocationRequestId": int(relocation_request_id)},
                    )

            return _get_relocation_request_summary(cursor, relocation_request_id)


def get_organization_relocation_requests(
    *,
    organization_id,
    status_filter="ALL",
    page=1,
    page_size=20,
    search="",
):
    """List requests that are visible/actionable in the organization admin UI.

    WAITING_STUDENT is deliberately excluded from ALL because the current
    resident must respond before a request reaches the administrator.
    CANCELLED is kept in the student's history, not the manager decision queue.
    """
    status_filter = (status_filter or "ALL").upper()
    allowed_statuses = {"ALL", "PENDING", "APPROVED", "REJECTED"}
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

    if status_filter == "ALL":
        where.append("rr.status IN ('PENDING', 'APPROVED', 'REJECTED')")
    else:
        where.append("rr.status = %s")
        params.append(status_filter)

    search = (search or "").strip()
    if search:
        where.append(
            """(
                CONCAT_WS(' ', requester.first_name, requester.last_name) ILIKE %s
                OR COALESCE(requester_registry.student_number, '') ILIKE %s
                OR current_room.room_number ILIKE %s
                OR target_room.room_number ILIKE %s
            )"""
        )
        pattern = f"%{search}%"
        params.extend([pattern, pattern, pattern, pattern])

    where_sql = " AND ".join(where)
    joins = """
        FROM public.relocation_requests rr
        JOIN public.bed_reservations current_reservation
            ON current_reservation.id = rr.current_reservation_id
        JOIN public.student_profiles requester_profile
            ON requester_profile.id = current_reservation.student_profile_id
        JOIN public.users requester
            ON requester.id = requester_profile.user_id
        LEFT JOIN LATERAL (
            SELECT sr.student_number, sr.phone_number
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
                    WHEN 'APPROVED' THEN 1
                    WHEN 'REJECTED' THEN 2
                    ELSE 3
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


def cancel_student_relocation_request(*, user_id, relocation_request_id):
    """Allow only the initiating student to cancel a request before admin review."""
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    rr.status,
                    source_profile.user_id AS requester_user_id
                FROM public.relocation_requests rr
                JOIN public.bed_reservations source_reservation
                    ON source_reservation.id = rr.current_reservation_id
                JOIN public.student_profiles source_profile
                    ON source_profile.id = source_reservation.student_profile_id
                WHERE rr.id = %s
                FOR UPDATE OF rr
                """,
                [relocation_request_id],
            )
            row = cursor.fetchone()
            if row is None:
                raise NotFound("درخواست جابه‌جایی پیدا نشد.")

            request_status, requester_user_id = row
            if requester_user_id != user_id:
                raise PermissionDenied("فقط ثبت‌کننده درخواست می‌تواند آن را لغو کند.")

            if request_status not in {"WAITING_STUDENT", "PENDING"}:
                raise ValidationError(
                    "فقط درخواست‌های در انتظار پاسخ یا بررسی مدیر قابل لغو هستند."
                )

            cursor.execute(
                """
                UPDATE public.relocation_requests
                SET
                    status = 'CANCELLED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING id
                """,
                [relocation_request_id],
            )
            if cursor.fetchone() is None:
                raise NotFound("درخواست جابه‌جایی پیدا نشد.")

            cursor.execute(
                """
                SELECT
                    current_block.organization_id,
                    destination_room.room_number
                FROM public.relocation_requests rr
                JOIN public.bed_reservations source_reservation
                  ON source_reservation.id = rr.current_reservation_id
                JOIN public.beds source_bed ON source_bed.id = source_reservation.bed_id
                JOIN public.rooms source_room ON source_room.id = source_bed.room_id
                JOIN public.blocks current_block ON current_block.id = source_room.block_id
                JOIN public.beds destination_bed ON destination_bed.id = rr.requested_bed_id
                JOIN public.rooms destination_room ON destination_room.id = destination_bed.room_id
                WHERE rr.id = %s
                """,
                [relocation_request_id],
            )
            context = cursor.fetchone()
            if context:
                organization_id, room_number = context
                create_user_event(
                    cursor=cursor,
                    recipient_user_id=user_id,
                    actor_user_id=user_id,
                    organization_id=organization_id,
                    kind="ACTIVITY",
                    event_type="RELOCATION_CANCELLED_BY_STUDENT",
                    title="درخواست جابه‌جایی لغو شد",
                    body=f"درخواست جابه‌جایی به اتاق {room_number} توسط شما لغو شد.",
                    entity_type="RELOCATION",
                    entity_id=relocation_request_id,
                    payload={"relocationRequestId": int(relocation_request_id), "status": "cancelled"},
                )
                notify_organization_admins(
                    cursor=cursor,
                    organization_id=organization_id,
                    actor_user_id=user_id,
                    event_type="RELOCATION_CANCELLED_BY_STUDENT",
                    title="درخواست جابه‌جایی لغو شد",
                    body=f"درخواست جابه‌جایی به اتاق {room_number} توسط دانشجو لغو شد.",
                    entity_type="RELOCATION",
                    entity_id=relocation_request_id,
                    payload={"relocationRequestId": int(relocation_request_id), "status": "cancelled"},
                )

            return _get_relocation_request_summary(cursor, relocation_request_id)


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
                        destination_block.is_active AS destination_block_active,
                        source_profile.gender AS source_gender,
                        target_profile.gender AS target_gender,
                        destination_block.gender AS destination_gender
                    FROM public.relocation_requests rr
                    JOIN public.bed_reservations source
                        ON source.id = rr.current_reservation_id
                    JOIN public.student_profiles source_profile
                        ON source_profile.id = source.student_profile_id
                    JOIN public.beds destination_bed
                        ON destination_bed.id = rr.requested_bed_id
                    JOIN public.rooms destination_room
                        ON destination_room.id = destination_bed.room_id
                    JOIN public.blocks destination_block
                        ON destination_block.id = destination_room.block_id
                    LEFT JOIN public.bed_reservations target
                        ON target.id = rr.target_reservation_id
                    LEFT JOIN public.student_profiles target_profile
                        ON target_profile.id = target.student_profile_id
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
                    source_gender,
                    target_gender,
                    destination_gender,
                ) = row

                if request_status != "PENDING":
                    raise ValidationError({"status": "فقط درخواست‌های در انتظار بررسی مدیر قابل تصمیم‌گیری هستند."})
                if target_response not in {"NOT_REQUIRED", "ACCEPTED"}:
                    raise ValidationError("دانشجوی ساکن تخت مقصد هنوز موافقت نکرده است.")
                if action == "APPROVE":
                    normalized_source_gender = (source_gender or "").upper()
                    normalized_target_gender = (target_gender or "").upper()
                    normalized_destination_gender = (destination_gender or "").upper()
                    if (
                        normalized_source_gender not in {"MALE", "FEMALE"}
                        or normalized_source_gender != normalized_destination_gender
                        or (
                            is_swap
                            and normalized_target_gender != normalized_destination_gender
                        )
                    ):
                        raise ValidationError(
                            "جنسیت یکی از دانشجویان با جنسیت بلوک مقصد مطابقت ندارد؛ جابه‌جایی قابل تأیید نیست."
                        )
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
                    _emit_relocation_decision_events(
                        cursor,
                        relocation_request_id=relocation_request_id,
                        organization_id=organization_id,
                        actor_user_id=actor_user_id,
                        approved=False,
                        note=note,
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

                _emit_relocation_decision_events(
                    cursor,
                    relocation_request_id=relocation_request_id,
                    organization_id=organization_id,
                    actor_user_id=actor_user_id,
                    approved=True,
                    note=note,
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

def create_room_review(*, user_id, data):
    """Create a pending room review for the authenticated student's current stay.

    The reservation is resolved from the authenticated user; the client cannot
    submit another student's reservation_id. Each reservation can have only
    one room review (enforced both here and by uq_room_reviews_reservation).
    """

    rating = data["rating"]
    comment = (data.get("comment") or "").strip()
    if not comment:
        raise ValidationError({"comment": "متن نظر اتاق الزامی است."})

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                # Lock the student's profile first, matching the project's
                # profile -> reservation lock order in other services.
                cursor.execute(
                    """
                    SELECT sp.id, sp.gender
                    FROM public.student_profiles sp
                    JOIN public.users u ON u.id = sp.user_id
                    WHERE sp.user_id = %s
                      AND u.role = 'STUDENT'
                      AND u.is_active = TRUE
                    FOR UPDATE OF sp
                    """,
                    [user_id],
                )
                profile_row = cursor.fetchone()
                if profile_row is None:
                    raise PermissionDenied(
                        "پروفایل فعال دانشجویی برای این حساب پیدا نشد."
                    )

                student_profile_id, student_gender = profile_row
                student_gender = (student_gender or "").upper()
                if student_gender not in {"MALE", "FEMALE"}:
                    raise ValidationError({
                        "gender": "جنسیت حساب شما توسط مدیر مجموعه تعیین نشده است."
                    })

                # The review form on the current-room page applies to the
                # student's currently active, approved accommodation.
                cursor.execute(
                    """
                    SELECT
                        br.id AS reservation_id,
                        br.start_date,
                        br.end_date,
                        bd.id AS bed_id,
                        bd.bed_number,
                        r.id AS room_id,
                        r.room_number,
                        r.floor_number,
                        b.id AS block_id,
                        b.name AS building,
                        b.organization_id,
                        bd.is_active AS bed_is_active,
                        r.is_active AS room_is_active,
                        b.is_active AS block_is_active,
                        o.is_active AS organization_is_active,
                        b.gender AS block_gender
                    FROM public.bed_reservations br
                    JOIN public.beds bd ON bd.id = br.bed_id
                    JOIN public.rooms r ON r.id = bd.room_id
                    JOIN public.blocks b ON b.id = r.block_id
                    JOIN public.organizations o ON o.id = b.organization_id
                    WHERE br.student_profile_id = %s
                      AND br.status = 'APPROVED'
                      AND br.start_date <= CURRENT_DATE
                      AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                    ORDER BY br.start_date DESC, br.id DESC
                    LIMIT 1
                    FOR UPDATE OF br
                    """,
                    [student_profile_id],
                )
                reservation_row = cursor.fetchone()
                if reservation_row is None:
                    raise ValidationError(
                        "برای ثبت نظر اتاق، باید در حال حاضر رزرو تأییدشده و فعالی داشته باشید."
                    )

                reservation = _row_to_dict(cursor, reservation_row)
                if (reservation.get("block_gender") or "").upper() != student_gender:
                    raise ValidationError({
                        "gender": "جنسیت دانشجو با جنسیت بلوک محل اقامت مطابقت ندارد."
                    })
                if not all(
                    (
                        reservation["bed_is_active"],
                        reservation["room_is_active"],
                        reservation["block_is_active"],
                        reservation["organization_is_active"],
                    )
                ):
                    raise ValidationError(
                        "اتاق یا مجموعهٔ محل اقامت شما در حال حاضر فعال نیست."
                    )

                # Avoid a duplicate before attempting INSERT; the unique
                # constraint remains the final concurrency-safe protection.
                cursor.execute(
                    """
                    SELECT id
                    FROM public.room_reviews
                    WHERE reservation_id = %s
                    LIMIT 1
                    """,
                    [reservation["reservation_id"]],
                )
                if cursor.fetchone() is not None:
                    raise ValidationError(
                        {"review": "برای این دورهٔ اقامت قبلاً نظر ثبت کرده‌اید."}
                    )

                cursor.execute(
                    """
                    INSERT INTO public.room_reviews (
                        reservation_id,
                        rating,
                        comment,
                        status
                    )
                    VALUES (%s, %s, %s, 'PENDING')
                    RETURNING
                        id,
                        reservation_id,
                        rating,
                        comment,
                        status,
                        reviewed_by,
                        reviewed_at,
                        moderation_note,
                        created_at,
                        updated_at
                    """,
                    [reservation["reservation_id"], rating, comment],
                )
                review = _row_to_dict(cursor, cursor.fetchone())

                review["room"] = {
                    "room_id": reservation["room_id"],
                    "room_number": reservation["room_number"],
                    "floor_number": reservation["floor_number"],
                    "bed_id": reservation["bed_id"],
                    "bed_number": reservation["bed_number"],
                    "block_id": reservation["block_id"],
                    "building": reservation["building"],
                    "organization_id": reservation["organization_id"],
                }
                return review

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        constraint_name = getattr(
            getattr(cause, "diag", None),
            "constraint_name",
            None,
        )
        if constraint_name == "uq_room_reviews_reservation":
            raise ValidationError(
                {"review": "برای این دورهٔ اقامت قبلاً نظر ثبت کرده‌اید."}
            ) from exc
        raise
        
def create_student_review(*, user_id, data):
    """Create a moderated review about an overlapping roommate or floor-mate."""
    target_student_id = data["target_student_id"]
    rating = data["rating"]
    comment = (data.get("comment") or "").strip()

    if target_student_id == user_id:
        raise ValidationError({"target_student_id": "نمی‌توانید برای خودتان نظر ثبت کنید."})
    if not comment:
        raise ValidationError({"comment": "متن نظر الزامی است."})

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                # Resolve a pair of overlapping stays in the same room or on
                # the same floor of the same block and organization.
                cursor.execute(
                    """
                    SELECT
                        reviewer.id AS reviewer_reservation_id,
                        reviewer.student_profile_id AS reviewer_profile_id,
                        reviewed.id AS reviewed_reservation_id,
                        reviewed.student_profile_id AS reviewed_profile_id,
                        reviewer_room.id AS reviewer_room_id,
                        CASE
                            WHEN reviewer_room.id <> reviewed_room.id
                                THEN 'FLOOR_MATE'
                            WHEN (
                                (reviewer.end_date IS NOT NULL AND reviewer.end_date <= CURRENT_DATE)
                                OR (reviewed.end_date IS NOT NULL AND reviewed.end_date <= CURRENT_DATE)
                            ) THEN 'FORMER_ROOMMATE'
                            ELSE 'ROOMMATE'
                        END AS relationship_type
                    FROM public.bed_reservations reviewer
                    JOIN public.student_profiles reviewer_profile
                        ON reviewer_profile.id = reviewer.student_profile_id
                    JOIN public.users reviewer_user
                        ON reviewer_user.id = reviewer_profile.user_id
                    JOIN public.beds reviewer_bed
                        ON reviewer_bed.id = reviewer.bed_id
                    JOIN public.rooms reviewer_room
                        ON reviewer_room.id = reviewer_bed.room_id
                    JOIN public.blocks reviewer_block
                        ON reviewer_block.id = reviewer_room.block_id
                    JOIN public.bed_reservations reviewed
                        ON reviewed.id <> reviewer.id
                       AND reviewed.status IN ('APPROVED', 'COMPLETED')
                    JOIN public.student_profiles reviewed_profile
                        ON reviewed_profile.id = reviewed.student_profile_id
                    JOIN public.users reviewed_user
                        ON reviewed_user.id = reviewed_profile.user_id
                    JOIN public.beds reviewed_bed
                        ON reviewed_bed.id = reviewed.bed_id
                    JOIN public.rooms reviewed_room
                        ON reviewed_room.id = reviewed_bed.room_id
                    JOIN public.blocks reviewed_block
                        ON reviewed_block.id = reviewed_room.block_id
                    WHERE reviewer_user.id = %s
                      AND reviewer_user.role = 'STUDENT'
                      AND reviewer_user.is_active = TRUE
                      AND reviewer.status IN ('APPROVED', 'COMPLETED')
                      AND reviewer.start_date <= CURRENT_DATE
                      AND reviewed_user.id = %s
                      AND reviewed_user.role = 'STUDENT'
                      AND reviewed_user.is_active = TRUE
                      AND reviewed.start_date <= CURRENT_DATE
                      AND reviewer_block.organization_id = reviewed_block.organization_id
                      AND reviewer_block.id = reviewed_block.id
                      AND reviewer_block.gender = reviewed_block.gender
                      AND reviewer_profile.gender IS NOT NULL
                      AND reviewed_profile.gender IS NOT NULL
                      AND UPPER(reviewer_profile.gender) = reviewer_block.gender
                      AND UPPER(reviewed_profile.gender) = reviewed_block.gender
                      AND (
                          reviewer_room.id = reviewed_room.id
                          OR reviewer_room.floor_number = reviewed_room.floor_number
                      )
                      AND daterange(reviewer.start_date, reviewer.end_date, '[)')
                          && daterange(reviewed.start_date, reviewed.end_date, '[)')
                    ORDER BY
                        GREATEST(reviewer.start_date, reviewed.start_date) DESC,
                        reviewer.id DESC,
                        reviewed.id DESC
                    LIMIT 1
                    """,
                    [user_id, target_student_id],
                )
                pair = cursor.fetchone()
                if pair is None:
                    raise ValidationError({
                        "targetStudentId": (
                            "برای این دانشجو اقامت هم‌زمان در اتاق یا طبقهٔ یک بلوک هم‌جنس پیدا نشد."
                        )
                    })

                (
                    reviewer_reservation_id,
                    reviewer_profile_id,
                    reviewed_reservation_id,
                    reviewed_profile_id,
                    reviewer_room_id,
                    relationship_type,
                ) = pair

                # Lock profiles then reservations in a stable order and revalidate.
                profile_ids = sorted({reviewer_profile_id, reviewed_profile_id})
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
                    raise ValidationError("اطلاعات یکی از دانشجویان تغییر کرده است؛ دوباره تلاش کنید.")

                reservation_ids = sorted({reviewer_reservation_id, reviewed_reservation_id})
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
                    raise ValidationError("یکی از رزروهای اقامت دیگر موجود نیست؛ دوباره تلاش کنید.")

                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.bed_reservations reviewer
                        JOIN public.student_profiles reviewer_profile
                            ON reviewer_profile.id = reviewer.student_profile_id
                        JOIN public.users reviewer_user
                            ON reviewer_user.id = reviewer_profile.user_id
                        JOIN public.beds reviewer_bed
                            ON reviewer_bed.id = reviewer.bed_id
                        JOIN public.rooms reviewer_room
                            ON reviewer_room.id = reviewer_bed.room_id
                        JOIN public.blocks reviewer_block
                            ON reviewer_block.id = reviewer_room.block_id
                        JOIN public.bed_reservations reviewed
                            ON reviewed.id = %s
                           AND reviewed.id <> reviewer.id
                        JOIN public.student_profiles reviewed_profile
                            ON reviewed_profile.id = reviewed.student_profile_id
                        JOIN public.users reviewed_user
                            ON reviewed_user.id = reviewed_profile.user_id
                        JOIN public.beds reviewed_bed
                            ON reviewed_bed.id = reviewed.bed_id
                        JOIN public.rooms reviewed_room
                            ON reviewed_room.id = reviewed_bed.room_id
                        JOIN public.blocks reviewed_block
                            ON reviewed_block.id = reviewed_room.block_id
                        WHERE reviewer.id = %s
                          AND reviewer_profile.id = %s
                          AND reviewer_user.id = %s
                          AND reviewer_user.is_active = TRUE
                          AND reviewer.status IN ('APPROVED', 'COMPLETED')
                          AND reviewer.start_date <= CURRENT_DATE
                          AND reviewed_profile.id = %s
                          AND reviewed_user.id = %s
                          AND reviewed_user.is_active = TRUE
                          AND reviewed.status IN ('APPROVED', 'COMPLETED')
                          AND reviewed.start_date <= CURRENT_DATE
                          AND reviewer_block.id = reviewed_block.id
                          AND reviewer_block.organization_id = reviewed_block.organization_id
                          AND reviewer_block.gender = reviewed_block.gender
                          AND UPPER(reviewer_profile.gender) = reviewer_block.gender
                          AND UPPER(reviewed_profile.gender) = reviewed_block.gender
                          AND (
                              reviewer_room.id = reviewed_room.id
                              OR reviewer_room.floor_number = reviewed_room.floor_number
                          )
                          AND daterange(reviewer.start_date, reviewer.end_date, '[)')
                              && daterange(reviewed.start_date, reviewed.end_date, '[)')
                    )
                    """,
                    [
                        reviewed_reservation_id,
                        reviewer_reservation_id,
                        reviewer_profile_id,
                        user_id,
                        reviewed_profile_id,
                        target_student_id,
                    ],
                )
                if not cursor.fetchone()[0]:
                    raise ValidationError("رابطهٔ اقامت این دو دانشجو تغییر کرده است؛ امکان ثبت نظر وجود ندارد.")

                cursor.execute(
                    """
                    SELECT id
                    FROM public.student_reviews
                    WHERE reviewer_reservation_id = %s
                      AND reviewed_reservation_id = %s
                    LIMIT 1
                    """,
                    [reviewer_reservation_id, reviewed_reservation_id],
                )
                if cursor.fetchone():
                    raise ValidationError("برای این دانشجو و این دورهٔ اقامت قبلاً نظر ثبت کرده‌اید.")

                cursor.execute(
                    """
                    INSERT INTO public.student_reviews (
                        reviewer_reservation_id,
                        reviewed_reservation_id,
                        rating,
                        comment,
                        status
                    )
                    VALUES (%s, %s, %s, %s, 'PENDING')
                    RETURNING
                        id,
                        reviewer_reservation_id,
                        reviewed_reservation_id,
                        rating,
                        comment,
                        status,
                        reviewed_by,
                        reviewed_at,
                        moderation_note,
                        created_at,
                        updated_at
                    """,
                    [reviewer_reservation_id, reviewed_reservation_id, rating, comment],
                )
                review = _row_to_dict(cursor, cursor.fetchone())

                cursor.execute(
                    """
                    SELECT
                        reviewer_user.id AS reviewer_user_id,
                        reviewer_user.first_name AS reviewer_first_name,
                        reviewer_user.last_name AS reviewer_last_name,
                        reviewed_user.id AS reviewed_user_id,
                        reviewed_user.first_name AS reviewed_first_name,
                        reviewed_user.last_name AS reviewed_last_name,
                        reviewer_room.id AS reviewer_room_id,
                        reviewer_room.room_number AS reviewer_room_number,
                        reviewer_room.floor_number AS reviewer_floor_number,
                        reviewer_block.id AS block_id,
                        reviewer_block.name AS building_name,
                        reviewed_room.id AS target_room_id,
                        reviewed_room.room_number AS target_room_number,
                        reviewed_room.floor_number AS target_floor_number
                    FROM public.bed_reservations reviewer
                    JOIN public.student_profiles reviewer_profile
                        ON reviewer_profile.id = reviewer.student_profile_id
                    JOIN public.users reviewer_user
                        ON reviewer_user.id = reviewer_profile.user_id
                    JOIN public.beds reviewer_bed
                        ON reviewer_bed.id = reviewer.bed_id
                    JOIN public.rooms reviewer_room
                        ON reviewer_room.id = reviewer_bed.room_id
                    JOIN public.blocks reviewer_block
                        ON reviewer_block.id = reviewer_room.block_id
                    JOIN public.bed_reservations reviewed
                        ON reviewed.id = %s
                    JOIN public.student_profiles reviewed_profile
                        ON reviewed_profile.id = reviewed.student_profile_id
                    JOIN public.users reviewed_user
                        ON reviewed_user.id = reviewed_profile.user_id
                    JOIN public.beds reviewed_bed
                        ON reviewed_bed.id = reviewed.bed_id
                    JOIN public.rooms reviewed_room
                        ON reviewed_room.id = reviewed_bed.room_id
                    WHERE reviewer.id = %s
                    """,
                    [reviewed_reservation_id, reviewer_reservation_id],
                )
                context = _row_to_dict(cursor, cursor.fetchone())
                review["relationship_type"] = relationship_type
                review["reviewer"] = {
                    "user_id": context["reviewer_user_id"],
                    "first_name": context["reviewer_first_name"],
                    "last_name": context["reviewer_last_name"],
                }
                review["reviewed_student"] = {
                    "user_id": context["reviewed_user_id"],
                    "first_name": context["reviewed_first_name"],
                    "last_name": context["reviewed_last_name"],
                }
                review["room"] = {
                    "room_id": context["reviewer_room_id"],
                    "room_number": context["reviewer_room_number"],
                    "floor_number": context["reviewer_floor_number"],
                    "block_id": context["block_id"],
                    "building": context["building_name"],
                    "target_room_id": context["target_room_id"],
                    "target_room_number": context["target_room_number"],
                    "target_floor_number": context["target_floor_number"],
                }
                return review

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        constraint_name = getattr(getattr(cause, "diag", None), "constraint_name", None)
        if constraint_name == "uq_student_reviews_reservation_pair":
            raise ValidationError("برای این دانشجو و این دورهٔ اقامت قبلاً نظر ثبت کرده‌اید.") from exc
        raise

def _review_rows_cte_sql():
    """Shared, organization-scoped projection for room and student reviews."""
    return """
        WITH review_rows AS (
            SELECT
                rr.id,
                'ROOM'::varchar AS review_type,
                rr.rating,
                rr.comment,
                rr.status,
                rr.reviewed_by,
                rr.reviewed_at,
                rr.moderation_note,
                rr.created_at,
                reviewer.id AS student_user_id,
                reviewer.first_name AS student_first_name,
                reviewer.last_name AS student_last_name,
                reviewer_registry.student_number AS student_number,
                NULL::bigint AS target_student_user_id,
                NULL::varchar AS target_student_first_name,
                NULL::varchar AS target_student_last_name,
                NULL::varchar AS target_student_number,
                r.id AS room_id,
                r.room_number,
                r.floor_number,
                b.id AS block_id,
                b.name AS building_name,
                b.organization_id
            FROM public.room_reviews rr
            JOIN public.bed_reservations br
                ON br.id = rr.reservation_id
            JOIN public.student_profiles sp
                ON sp.id = br.student_profile_id
            JOIN public.users reviewer
                ON reviewer.id = sp.user_id
            JOIN public.beds bd
                ON bd.id = br.bed_id
            JOIN public.rooms r
                ON r.id = bd.room_id
            JOIN public.blocks b
                ON b.id = r.block_id
            LEFT JOIN LATERAL (
                SELECT sr.student_number
                FROM public.student_registry sr
                WHERE sr.user_id = reviewer.id
                  AND sr.organization_id = b.organization_id
                ORDER BY sr.created_at DESC, sr.id DESC
                LIMIT 1
            ) reviewer_registry ON TRUE
            WHERE sp.gender IS NOT NULL
              AND UPPER(sp.gender) = b.gender

            UNION ALL

            SELECT
                srw.id,
                'STUDENT'::varchar AS review_type,
                srw.rating,
                srw.comment,
                srw.status,
                srw.reviewed_by,
                srw.reviewed_at,
                srw.moderation_note,
                srw.created_at,
                reviewer.id AS student_user_id,
                reviewer.first_name AS student_first_name,
                reviewer.last_name AS student_last_name,
                reviewer_registry.student_number AS student_number,
                reviewed.id AS target_student_user_id,
                reviewed.first_name AS target_student_first_name,
                reviewed.last_name AS target_student_last_name,
                reviewed_registry.student_number AS target_student_number,
                r.id AS room_id,
                r.room_number,
                r.floor_number,
                b.id AS block_id,
                b.name AS building_name,
                b.organization_id
            FROM public.student_reviews srw
            JOIN public.bed_reservations reviewer_br
                ON reviewer_br.id = srw.reviewer_reservation_id
            JOIN public.student_profiles reviewer_sp
                ON reviewer_sp.id = reviewer_br.student_profile_id
            JOIN public.users reviewer
                ON reviewer.id = reviewer_sp.user_id
            JOIN public.bed_reservations reviewed_br
                ON reviewed_br.id = srw.reviewed_reservation_id
            JOIN public.student_profiles reviewed_sp
                ON reviewed_sp.id = reviewed_br.student_profile_id
            JOIN public.users reviewed
                ON reviewed.id = reviewed_sp.user_id
            JOIN public.beds bd
                ON bd.id = reviewer_br.bed_id
            JOIN public.rooms r
                ON r.id = bd.room_id
            JOIN public.blocks b
                ON b.id = r.block_id
            JOIN public.beds reviewed_bed
                ON reviewed_bed.id = reviewed_br.bed_id
            JOIN public.rooms reviewed_room
                ON reviewed_room.id = reviewed_bed.room_id
            JOIN public.blocks reviewed_block
                ON reviewed_block.id = reviewed_room.block_id
               AND reviewed_block.id = b.id
               AND reviewed_block.organization_id = b.organization_id
               AND (
                   reviewed_room.id = r.id
                   OR reviewed_room.floor_number = r.floor_number
               )
               AND reviewer_sp.gender IS NOT NULL
               AND reviewed_sp.gender IS NOT NULL
               AND UPPER(reviewer_sp.gender) = b.gender
               AND UPPER(reviewed_sp.gender) = b.gender
               AND daterange(reviewer_br.start_date, reviewer_br.end_date, '[)')
                   && daterange(reviewed_br.start_date, reviewed_br.end_date, '[)')
            LEFT JOIN LATERAL (
                SELECT registry.student_number
                FROM public.student_registry registry
                WHERE registry.user_id = reviewer.id
                  AND registry.organization_id = b.organization_id
                ORDER BY registry.created_at DESC, registry.id DESC
                LIMIT 1
            ) reviewer_registry ON TRUE
            LEFT JOIN LATERAL (
                SELECT registry.student_number
                FROM public.student_registry registry
                WHERE registry.user_id = reviewed.id
                  AND registry.organization_id = b.organization_id
                ORDER BY registry.created_at DESC, registry.id DESC
                LIMIT 1
            ) reviewed_registry ON TRUE
        )
    """


def get_organization_reviews(
    *,
    organization_id,
    review_type="ALL",
    status_filter="ALL",
    rating=None,
    search="",
    page=1,
    page_size=20,
    sort_by="newest",
):
    """Return paginated reviews, organization-wide stats and filters."""
    review_type = (review_type or "ALL").upper()
    status_filter = (status_filter or "ALL").upper()
    allowed_types = {"ALL", "ROOM", "STUDENT"}
    allowed_statuses = {"ALL", "PENDING", "PUBLISHED", "HIDDEN"}

    if review_type not in allowed_types:
        raise ValidationError({"type": "نوع نظر معتبر نیست."})
    if status_filter not in allowed_statuses:
        raise ValidationError({"status": "وضعیت نظر معتبر نیست."})
    if page < 1:
        raise ValidationError({"page": "شماره صفحه باید حداقل ۱ باشد."})
    if not 1 <= page_size <= 100:
        raise ValidationError({"page_size": "اندازه صفحه باید بین ۱ تا ۱۰۰ باشد."})
    if rating is not None and rating not in (1, 2, 3, 4, 5):
        raise ValidationError({"rating": "امتیاز باید بین ۱ تا ۵ باشد."})

    sort_columns = {
        "newest": "created_at DESC, id DESC, review_type",
        "oldest": "created_at ASC, id ASC, review_type",
        "highest": "rating DESC, created_at DESC, id DESC",
        "lowest": "rating ASC, created_at DESC, id DESC",
    }
    sort_sql = sort_columns.get((sort_by or "newest").lower())
    if sort_sql is None:
        raise ValidationError({"sortBy": "مرتب‌سازی انتخاب‌شده معتبر نیست."})

    conditions = ["organization_id = %s"]
    params = [organization_id]
    if review_type != "ALL":
        conditions.append("review_type = %s")
        params.append(review_type)
    if status_filter != "ALL":
        conditions.append("status = %s")
        params.append(status_filter)
    if rating is not None:
        conditions.append("rating = %s")
        params.append(rating)
    search = (search or "").strip()
    if search:
        conditions.append(
            """(
                CONCAT_WS(' ', student_first_name, student_last_name) ILIKE %s
                OR COALESCE(student_number, '') ILIKE %s
                OR COALESCE(room_number, '') ILIKE %s
                OR COALESCE(building_name, '') ILIKE %s
                OR CONCAT_WS(' ', target_student_first_name, target_student_last_name) ILIKE %s
                OR COALESCE(target_student_number, '') ILIKE %s
            )"""
        )
        pattern = f"%{search}%"
        params.extend([pattern] * 6)

    where_sql = " WHERE " + " AND ".join(conditions)
    offset = (page - 1) * page_size
    cte_sql = _review_rows_cte_sql()

    with connection.cursor() as cursor:
        cursor.execute(
            cte_sql + """
                SELECT
                    COUNT(*) AS total,
                    COALESCE(ROUND(AVG(rating)::numeric, 1), 0)::float AS average,
                    COUNT(*) FILTER (WHERE status = 'PUBLISHED') AS published,
                    COUNT(*) FILTER (WHERE status = 'PENDING') AS pending,
                    COUNT(*) FILTER (WHERE status = 'HIDDEN') AS hidden
                FROM review_rows
                WHERE organization_id = %s
            """,
            [organization_id],
        )
        stats_row = cursor.fetchone()
        stats = {
            "total": int(stats_row[0] or 0),
            "average": float(stats_row[1] or 0),
            "published": int(stats_row[2] or 0),
            "pending": int(stats_row[3] or 0),
            "hidden": int(stats_row[4] or 0),
        }

        cursor.execute(
            cte_sql + " SELECT COUNT(*) FROM review_rows " + where_sql,
            params,
        )
        total_count = cursor.fetchone()[0]

        cursor.execute(
            cte_sql + """
                SELECT
                    id,
                    review_type,
                    rating,
                    comment,
                    status,
                    reviewed_by,
                    reviewed_at,
                    moderation_note,
                    created_at,
                    student_user_id,
                    student_first_name,
                    student_last_name,
                    student_number,
                    target_student_user_id,
                    target_student_first_name,
                    target_student_last_name,
                    target_student_number,
                    room_id,
                    room_number,
                    floor_number,
                    block_id,
                    building_name
                FROM review_rows
            """ + where_sql + f"""
                ORDER BY {sort_sql}
                LIMIT %s OFFSET %s
            """,
            [*params, page_size, offset],
        )
        columns = [column[0] for column in cursor.description]
        reviews = [dict(zip(columns, row)) for row in cursor.fetchall()]

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "stats": stats,
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": page + 1 if page < total_pages else None,
        "previous_page": page - 1 if page > 1 else None,
        "reviews": reviews,
    }


def update_review_moderation(
    *,
    organization_id,
    review_type,
    review_id,
    status,
    actor_user_id,
    moderation_note=None,
):
    """Publish, hide, or return a review to pending within the admin's org."""
    review_type = (review_type or "").upper()
    status = (status or "").upper()
    table_by_type = {"ROOM": "room_reviews", "STUDENT": "student_reviews"}
    table_name = table_by_type.get(review_type)
    if table_name is None:
        raise ValidationError({"type": "نوع نظر معتبر نیست."})
    if status not in {"PENDING", "PUBLISHED", "HIDDEN"}:
        raise ValidationError({"status": "وضعیت انتشار معتبر نیست."})

    note = (moderation_note or "").strip() or None
    if status == "PENDING":
        reviewer_id = None
        reviewed_at_sql = "NULL"
        note = None
    else:
        reviewer_id = actor_user_id
        reviewed_at_sql = "CURRENT_TIMESTAMP"

    if review_type == "ROOM":
        scope_sql = """
            SELECT review.id
            FROM public.room_reviews review
            JOIN public.bed_reservations br ON br.id = review.reservation_id
            JOIN public.beds bd ON bd.id = br.bed_id
            JOIN public.rooms r ON r.id = bd.room_id
            JOIN public.blocks b ON b.id = r.block_id
            WHERE review.id = %s AND b.organization_id = %s
            FOR UPDATE OF review
        """
    else:
        scope_sql = """
            SELECT review.id
            FROM public.student_reviews review
            JOIN public.bed_reservations br ON br.id = review.reviewer_reservation_id
            JOIN public.beds bd ON bd.id = br.bed_id
            JOIN public.rooms r ON r.id = bd.room_id
            JOIN public.blocks b ON b.id = r.block_id
            WHERE review.id = %s AND b.organization_id = %s
            FOR UPDATE OF review
        """

    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(scope_sql, [review_id, organization_id])
            if cursor.fetchone() is None:
                raise NotFound("نظر موردنظر در این مجموعه پیدا نشد.")

            cursor.execute(
                f"""
                    UPDATE public.{table_name}
                    SET
                        status = %s,
                        reviewed_by = %s,
                        reviewed_at = {reviewed_at_sql},
                        moderation_note = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                """,
                [status, reviewer_id, note, review_id],
            )

    result = get_organization_reviews(
        organization_id=organization_id,
        review_type=review_type,
        status_filter="ALL",
        page=1,
        page_size=100,
    )
    review = next((item for item in result["reviews"] if item["id"] == review_id), None)
    if review is None:
        # The review may be outside the first page after an update; fetch it directly.
        with connection.cursor() as cursor:
            cursor.execute(
                _review_rows_cte_sql() + """
                    SELECT * FROM review_rows
                    WHERE organization_id = %s
                      AND review_type = %s
                      AND id = %s
                """,
                [organization_id, review_type, review_id],
            )
            row = cursor.fetchone()
            if row is not None:
                review = dict(zip([column[0] for column in cursor.description], row))
    return review

from django.db import connection
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError


def _get_active_student_context(cursor, user_id):
    """Resolve the student's active organization and manager-assigned gender."""
    cursor.execute(
        """
        SELECT sr.organization_id, sp.gender
        FROM public.student_registry sr
        JOIN public.organizations o
            ON o.id = sr.organization_id
           AND o.is_active = TRUE
        JOIN public.users u
            ON u.id = sr.user_id
           AND u.role = 'STUDENT'
           AND u.is_active = TRUE
        JOIN public.student_profiles sp
            ON sp.user_id = u.id
        WHERE sr.user_id = %s
          AND sr.verification_status = 'VERIFIED'
          AND sr.claimed_at IS NOT NULL
        ORDER BY sr.claimed_at DESC, sr.id DESC
        LIMIT 1
        """,
        [user_id],
    )
    row = cursor.fetchone()
    if row is None:
        raise PermissionDenied("به اطلاعات این بخش از مجموعه دسترسی ندارید.")
    gender = (row[1] or "").upper()
    if gender not in {"MALE", "FEMALE"}:
        raise ValidationError({
            "gender": "جنسیت حساب شما توسط مدیر مجموعه تعیین نشده است."
        })
    return row[0], gender


def _validate_review_pagination(page, page_size):
    if page < 1:
        raise ValidationError({"page": "شماره صفحه باید حداقل ۱ باشد."})
    if not 1 <= page_size <= 100:
        raise ValidationError({"page_size": "تعداد نتایج باید بین ۱ تا ۱۰۰ باشد."})


def get_published_room_reviews(*, user_id, room_id, page=1, page_size=20):
    """Return only published reviews for a room in the student's own organization."""
    _validate_review_pagination(page, page_size)
    offset = (page - 1) * page_size

    with connection.cursor() as cursor:
        organization_id, student_gender = _get_active_student_context(cursor, user_id)

        cursor.execute(
            """
            SELECT
                r.id,
                r.room_number,
                r.floor_number,
                b.id AS block_id,
                b.name AS building_name
            FROM public.rooms r
            JOIN public.blocks b ON b.id = r.block_id
            JOIN public.organizations o ON o.id = b.organization_id
            WHERE r.id = %s
              AND b.organization_id = %s
              AND b.gender = %s
              AND r.is_active = TRUE
              AND b.is_active = TRUE
              AND o.is_active = TRUE
            """,
            [room_id, organization_id, student_gender],
        )
        room_row = cursor.fetchone()
        if room_row is None:
            raise NotFound("اتاق موردنظر در مجموعهٔ شما پیدا نشد.")

        room = {
            "id": room_row[0],
            "room_number": room_row[1],
            "floor_number": room_row[2],
            "block_id": room_row[3],
            "building_name": room_row[4],
        }

        base_from = """
            FROM public.room_reviews review
            JOIN public.bed_reservations reservation
                ON reservation.id = review.reservation_id
            JOIN public.student_profiles author_profile
                ON author_profile.id = reservation.student_profile_id
            JOIN public.users author
                ON author.id = author_profile.user_id
            JOIN public.beds bed
                ON bed.id = reservation.bed_id
            JOIN public.rooms review_room
                ON review_room.id = bed.room_id
            JOIN public.blocks review_block
                ON review_block.id = review_room.block_id
            LEFT JOIN LATERAL (
                SELECT registry.student_number
                FROM public.student_registry registry
                WHERE registry.user_id = author.id
                  AND registry.organization_id = %s
                ORDER BY registry.created_at DESC, registry.id DESC
                LIMIT 1
            ) author_registry ON TRUE
            WHERE review.status = 'PUBLISHED'
              AND review_room.id = %s
              AND review_block.organization_id = %s
              AND review_block.gender = %s
              AND UPPER(author_profile.gender) = review_block.gender
        """
        base_params = [organization_id, room_id, organization_id, student_gender]

        cursor.execute(
            "SELECT COUNT(*), "
            "COALESCE(ROUND(AVG(review.rating)::numeric, 1), 0)::float, "
            "COUNT(*) FILTER (WHERE review.rating = 1), "
            "COUNT(*) FILTER (WHERE review.rating = 2), "
            "COUNT(*) FILTER (WHERE review.rating = 3), "
            "COUNT(*) FILTER (WHERE review.rating = 4), "
            "COUNT(*) FILTER (WHERE review.rating = 5) " + base_from,
            base_params,
        )
        total_count, average, one, two, three, four, five = cursor.fetchone()

        cursor.execute(
            """
            SELECT
                review.id,
                review.reservation_id,
                review.rating,
                review.comment,
                review.created_at,
                author.id AS author_user_id,
                author.first_name AS author_first_name,
                author.last_name AS author_last_name,
                author_registry.student_number
            """ + base_from + """
            ORDER BY review.created_at DESC, review.id DESC
            LIMIT %s OFFSET %s
            """,
            [*base_params, page_size, offset],
        )
        columns = [column[0] for column in cursor.description]
        reviews = []
        for row in cursor.fetchall():
            item = dict(zip(columns, row))
            reviews.append({
                "id": item["id"],
                "reservation_id": item["reservation_id"],
                "rating": item["rating"],
                "comment": item["comment"],
                "created_at": item["created_at"],
                "author": {
                    "user_id": item["author_user_id"],
                    "first_name": item["author_first_name"],
                    "last_name": item["author_last_name"],
                    "student_number": item["student_number"],
                },
            })

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "room": room,
        "summary": {
            "total_reviews": total_count,
            "average_rating": average,
            "rating_distribution": {
                1: one,
                2: two,
                3: three,
                4: four,
                5: five,
            },
        },
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": page + 1 if page < total_pages else None,
        "previous_page": page - 1 if page > 1 else None,
        "reviews": reviews,
    }


def get_published_student_reviews(
    *, requester_user_id, target_student_user_id=None, page=1, page_size=20
):
    """Return published reviews about a student visible in the requester's org/gender."""
    _validate_review_pagination(page, page_size)
    offset = (page - 1) * page_size
    target_student_user_id = target_student_user_id or requester_user_id

    with connection.cursor() as cursor:
        organization_id, requester_gender = _get_active_student_context(
            cursor, requester_user_id
        )

        cursor.execute(
            """
            SELECT
                target_profile.id,
                target_user.id,
                target_user.first_name,
                target_user.last_name,
                target_registry.student_number
            FROM public.student_profiles target_profile
            JOIN public.users target_user
                ON target_user.id = target_profile.user_id
               AND target_user.role = 'STUDENT'
               AND target_user.is_active = TRUE
            JOIN LATERAL (
                SELECT registry.student_number, registry.organization_id
                FROM public.student_registry registry
                WHERE registry.user_id = target_user.id
                  AND registry.organization_id = %s
                  AND registry.verification_status = 'VERIFIED'
                  AND registry.claimed_at IS NOT NULL
                ORDER BY registry.claimed_at DESC, registry.id DESC
                LIMIT 1
            ) target_registry ON TRUE
            WHERE target_user.id = %s
              AND UPPER(target_profile.gender) = %s
            """,
            [organization_id, target_student_user_id, requester_gender],
        )
        target_row = cursor.fetchone()
        if target_row is None:
            raise NotFound("دانشجوی موردنظر در مجموعهٔ شما پیدا نشد.")

        target_profile_id, target_user_id, target_first, target_last, target_number = target_row

        base_from = """
            FROM public.student_reviews review
            JOIN public.bed_reservations author_reservation
                ON author_reservation.id = review.reviewer_reservation_id
            JOIN public.student_profiles author_profile
                ON author_profile.id = author_reservation.student_profile_id
            JOIN public.users author
                ON author.id = author_profile.user_id
            JOIN public.beds author_bed
                ON author_bed.id = author_reservation.bed_id
            JOIN public.rooms author_room
                ON author_room.id = author_bed.room_id
            JOIN public.blocks author_block
                ON author_block.id = author_room.block_id
            JOIN public.bed_reservations target_reservation
                ON target_reservation.id = review.reviewed_reservation_id
            JOIN public.student_profiles target_profile
                ON target_profile.id = target_reservation.student_profile_id
            JOIN public.beds target_bed
                ON target_bed.id = target_reservation.bed_id
            JOIN public.rooms target_room
                ON target_room.id = target_bed.room_id
            JOIN public.blocks target_block
                ON target_block.id = target_room.block_id
            LEFT JOIN LATERAL (
                SELECT registry.student_number
                FROM public.student_registry registry
                WHERE registry.user_id = author.id
                  AND registry.organization_id = author_block.organization_id
                ORDER BY registry.created_at DESC, registry.id DESC
                LIMIT 1
            ) author_registry ON TRUE
            WHERE review.status = 'PUBLISHED'
              AND target_profile.id = %s
              AND target_block.organization_id = %s
              AND author_block.organization_id = %s
              AND target_block.gender = %s
              AND author_block.gender = %s
              AND UPPER(target_profile.gender) = %s
              AND UPPER(author_profile.gender) = %s
        """
        base_params = [
            target_profile_id,
            organization_id,
            organization_id,
            requester_gender,
            requester_gender,
            requester_gender,
            requester_gender,
        ]

        cursor.execute(
            "SELECT COUNT(*), "
            "COALESCE(ROUND(AVG(review.rating)::numeric, 1), 0)::float, "
            "COUNT(*) FILTER (WHERE review.rating = 1), "
            "COUNT(*) FILTER (WHERE review.rating = 2), "
            "COUNT(*) FILTER (WHERE review.rating = 3), "
            "COUNT(*) FILTER (WHERE review.rating = 4), "
            "COUNT(*) FILTER (WHERE review.rating = 5) " + base_from,
            base_params,
        )
        total_count, average, one, two, three, four, five = cursor.fetchone()

        cursor.execute(
            """
            SELECT
                review.id,
                review.reviewer_reservation_id,
                review.reviewed_reservation_id,
                review.rating,
                review.comment,
                review.created_at,
                author.id AS author_user_id,
                author.first_name AS author_first_name,
                author.last_name AS author_last_name,
                author_registry.student_number,
                author_reservation.end_date AS author_end_date,
                target_reservation.end_date AS target_end_date,
                author_room.id AS author_room_id,
                author_room.room_number AS author_room_number,
                author_room.floor_number AS author_floor_number,
                author_block.name AS author_building_name,
                target_room.id AS target_room_id,
                target_room.room_number AS target_room_number,
                target_room.floor_number AS target_floor_number,
                target_block.name AS target_building_name,
                CASE
                    WHEN author_room.id <> target_room.id THEN 'FLOOR_MATE'
                    WHEN (
                        (author_reservation.end_date IS NOT NULL AND author_reservation.end_date <= CURRENT_DATE)
                        OR (target_reservation.end_date IS NOT NULL AND target_reservation.end_date <= CURRENT_DATE)
                    ) THEN 'FORMER_ROOMMATE'
                    ELSE 'ROOMMATE'
                END AS relationship_type
            """ + base_from + """
            ORDER BY review.created_at DESC, review.id DESC
            LIMIT %s OFFSET %s
            """,
            [*base_params, page_size, offset],
        )
        columns = [column[0] for column in cursor.description]
        reviews = []
        for row in cursor.fetchall():
            item = dict(zip(columns, row))
            reviews.append({
                "id": item["id"],
                "reviewer_reservation_id": item["reviewer_reservation_id"],
                "reviewed_reservation_id": item["reviewed_reservation_id"],
                "rating": item["rating"],
                "comment": item["comment"],
                "created_at": item["created_at"],
                "relationship_type": item["relationship_type"],
                "author": {
                    "user_id": item["author_user_id"],
                    "first_name": item["author_first_name"],
                    "last_name": item["author_last_name"],
                    "student_number": item["student_number"],
                },
                "room": {
                    "id": item["author_room_id"],
                    "room_number": item["author_room_number"],
                    "floor_number": item["author_floor_number"],
                    "building_name": item["author_building_name"],
                    "target_room_id": item["target_room_id"],
                    "target_room_number": item["target_room_number"],
                    "target_floor_number": item["target_floor_number"],
                    "target_building_name": item["target_building_name"],
                },
            })

    total_pages = (total_count + page_size - 1) // page_size
    return {
        "student": {
            "user_id": target_user_id,
            "first_name": target_first,
            "last_name": target_last,
            "student_number": target_number,
        },
        "summary": {
            "total_reviews": total_count,
            "average_rating": average,
            "rating_distribution": {1: one, 2: two, 3: three, 4: four, 5: five},
        },
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": page + 1 if page < total_pages else None,
        "previous_page": page - 1 if page > 1 else None,
        "reviews": reviews,
    }
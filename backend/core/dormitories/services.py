from django.db import connection, transaction, IntegrityError
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.exceptions import NotFound
import json

def _normalize_amenities(value):
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return []
    return value if isinstance(value, list) else []


def _build_ai_room_matching_index(room_results, student_results):
    """Index cached AI percentages by room; expose no student identifiers."""
    room_results = _normalize_amenities(room_results)
    student_results = _normalize_amenities(student_results)
    by_room = {}

    for item in room_results:
        if not isinstance(item, dict):
            continue
        try:
            room_id = int(item.get("id"))
            percent = int(item.get("compatibilityPercent"))
        except (TypeError, ValueError):
            continue
        if not 0 <= percent <= 100:
            continue
        by_room[room_id] = {
            "roomCompatibilityPercent": percent,
            "roommateCompatibilityPercents": [],
            "roommateMatchesByProfileId": {},
        }

    for item in student_results:
        if not isinstance(item, dict):
            continue
        try:
            room_id = int(item.get("roomId"))
            percent = int(item.get("compatibilityPercent"))
        except (TypeError, ValueError):
            continue
        if not 0 <= percent <= 100:
            continue
        if room_id in by_room:
            by_room[room_id]["roommateCompatibilityPercents"].append(percent)
            # This key exists only inside Django's in-memory cache index.
            # It is never serialized into public room or AI response payloads.
            profile_id = item.get("studentProfileId")
            try:
                profile_id = int(profile_id)
            except (TypeError, ValueError):
                profile_id = None
            if profile_id is not None:
                by_room[room_id]["roommateMatchesByProfileId"][profile_id] = {
                    "compatibilityPercent": percent,
                    "reason": item.get("reason"),
                }

    return by_room


def _serialize_ai_matching_for_room(room_id, ai_matching_by_room):
    """Return only room/roommate percentages, or None when no score exists."""
    try:
        room_id = int(room_id)
    except (TypeError, ValueError):
        return None
    result = ai_matching_by_room.get(room_id)
    if result is None:
        return None
    return {
        "roomCompatibilityPercent": result["roomCompatibilityPercent"],
        "roommateCompatibilityPercents": list(
            result["roommateCompatibilityPercents"]
        ),
    }


def _get_student_ai_matching_index(*, user_id, organization_id):
    """Load the latest stored AI result for the requester and organization."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT room_results, student_results
            FROM public.student_ai_matching_results
            WHERE student_user_id = %s
              AND organization_id = %s
            ORDER BY generated_at DESC, id DESC
            LIMIT 1
            """,
            [user_id, organization_id],
        )
        row = cursor.fetchone()

    if row is None:
        return {}
    return _build_ai_room_matching_index(row[0], row[1])


def _attach_ai_matching_to_rooms(*, user_id, rooms):
    """Attach cached scores to student room-list records without PII/reasons."""
    if not rooms:
        return
    organization_id = rooms[0].get("organization_id")
    ai_matching_by_room = _get_student_ai_matching_index(
        user_id=user_id,
        organization_id=organization_id,
    )
    for room in rooms:
        room["aiMatching"] = _serialize_ai_matching_for_room(
            room.get("id"), ai_matching_by_room
        )


def _set_room_amenity(
    cursor,
    *,
    room_id,
    amenity_code,
    enabled,
    actor_user_id,
):
    """Synchronize a boolean room feature with the normalized amenity tables."""
    cursor.execute(
        """
        SELECT id
        FROM public.amenities
        WHERE code = %s AND is_active = TRUE
        LIMIT 1
        """,
        [amenity_code],
    )
    amenity = cursor.fetchone()
    if amenity is None:
        raise ValidationError({
            "amenities": (
                f"امکانات پایه {amenity_code} در پایگاه داده ثبت نشده است؛ "
                "ابتدا migration امکانات اتاق را اجرا کنید."
            )
        })

    amenity_id = amenity[0]
    if enabled:
        cursor.execute(
            """
            INSERT INTO public.room_amenities (
                room_id, amenity_id, created_by
            )
            VALUES (%s, %s, %s)
            ON CONFLICT (room_id, amenity_id) DO NOTHING
            """,
            [room_id, amenity_id, actor_user_id],
        )
    else:
        cursor.execute(
            """
            DELETE FROM public.room_amenities
            WHERE room_id = %s AND amenity_id = %s
            """,
            [room_id, amenity_id],
        )

def create_block(*, organization_id, actor_user_id, data):
    """Create a gender-specific block with code and floor metadata."""
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                _lock_organization_admin(
                    cursor,
                    organization_id=organization_id,
                    actor_user_id=actor_user_id,
                )

                name = data["name"].strip()
                code = data["code"].strip()
                floor_count = int(data["floors"])
                description = data.get("description")
                accommodation_rules = data.get("accommodationRules", [])
                gender = str(data["gender"]).strip().upper()

                if gender not in {"MALE", "FEMALE"}:
                    raise ValidationError({
                        "gender": "جنسیت بلوک باید MALE یا FEMALE باشد."
                    })

                cursor.execute(
                    """
                    SELECT
                        EXISTS (
                            SELECT 1 FROM public.blocks
                            WHERE organization_id = %s
                              AND is_active = TRUE
                              AND LOWER(BTRIM(name)) = LOWER(BTRIM(%s))
                        ),
                        EXISTS (
                            SELECT 1 FROM public.blocks
                            WHERE organization_id = %s
                              AND is_active = TRUE
                              AND code IS NOT NULL
                              AND LOWER(BTRIM(code)) = LOWER(BTRIM(%s))
                        )
                    """,
                    [organization_id, name, organization_id, code],
                )
                duplicate_name, duplicate_code = cursor.fetchone()
                if duplicate_name:
                    raise ValidationError({
                        "name": "بلوک دیگری با این نام در این مجموعه وجود دارد."
                    })
                if duplicate_code:
                    raise ValidationError({
                        "code": "کد دیگری با این مقدار در این مجموعه ثبت شده است."
                    })

                cursor.execute(
                    """
                    INSERT INTO public.blocks (
                        organization_id, name, code, floor_count,
                        description, gender, accommodation_rules, created_by
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s)
                    RETURNING id
                    """,
                    [
                        organization_id,
                        name,
                        code,
                        floor_count,
                        description,
                        gender,
                        json.dumps(accommodation_rules, ensure_ascii=False),
                        actor_user_id,
                    ],
                )
                block_id = cursor.fetchone()[0]
                return _organization_block_payload(
                    cursor,
                    organization_id=organization_id,
                    block_id=block_id,
                )
    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        diagnostic = getattr(cause, "diag", None)
        constraint_name = getattr(diagnostic, "constraint_name", None)
        if constraint_name == "uq_blocks_org_name":
            raise ValidationError({
                "name": "بلوک دیگری با این نام در این مجموعه وجود دارد."
            }) from exc
        if constraint_name == "uq_blocks_org_code_ci":
            raise ValidationError({
                "code": "کد دیگری با این مقدار در این مجموعه ثبت شده است."
            }) from exc
        if constraint_name == "chk_blocks_gender":
            raise ValidationError({
                "gender": "جنسیت بلوک باید MALE یا FEMALE باشد."
            }) from exc
        raise


def _organization_block_payload(cursor, *, organization_id, block_id):
    """Return the block contract consumed by the organization admin UI."""
    cursor.execute(
        """
        SELECT
            b.id,
            b.organization_id,
            b.name,
            b.code,
            b.floor_count,
            b.description,
            b.gender,
            b.is_active,
            b.created_by,
            b.created_at,
            b.updated_at,
            (
                SELECT COUNT(*)
                FROM public.rooms r
                WHERE r.block_id = b.id
            ) AS total_rooms,
            (
                SELECT COUNT(*)
                FROM public.rooms r
                WHERE r.block_id = b.id AND r.is_active = TRUE
            ) AS active_rooms,
            (
                SELECT COUNT(*)
                FROM public.beds bd
                JOIN public.rooms r ON r.id = bd.room_id
                WHERE r.block_id = b.id AND bd.is_active = TRUE
            ) AS active_beds,
            (
                SELECT COUNT(*)
                FROM public.beds bd
                JOIN public.rooms r ON r.id = bd.room_id
                WHERE r.block_id = b.id
                  AND bd.is_active = TRUE
                  AND EXISTS (
                      SELECT 1
                      FROM public.bed_reservations br
                      WHERE br.bed_id = bd.id
                        AND br.status = 'APPROVED'
                        AND br.start_date <= CURRENT_DATE
                        AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                  )
            ) AS occupied_beds,
            (
                SELECT COUNT(*)
                FROM public.beds bd
                JOIN public.rooms r ON r.id = bd.room_id
                WHERE r.block_id = b.id
                  AND bd.is_active = TRUE
                  AND EXISTS (
                      SELECT 1
                      FROM public.bed_reservations br
                      WHERE br.bed_id = bd.id
                        AND br.status = 'PENDING'
                  )
            ) AS pending_beds,
            COALESCE(b.accommodation_rules, '[]'::jsonb) AS accommodation_rules
        FROM public.blocks b
        WHERE b.id = %s
          AND b.organization_id = %s
          AND b.is_active = TRUE
        """,
        [block_id, organization_id],
    )
    row = cursor.fetchone()
    if row is None:
        raise NotFound("بلوک موردنظر در این مجموعه پیدا نشد.")

    gender = row[6].lower() if row[6] else None
    is_active = bool(row[7])
    floors = int(row[4]) if row[4] is not None else None

    # CamelCase fields match the existing frontend Building type.
    return {
    "id": str(row[0]),
    "organizationId": str(row[1]),
    "name": row[2],
    "code": row[3],
    "floors": floors,
    "gender": gender,
    "status": "active" if is_active else "inactive",
    "description": row[5],
    "isActive": is_active,
    "totalRooms": int(row[11] or 0),
    "activeRooms": int(row[12] or 0),
    "capacity": int(row[13] or 0),
    "occupied": int(row[14] or 0),
    "pending": int(row[15] or 0),
    "accommodationRules": _normalize_amenities(row[16]) if len(row) > 16 else [],
    "createdBy": row[8],
    "createdAt": row[9],
    "updatedAt": row[10],
}


def get_organization_block_options(*, organization_id):
    """Return the lightweight active block list used by organization forms."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id, name, floor_count
            FROM public.blocks
            WHERE organization_id = %s
              AND is_active = TRUE
            ORDER BY name, id
            """,
            [organization_id],
        )
        rows = cursor.fetchall()
    blocks = [
        {"id": int(row[0]), "name": row[1], "floors": int(row[2] or 0)}
        for row in rows
    ]
    return {"count": len(blocks), "blocks": blocks}


def get_organization_blocks(*, organization_id):
    """Retrieve active blocks belonging to one organization."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT id
            FROM public.blocks
            WHERE organization_id = %s
              AND is_active = TRUE
            ORDER BY created_at DESC, id DESC
            """,
            [organization_id],
        )
        block_ids = [row[0] for row in cursor.fetchall()]
        blocks = [
            _organization_block_payload(
                cursor,
                organization_id=organization_id,
                block_id=block_id,
            )
            for block_id in block_ids
        ]
    return {"count": len(blocks), "blocks": blocks}


def get_organization_block_detail(*, organization_id, block_id, actor_user_id):
    """Retrieve one block, only within the requesting admin's organization."""
    with transaction.atomic():
        with connection.cursor() as cursor:
            _lock_organization_admin(
                cursor,
                organization_id=organization_id,
                actor_user_id=actor_user_id,
            )
            return _organization_block_payload(
                cursor,
                organization_id=organization_id,
                block_id=block_id,
            )


def update_organization_block(
    *, organization_id, block_id, actor_user_id, data
):
    """Update block metadata without allowing its gender to change."""
    allowed_fields = {"name", "code", "floors", "description", "accommodationRules"}
    updates = {key: value for key, value in data.items() if key in allowed_fields}
    if not updates:
        raise ValidationError("حداقل یک فیلد مجاز برای ویرایش بلوک ارسال کنید.")

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                _lock_organization_admin(
                    cursor,
                    organization_id=organization_id,
                    actor_user_id=actor_user_id,
                )
                cursor.execute(
                    """
                    SELECT id, name, code, floor_count, is_active
                    FROM public.blocks
                    WHERE id = %s AND organization_id = %s
                    FOR UPDATE
                    """,
                    [block_id, organization_id],
                )
                block = cursor.fetchone()
                if block is None:
                    raise NotFound("بلوک موردنظر در این مجموعه پیدا نشد.")
                if not block[4]:
                    raise ValidationError("بلوک غیرفعال است و امکان ویرایش ندارد.")

                if "name" in updates:
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1 FROM public.blocks
                            WHERE organization_id = %s
                              AND is_active = TRUE
                              AND id <> %s
                              AND LOWER(BTRIM(name)) = LOWER(BTRIM(%s))
                        )
                        """,
                        [organization_id, block_id, updates["name"]],
                    )
                    if cursor.fetchone()[0]:
                        raise ValidationError({
                            "name": "بلوک دیگری با این نام در این مجموعه وجود دارد."
                        })

                if "code" in updates:
                    cursor.execute(
                        """
                        SELECT EXISTS (
                            SELECT 1 FROM public.blocks
                            WHERE organization_id = %s
                              AND is_active = TRUE
                              AND id <> %s
                              AND code IS NOT NULL
                              AND LOWER(BTRIM(code)) = LOWER(BTRIM(%s))
                        )
                        """,
                        [organization_id, block_id, updates["code"]],
                    )
                    if cursor.fetchone()[0]:
                        raise ValidationError({
                            "code": "کد دیگری با این مقدار در این مجموعه ثبت شده است."
                        })

                if "floors" in updates:
                    cursor.execute(
                        """
                        SELECT MAX(floor_number)
                        FROM public.rooms
                        WHERE block_id = %s
                        """,
                        [block_id],
                    )
                    max_room_floor = cursor.fetchone()[0]
                    if (
                        max_room_floor is not None
                        and max_room_floor > updates["floors"]
                    ):
                        raise ValidationError({
                            "floors": (
                                f"تعداد طبقات نمی‌تواند کمتر از طبقه فعلی اتاق‌ها ({max_room_floor}) باشد."
                            )
                        })

                db_updates = {}
                if "name" in updates:
                    db_updates["name"] = updates["name"].strip()
                if "code" in updates:
                    db_updates["code"] = updates["code"].strip()
                if "floors" in updates:
                    db_updates["floor_count"] = updates["floors"]
                if "description" in updates:
                    db_updates["description"] = updates["description"]

                set_parts = [f"{column} = %s" for column in db_updates]
                update_values = list(db_updates.values())
                if "accommodationRules" in updates:
                    set_parts.append("accommodation_rules = %s::jsonb")
                    update_values.append(
                        json.dumps(updates["accommodationRules"], ensure_ascii=False)
                    )
                if set_parts:
                    cursor.execute(
                        f"""
                        UPDATE public.blocks
                        SET {', '.join(set_parts)}, updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s AND organization_id = %s
                        """,
                        [*update_values, block_id, organization_id],
                    )

                return _organization_block_payload(
                    cursor,
                    organization_id=organization_id,
                    block_id=block_id,
                )
    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        diagnostic = getattr(cause, "diag", None)
        constraint_name = getattr(diagnostic, "constraint_name", None)
        if constraint_name == "uq_blocks_org_name":
            raise ValidationError({
                "name": "بلوک دیگری با این نام در این مجموعه وجود دارد."
            }) from exc
        if constraint_name == "uq_blocks_org_code_ci":
            raise ValidationError({
                "code": "کد دیگری با این مقدار در این مجموعه ثبت شده است."
            }) from exc
        raise


def delete_organization_block(*, organization_id, block_id, actor_user_id):
    """Permanently delete a block and all records owned by its rooms/beds.

    Blocks with pending reservations, ongoing/future approved stays, or active
    relocation requests cannot be removed. Historical records tied to a block
    that is otherwise deletable are removed in FK-safe order.
    """
    with transaction.atomic():
        with connection.cursor() as cursor:
            _lock_organization_admin(
                cursor,
                organization_id=organization_id,
                actor_user_id=actor_user_id,
            )
            cursor.execute(
                """
                SELECT id
                FROM public.blocks
                WHERE id = %s AND organization_id = %s
                FOR UPDATE
                """,
                [block_id, organization_id],
            )
            if cursor.fetchone() is None:
                raise NotFound("بلوک موردنظر در این مجموعه پیدا نشد.")

            # Never remove a block while a student is waiting for it, staying
            # in it, or participating in an unresolved relocation workflow.
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.bed_reservations br
                    JOIN public.beds bd ON bd.id = br.bed_id
                    JOIN public.rooms r ON r.id = bd.room_id
                    WHERE r.block_id = %s
                      AND (
                          br.status = 'PENDING'
                          OR (
                              br.status = 'APPROVED'
                              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                          )
                      )
                )
                OR EXISTS (
                    SELECT 1
                    FROM public.relocation_requests lr
                    WHERE lr.status IN ('PENDING', 'WAITING_STUDENT')
                      AND (
                          lr.current_reservation_id IN (
                              SELECT br.id
                              FROM public.bed_reservations br
                              JOIN public.beds bd ON bd.id = br.bed_id
                              JOIN public.rooms r ON r.id = bd.room_id
                              WHERE r.block_id = %s
                          )
                          OR lr.target_reservation_id IN (
                              SELECT br.id
                              FROM public.bed_reservations br
                              JOIN public.beds bd ON bd.id = br.bed_id
                              JOIN public.rooms r ON r.id = bd.room_id
                              WHERE r.block_id = %s
                          )
                          OR lr.requested_bed_id IN (
                              SELECT bd.id
                              FROM public.beds bd
                              JOIN public.rooms r ON r.id = bd.room_id
                              WHERE r.block_id = %s
                          )
                      )
                )
                """,
                [block_id, block_id, block_id, block_id],
            )
            if cursor.fetchone()[0]:
                raise ValidationError({
                    "block": (
                        "این بلوک رزرو در انتظار، اقامت جاری/آینده یا درخواست جابه‌جایی فعال دارد؛ "
                        "ابتدا آن‌ها را تعیین تکلیف کنید."
                    )
                })

            deleted_counts = {}
            room_ids_sql = "SELECT id FROM public.rooms WHERE block_id = %s"
            bed_ids_sql = """
                SELECT bd.id
                FROM public.beds bd
                JOIN public.rooms r ON r.id = bd.room_id
                WHERE r.block_id = %s
            """
            reservation_ids_sql = """
                SELECT br.id
                FROM public.bed_reservations br
                JOIN public.beds bd ON bd.id = br.bed_id
                JOIN public.rooms r ON r.id = bd.room_id
                WHERE r.block_id = %s
            """

            # Chat messages must be deleted before their conversations.
            cursor.execute(
                f"""
                DELETE FROM public.messages
                WHERE conversation_id IN (
                    SELECT rc.id
                    FROM public.room_conversations rc
                    WHERE rc.room_id IN ({room_ids_sql})
                )
                """,
                [block_id],
            )
            deleted_counts["messages"] = cursor.rowcount

            cursor.execute(
                f"""
                DELETE FROM public.room_conversations
                WHERE room_id IN ({room_ids_sql})
                """,
                [block_id],
            )
            deleted_counts["conversations"] = cursor.rowcount

            # Tasks may reference either the room or one of its reservations.
            cursor.execute(
                f"""
                DELETE FROM public.room_tasks
                WHERE room_id IN ({room_ids_sql})
                   OR assigned_to_reservation_id IN ({reservation_ids_sql})
                """,
                [block_id, block_id],
            )
            deleted_counts["tasks"] = cursor.rowcount

            cursor.execute(
                f"""
                DELETE FROM public.room_amenities
                WHERE room_id IN ({room_ids_sql})
                """,
                [block_id],
            )
            deleted_counts["roomAmenities"] = cursor.rowcount

            cursor.execute(
                f"""
                DELETE FROM public.room_reviews
                WHERE reservation_id IN ({reservation_ids_sql})
                """,
                [block_id],
            )
            deleted_counts["roomReviews"] = cursor.rowcount

            # A student review can connect one reservation in this block to
            # another reservation elsewhere, so remove the whole review pair.
            cursor.execute(
                f"""
                DELETE FROM public.student_reviews
                WHERE reviewer_reservation_id IN ({reservation_ids_sql})
                   OR reviewed_reservation_id IN ({reservation_ids_sql})
                """,
                [block_id, block_id],
            )
            deleted_counts["studentReviews"] = cursor.rowcount

            # Relocations can reference this block through either side of a
            # swap, a resulting reservation, or the requested destination bed.
            cursor.execute(
                f"""
                DELETE FROM public.relocation_requests
                WHERE current_reservation_id IN ({reservation_ids_sql})
                   OR target_reservation_id IN ({reservation_ids_sql})
                   OR resulting_reservation_id IN ({reservation_ids_sql})
                   OR resulting_target_reservation_id IN ({reservation_ids_sql})
                   OR requested_bed_id IN ({bed_ids_sql})
                """,
                [block_id, block_id, block_id, block_id, block_id],
            )
            deleted_counts["relocationRequests"] = cursor.rowcount

            cursor.execute(
                f"""
                DELETE FROM public.bed_reservations
                WHERE id IN ({reservation_ids_sql})
                """,
                [block_id],
            )
            deleted_counts["reservations"] = cursor.rowcount

            cursor.execute(
                f"""
                DELETE FROM public.beds
                WHERE room_id IN ({room_ids_sql})
                """,
                [block_id],
            )
            deleted_counts["beds"] = cursor.rowcount

            cursor.execute(
                f"""
                DELETE FROM public.rooms
                WHERE block_id = %s
                """,
                [block_id],
            )
            deleted_counts["rooms"] = cursor.rowcount

            cursor.execute(
                """
                DELETE FROM public.blocks
                WHERE id = %s AND organization_id = %s
                RETURNING id
                """,
                [block_id, organization_id],
            )
            deleted_block = cursor.fetchone()
            if deleted_block is None:
                raise NotFound("بلوک موردنظر در این مجموعه پیدا نشد.")

            deleted_counts["blocks"] = 1
            return {
                "blockId": str(block_id),
                "deleted": True,
                "deletedCounts": deleted_counts,
            }


def set_existing_block_gender(
    *, organization_id, block_id, actor_user_id, gender
):
    """Set gender once for a legacy block whose gender is still NULL."""
    gender = str(gender).strip().upper()
    if gender not in {"MALE", "FEMALE"}:
        raise ValidationError({"gender": "جنسیت باید MALE یا FEMALE باشد."})

    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT o.id
                FROM public.organizations o
                JOIN public.organization_memberships om
                    ON om.organization_id = o.id
                JOIN public.users u ON u.id = om.user_id
                WHERE o.id = %s
                  AND o.is_active = TRUE
                  AND om.user_id = %s
                  AND om.is_active = TRUE
                  AND om.membership_role = 'ADMIN'
                  AND u.role = 'ORGANIZATION_ADMIN'
                  AND u.is_active = TRUE
                FOR UPDATE OF o, om
            """, [organization_id, actor_user_id])
            if cursor.fetchone() is None:
                raise PermissionDenied("شما دسترسی مدیریت فعال این مجموعه را ندارید.")

            cursor.execute("""
                SELECT id, gender, is_active
                FROM public.blocks
                WHERE id = %s AND organization_id = %s
                FOR UPDATE
            """, [block_id, organization_id])
            block = cursor.fetchone()
            if block is None:
                raise NotFound("بلوک موردنظر در این مجموعه پیدا نشد.")

            current_gender = block[1]
            if current_gender is not None:
                if current_gender == gender:
                    return {
                        "id": block[0],
                        "gender": current_gender.lower(),
                        "already_assigned": True,
                    }
                raise ValidationError({
                    "gender": "جنسیت بلوک پس از تعیین اولیه قابل تغییر نیست."
                })

            # Existing active or future reservations must agree with the
            # one-time gender assignment. Pending requests are included.
            cursor.execute("""
                SELECT
                    EXISTS (
                        SELECT 1
                        FROM public.bed_reservations br
                        JOIN public.student_profiles sp
                            ON sp.id = br.student_profile_id
                        JOIN public.beds bd ON bd.id = br.bed_id
                        JOIN public.rooms r ON r.id = bd.room_id
                        WHERE r.block_id = %s
                          AND br.status IN ('PENDING', 'APPROVED')
                          AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                          AND (sp.gender IS NULL OR sp.gender <> %s)
                    )
                    OR EXISTS (
                        SELECT 1
                        FROM public.relocation_requests lr
                        JOIN public.bed_reservations source_reservation
                            ON source_reservation.id = lr.current_reservation_id
                        JOIN public.student_profiles requester_profile
                            ON requester_profile.id = source_reservation.student_profile_id
                        LEFT JOIN public.bed_reservations target_reservation
                            ON target_reservation.id = lr.target_reservation_id
                        LEFT JOIN public.student_profiles target_profile
                            ON target_profile.id = target_reservation.student_profile_id
                        JOIN public.beds destination_bed
                            ON destination_bed.id = lr.requested_bed_id
                        JOIN public.rooms destination_room
                            ON destination_room.id = destination_bed.room_id
                        WHERE destination_room.block_id = %s
                          AND lr.status IN ('PENDING', 'WAITING_STUDENT')
                          AND (
                              requester_profile.gender IS NULL
                              OR requester_profile.gender <> %s
                              OR (
                                  target_profile.id IS NOT NULL
                                  AND (
                                      target_profile.gender IS NULL
                                      OR target_profile.gender <> %s
                                  )
                              )
                          )
                    )
            """, [block_id, gender, block_id, gender, gender])
            if cursor.fetchone()[0]:
                raise ValidationError({
                    "gender": (
                        "با جنسیت انتخاب‌شده، رزرو فعال یا در انتظار ناسازگار وجود دارد. "
                        "ابتدا وضعیت این رزروها را بررسی کنید."
                    )
                })

            cursor.execute("""
                UPDATE public.blocks
                SET gender = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s AND organization_id = %s AND gender IS NULL
                RETURNING id, gender
            """, [gender, block_id, organization_id])
            updated = cursor.fetchone()
            if updated is None:
                raise ValidationError("جنسیت بلوک هم‌زمان توسط کاربر دیگری تعیین شده است.")

            return {
                "id": updated[0],
                "gender": updated[1].lower(),
                "already_assigned": False,
            }

def create_room(*, organization_id, block_id, actor_user_id, data):
    """Create a room and all of its beds atomically from the requested capacity."""
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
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
                      AND om.membership_role = 'ADMIN'
                      AND om.is_active = TRUE
                      AND u.role = 'ORGANIZATION_ADMIN'
                      AND u.is_active = TRUE
                    FOR UPDATE OF o, om
                    """,
                    [organization_id, actor_user_id],
                )
                if cursor.fetchone() is None:
                    raise PermissionDenied("شما دسترسی مدیریت فعال این مجموعه را ندارید.")

                cursor.execute(
                    """
                    SELECT id, is_active, gender
                    FROM public.blocks
                    WHERE id = %s AND organization_id = %s
                    FOR UPDATE
                    """,
                    [block_id, organization_id],
                )
                block = cursor.fetchone()
                if block is None:
                    raise NotFound("بلوک موردنظر در این مجموعه پیدا نشد.")
                if not block[1]:
                    raise ValidationError({"blockId": "امکان ایجاد اتاق در بلوک غیرفعال وجود ندارد."})
                if block[2] not in {"MALE", "FEMALE"}:
                    raise ValidationError({"blockId": "ابتدا باید جنسیت بلوک توسط مدیر مجموعه تعیین شود."})

                room_number = data["room_number"].strip()
                capacity = int(data["capacity"])
                facilities = data.get("facilities", [])
                area_sqm = data.get("area_sqm")
                location_label = data.get("location_label")
                balcony = bool(data.get("balcony", False))
                private_bath = bool(data.get("privateBath", False))
                requested_status = data.get("status", "available")
                is_under_maintenance = requested_status == "maintenance"

                if not 1 <= capacity <= 100:
                    raise ValidationError({"capacity": "ظرفیت اتاق باید بین ۱ تا ۱۰۰ باشد."})

                cursor.execute(
                    """
                    SELECT 1
                    FROM public.rooms
                    WHERE block_id = %s
                      AND LOWER(TRIM(room_number)) = LOWER(TRIM(%s))
                    LIMIT 1
                    """,
                    [block_id, room_number],
                )
                if cursor.fetchone():
                    raise ValidationError({"number": "این شماره اتاق قبلاً در بلوک ثبت شده است."})

                # Room capacity is derived from active bed records; no duplicate capacity column.
                cursor.execute(
                    """
                    INSERT INTO public.rooms (
                        block_id, room_number, floor_number, description,
                        area_sqm, location_label, facilities, is_under_maintenance,
                        is_active, created_by
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s, TRUE, %s)
                    RETURNING id, block_id, room_number, floor_number,
                              description, area_sqm, location_label, facilities,
                              is_under_maintenance, is_active, created_at,
                              updated_at
                    """,
                    [
                        block_id,
                        room_number,
                        data.get("floor_number"),
                        data.get("description"),
                        area_sqm,
                        location_label,
                        json.dumps(facilities, ensure_ascii=False),
                        is_under_maintenance,
                        actor_user_id,
                    ],
                )
                row = cursor.fetchone()
                room_id = row[0]

                _set_room_amenity(
                    cursor,
                    room_id=room_id,
                    amenity_code="BALCONY",
                    enabled=balcony,
                    actor_user_id=actor_user_id,
                )
                _set_room_amenity(
                    cursor,
                    room_id=room_id,
                    amenity_code="PRIVATE_BATHROOM",
                    enabled=private_bath,
                    actor_user_id=actor_user_id,
                )

                # Create one independently identified bed per capacity slot.
                cursor.execute(
                    """
                    INSERT INTO public.beds (
                        room_id, bed_number, description, is_active, created_by
                    )
                    SELECT %s, slot.number::text, NULL, TRUE, %s
                    FROM generate_series(1, %s) AS slot(number)
                    RETURNING id, room_id, bed_number, description,
                              is_active, created_by, created_at, updated_at
                    """,
                    [room_id, actor_user_id, capacity],
                )
                bed_rows = cursor.fetchall()
                beds = [
                    {
                        "id": str(bed[0]),
                        "roomId": str(bed[1]),
                        "bedNumber": bed[2],
                        "description": bed[3],
                        "isActive": bed[4],
                        "createdBy": bed[5],
                        "createdAt": bed[6],
                        "updatedAt": bed[7],
                    }
                    for bed in sorted(bed_rows, key=lambda item: int(item[2]))
                ]

                stored_facilities = row[7]
                if isinstance(stored_facilities, str):
                    stored_facilities = _normalize_amenities(stored_facilities)

                # A new room cannot be full until reservations consume its capacity.
                room_status = "maintenance" if is_under_maintenance else "available"
                return {
                    "id": str(room_id),
                    "buildingId": str(block_id),
                    "number": row[2],
                    "floor": row[3],
                    "locationLabel": row[6],
                    "side": row[6],
                    "area": float(row[5]) if row[5] is not None else None,
                    "capacity": len(beds),
                    "occupied": 0,
                    "pending": 0,
                    "balcony": balcony,
                    "privateBath": private_bath,
                    "facilities": stored_facilities or [],
                    "status": room_status,
                    "description": row[4],
                    "beds": beds,
                    "createdAt": row[10],
                    "isActive": bool(row[9]),
                }
    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        constraint_name = getattr(getattr(cause, "diag", None), "constraint_name", None)
        if constraint_name == "uq_rooms_block_number":
            raise ValidationError({"number": "این شماره اتاق قبلاً در بلوک ثبت شده است."}) from exc
        if constraint_name == "uq_beds_room_number":
            raise ValidationError({"capacity": "شماره‌گذاری تخت‌ها با داده‌های موجود تداخل دارد."}) from exc
        raise

def create_bed(
    organization_id: int,
    block_id: int,
    room_id: int,
    actor_user_id: int,
    data: dict,
) -> dict:
    bed_number = data["bed_number"]
    description = data.get("description")
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                # بررسی فعال بودن مجموعه و دسترسی مدیر محلی
                cursor.execute(
                    """
                    SELECT o.id
                    FROM organizations o
                    JOIN organization_memberships om
                        ON om.organization_id = o.id
                    JOIN users u
                        ON u.id = om.user_id
                    WHERE o.id = %s
                      AND o.is_active = TRUE
                      AND om.user_id = %s
                      AND om.membership_role = 'ADMIN'
                      AND om.is_active = TRUE
                      AND u.role = 'ORGANIZATION_ADMIN'
                      AND u.is_active = TRUE
                    FOR UPDATE OF o
                    """,
                    [organization_id, actor_user_id],
                )
                if not cursor.fetchone():
                    raise PermissionDenied(
                        "شما به این مجموعه دسترسی ندارید."
                    )
                # بررسی تعلق اتاق به بلوک و مجموعه موردنظر
                cursor.execute(
                    """
                    SELECT r.id
                    FROM rooms r
                    JOIN blocks b ON b.id = r.block_id
                    WHERE r.id = %s
                      AND r.block_id = %s
                      AND b.organization_id = %s
                      AND r.is_active = TRUE
                      AND b.is_active = TRUE
                    FOR UPDATE OF r
                    """,
                    [room_id, block_id, organization_id],
                )
                if not cursor.fetchone():
                    raise NotFound(
                        "اتاق موردنظر پیدا نشد یا غیرفعال است."
                    )
                # جلوگیری از ثبت شماره تخت تکراری در یک اتاق
                cursor.execute(
                    """
                    SELECT 1
                    FROM beds
                    WHERE room_id = %s
                      AND LOWER(BTRIM(bed_number)) =
                          LOWER(BTRIM(%s))
                    LIMIT 1
                    """,
                    [room_id, bed_number],
                )
                if cursor.fetchone():
                    raise ValidationError({
                        "bed_number": "این شماره تخت قبلاً در این اتاق ثبت شده است."
                    })
                # ایجاد تخت
                cursor.execute(
                    """
                    INSERT INTO beds (
                        room_id,
                        bed_number,
                        description,
                        is_active,
                        created_by
                    )
                    VALUES (%s, %s, %s, TRUE, %s)
                    RETURNING
                        id,
                        room_id,
                        bed_number,
                        description,
                        is_active,
                        created_by,
                        created_at,
                        updated_at
                    """,
                    [
                        room_id,
                        bed_number,
                        description,
                        actor_user_id,
                    ],
                )
                row = cursor.fetchone()
                return {
                    "id": row[0],
                    "room_id": row[1],
                    "bed_number": row[2],
                    "description": row[3],
                    "is_active": row[4],
                    "created_by": row[5],
                    "created_at": row[6],
                    "updated_at": row[7],
                }
    except IntegrityError as exc:
        if "uq_beds_room_number" in str(exc).lower():
            raise ValidationError({
                "bed_number": "این شماره تخت قبلاً در این اتاق ثبت شده است."
            }) from exc
        raise

def get_room_beds(
    *,
    organization_id,
    block_id,
    room_id,
):
    """
    Retrieve all beds belonging to a room
    within a specific organization.
    Uses raw SQL without Django ORM.
    """
    with connection.cursor() as cursor:
        # 1. Verify room ownership.
        cursor.execute(
            """
            SELECT
                r.id,
                r.block_id,
                r.room_number,
                b.name AS block_name
            FROM public.rooms r
            INNER JOIN public.blocks b
                ON b.id = r.block_id
            WHERE r.id = %s
              AND r.block_id = %s
              AND b.organization_id = %s
            """,
            [room_id, block_id, organization_id],
        )
        room_row = cursor.fetchone()
        if room_row is None:
            raise NotFound(
                "اتاق موردنظر در این مجموعه پیدا نشد."
            )
        room = {
            "id": room_row[0],
            "block_id": room_row[1],
            "room_number": room_row[2],
            "block_name": room_row[3],
        }
        # 2. Retrieve room beds.
        cursor.execute(
            """
            SELECT
                id,
                room_id,
                bed_number,
                description,
                is_active,
                created_by,
                created_at,
                updated_at
            FROM public.beds
            WHERE room_id = %s
            ORDER BY created_at DESC, id DESC
            """,
            [room_id],
        )
        rows = cursor.fetchall()
        columns = [
            column[0]
            for column in cursor.description
        ]
        beds = [
            dict(zip(columns, row))
            for row in rows
        ]
    return {
        "room": room,
        "count": len(beds),
        "beds": beds,
    }

_STUDENT_ROOM_CTE = """
WITH student_organization AS (
    SELECT
        sr.organization_id,
        sp.gender
    FROM public.student_registry sr
    JOIN public.student_profiles sp
        ON sp.user_id = sr.user_id
    JOIN public.organizations o
        ON o.id = sr.organization_id
    WHERE sr.user_id = %s
      AND sr.verification_status = 'VERIFIED'
      AND o.is_active = TRUE
      AND sp.gender IN ('MALE', 'FEMALE')
    ORDER BY sr.claimed_at DESC NULLS LAST, sr.id DESC
    LIMIT 1
),
bed_states AS (
    SELECT
        bd.id,
        bd.room_id,
        CASE active_reservation.status
            WHEN 'APPROVED' THEN 'OCCUPIED'
            WHEN 'PENDING' THEN 'PENDING'
            ELSE 'AVAILABLE'
        END AS reservation_status
    FROM public.beds bd
    LEFT JOIN LATERAL (
        SELECT br.status
        FROM public.bed_reservations br
        WHERE br.bed_id = bd.id
          AND br.status IN ('APPROVED', 'PENDING')
          AND br.start_date <= CURRENT_DATE
          AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
        ORDER BY CASE br.status WHEN 'APPROVED' THEN 1 ELSE 2 END
        LIMIT 1
    ) active_reservation ON TRUE
    WHERE bd.is_active = TRUE
),
bed_counts AS (
    SELECT
        room_id,
        COUNT(*)::INTEGER AS capacity,
        COUNT(*) FILTER (
            WHERE reservation_status = 'OCCUPIED'
        )::INTEGER AS occupied_beds,
        COUNT(*) FILTER (
            WHERE reservation_status = 'PENDING'
        )::INTEGER AS pending_beds
    FROM bed_states
    GROUP BY room_id
),
amenity_summary AS (
    SELECT
        ra.room_id,
        BOOL_OR(a.code = 'BALCONY') AS has_balcony,
        BOOL_OR(a.code = 'PRIVATE_BATHROOM') AS has_private_bathroom,
        COALESCE(
            JSONB_AGG(
                JSONB_BUILD_OBJECT(
                    'id', a.id,
                    'code', a.code,
                    'name', a.name,
                    'description', a.description
                ) ORDER BY a.name
            ),
            '[]'::JSONB
        ) AS amenities
    FROM public.room_amenities ra
    JOIN public.amenities a
        ON a.id = ra.amenity_id AND a.is_active = TRUE
    GROUP BY ra.room_id
),
room_base AS (
    SELECT
        r.id,
        r.block_id,
        b.organization_id,
        b.name AS building,
        b.gender AS block_gender,
        r.room_number,
        r.floor_number,
        r.description,
        r.area_sqm,
        r.location_label,
        COALESCE(r.facilities, '[]'::jsonb) AS facilities,
        COALESCE(b.accommodation_rules, '[]'::jsonb) AS accommodation_rules,
        o.name AS organization_name,
        o.address AS organization_address,
        r.is_under_maintenance,
        COALESCE(bc.capacity, 0)::INTEGER AS capacity,
        COALESCE(bc.occupied_beds, 0)::INTEGER AS occupied_beds,
        COALESCE(bc.pending_beds, 0)::INTEGER AS pending_beds,
        COALESCE(am.has_balcony, FALSE) AS has_balcony,
        COALESCE(am.has_private_bathroom, FALSE) AS has_private_bathroom,
        COALESCE(am.amenities, '[]'::JSONB) AS amenities,
        r.created_at,
        r.updated_at
    FROM public.rooms r
    JOIN public.blocks b ON b.id = r.block_id
    JOIN public.organizations o ON o.id = b.organization_id
    JOIN student_organization so
        ON so.organization_id = b.organization_id
       AND so.gender = b.gender
    LEFT JOIN bed_counts bc ON bc.room_id = r.id
    LEFT JOIN amenity_summary am ON am.room_id = r.id
    WHERE r.is_active = TRUE
      AND b.is_active = TRUE
      AND r.is_under_maintenance = FALSE
),
room_data AS (
    SELECT
        *,
        GREATEST(capacity - occupied_beds - pending_beds, 0)::INTEGER
            AS available_beds,
        CASE
            WHEN capacity = 0 THEN 'unavailable'
            WHEN occupied_beds = 0 AND pending_beds = 0 THEN 'available'
            WHEN capacity - occupied_beds - pending_beds <= 0 THEN 'full'
            ELSE 'partial'
        END AS availability_status
    FROM room_base
)
"""


def _require_student_gender(cursor, *, user_id):
    """Fail closed when the student's manager-assigned gender is missing/invalid."""
    cursor.execute(
        """
        SELECT sp.gender
        FROM public.student_profiles sp
        JOIN public.users u ON u.id = sp.user_id
        JOIN LATERAL (
            SELECT sr.organization_id
            FROM public.student_registry sr
            JOIN public.organizations o
                ON o.id = sr.organization_id AND o.is_active = TRUE
            WHERE sr.user_id = u.id
              AND sr.verification_status = 'VERIFIED'
            ORDER BY sr.claimed_at DESC NULLS LAST, sr.id DESC
            LIMIT 1
        ) verified_registry ON TRUE
        WHERE sp.user_id = %s
          AND u.role = 'STUDENT'
          AND u.is_active = TRUE
        LIMIT 1
        """,
        [user_id],
    )
    row = cursor.fetchone()
    if row is None:
        raise PermissionDenied("حساب دانشجویی تأییدشده‌ای برای شما پیدا نشد.")
    gender = (row[0] or "").upper()
    if gender not in {"MALE", "FEMALE"}:
        raise ValidationError({
            "gender": "جنسیت حساب شما توسط مدیر مجموعه تعیین نشده است. با مدیر مجموعه تماس بگیرید."
        })
    return gender


def _student_room_filters_sql():
    return """
        WHERE capacity > 0
          AND (
              %s IS NULL
              OR LOWER(building) = LOWER(%s)
          )
          AND (
              %s IS NULL
              OR floor_number = %s
          )
          AND (
              %s IS NULL
              OR capacity = %s
          )
          AND (
              %s = 'all'
              OR availability_status = %s
          )
          AND (
              %s IS NULL
              OR has_balcony = %s
          )
          AND (
              %s IS NULL
              OR has_private_bathroom = %s
          )
          AND (
              %s IS NULL
              OR building ILIKE %s
              OR room_number ILIKE %s
          )
    """

def get_student_rooms(
    *,
    user_id,
    filters,
    page=1,
    page_size=12,
):
    """
    Retrieve rooms belonging to the authenticated student's
    active organization using raw SQL.
    """
    if page < 1:
        raise ValueError("Page must be greater than zero.")
    if not 1 <= page_size <= 50:
        raise ValueError(
            "Page size must be between 1 and 50."
        )
    search = filters.get("search")
    search_pattern = (
        f"%{search}%"
        if search
        else None
    )
    building = filters.get("building") or None
    floor = filters.get("floor")
    capacity = filters.get("capacity")
    room_status = filters.get("status", "all")
    balcony = filters.get("balcony")
    private_bath = filters.get("private_bath")
    filter_params = [
        building,
        building,
        floor,
        floor,
        capacity,
        capacity,
        room_status,
        room_status,
        balcony,
        balcony,
        private_bath,
        private_bath,
        search_pattern,
        search_pattern,
        search_pattern,
    ]
    sort_options = {
        "newest": "id DESC",
        "floor": """
            floor_number ASC NULLS LAST,
            building ASC,
            room_number ASC
        """,
        "capacity": """
            capacity ASC,
            building ASC,
            room_number ASC
        """,
    }
    sort_by = filters.get("sort_by", "newest")
    order_by = sort_options.get(
        sort_by,
        sort_options["newest"],
    )
    offset = (page - 1) * page_size
    where_sql = _student_room_filters_sql()
    with connection.cursor() as cursor:
        _require_student_gender(cursor, user_id=user_id)
        # Count matching rooms.
        cursor.execute(
            _STUDENT_ROOM_CTE
            + """
            SELECT COUNT(*)
            FROM room_data
            """
            + where_sql,
            [user_id, *filter_params],
        )
        total_count = cursor.fetchone()[0]
        # Retrieve paginated rooms.
        cursor.execute(
            _STUDENT_ROOM_CTE
            + """
            SELECT *
            FROM room_data
            """
            + where_sql
            + f"""
            ORDER BY {order_by}
            LIMIT %s
            OFFSET %s
            """,
            [
                user_id,
                *filter_params,
                page_size,
                offset,
            ],
        )
        columns = [
            column[0]
            for column in cursor.description
        ]
        rooms = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]
        # Ensure amenities are returned as a native JSON array.
        for room in rooms:
            room["amenities"] = _normalize_amenities(
                room.get("amenities")
            )
            room["accommodation_rules"] = _normalize_amenities(
                room.get("accommodation_rules")
            )
            room["facilities"] = _normalize_amenities(
                room.get("facilities")
            )
            room["roomNumber"] = room.get("room_number")
            room["locationLabel"] = room.get("location_label")
            room["side"] = room.get("location_label")
            room["accommodationRules"] = room["accommodation_rules"]
            room["floor"] = room.get("floor_number")
            room["occupied"] = room.get("occupied_beds", 0)
            room["pending"] = room.get("pending_beds", 0)
            room["area"] = (
                float(room["area_sqm"])
                if room.get("area_sqm") is not None
                else None
            )
            room["balcony"] = bool(room.get("has_balcony"))
            room["privateBath"] = bool(
                room.get("has_private_bathroom")
            )
            room["status"] = room.get("availability_status")

    _attach_ai_matching_to_rooms(user_id=user_id, rooms=rooms)

    total_pages = (
        (total_count + page_size - 1) // page_size
    )
    return {
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": (
            page + 1
            if page < total_pages
            else None
        ),
        "previous_page": (
            page - 1
            if page > 1
            else None
        ),
        "rooms": rooms,
    }

def _json_array(value):
    """Normalize a JSON/JSONB array returned by PostgreSQL."""
    return _normalize_amenities(value)


def _room_review_data(cursor, *, room_id):
    """Return published room-review statistics and a short recent-review feed."""
    cursor.execute(
        """
        SELECT
            COUNT(*)::INTEGER,
            COALESCE(ROUND(AVG(review.rating)::NUMERIC, 1), 0)::FLOAT8,
            COUNT(*) FILTER (WHERE review.rating = 1)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 2)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 3)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 4)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 5)::INTEGER
        FROM public.room_reviews review
        JOIN public.bed_reservations reservation
            ON reservation.id = review.reservation_id
        JOIN public.beds bed
            ON bed.id = reservation.bed_id
        WHERE bed.room_id = %s
          AND review.status = 'PUBLISHED'
        """,
        [room_id],
    )
    total, average, one, two, three, four, five = cursor.fetchone()

    cursor.execute(
        """
        SELECT
            review.id,
            review.rating,
            review.comment,
            review.created_at,
            author.id AS author_id,
            author.first_name,
            author.last_name,
            author_profile.profile_image
        FROM public.room_reviews review
        JOIN public.bed_reservations reservation
            ON reservation.id = review.reservation_id
        JOIN public.student_profiles author_profile
            ON author_profile.id = reservation.student_profile_id
        JOIN public.users author
            ON author.id = author_profile.user_id
        JOIN public.beds bed
            ON bed.id = reservation.bed_id
        WHERE bed.room_id = %s
          AND review.status = 'PUBLISHED'
        ORDER BY review.created_at DESC, review.id DESC
        LIMIT 5
        """,
        [room_id],
    )
    reviews = []
    for row in cursor.fetchall():
        reviews.append({
            "id": int(row[0]),
            "rating": float(row[1] or 0),
            "comment": row[2] or "",
            "createdAt": row[3],
            "author": {
                "id": int(row[4]),
                "fullName": " ".join(part for part in (row[5], row[6]) if part),
                "avatarUrl": row[7],
            },
        })

    stats = {
        "totalReviews": int(total or 0),
        "averageRating": float(average or 0),
        "ratingDistribution": {
            "1": int(one or 0),
            "2": int(two or 0),
            "3": int(three or 0),
            "4": int(four or 0),
            "5": int(five or 0),
        },
    }
    return stats, reviews


def _roommate_review_data(cursor, *, profile_ids, organization_id, gender):
    """Fetch published reviews received by a room's current occupants."""
    stats_by_profile = {
        int(profile_id): {
            "averageRating": 0.0,
            "totalReviews": 0,
            "ratingDistribution": {str(i): 0 for i in range(1, 6)},
        }
        for profile_id in profile_ids
    }
    reviews_by_profile = {int(profile_id): [] for profile_id in profile_ids}
    if not profile_ids:
        return stats_by_profile, reviews_by_profile

    base_from = """
        FROM public.student_reviews review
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
        WHERE review.status = 'PUBLISHED'
          AND target_profile.id = ANY(%s::BIGINT[])
          AND target_block.organization_id = %s
          AND author_block.organization_id = %s
          AND target_block.gender = %s
          AND author_block.gender = %s
          AND UPPER(target_profile.gender) = %s
          AND UPPER(author_profile.gender) = %s
    """
    params = [
        profile_ids,
        organization_id,
        organization_id,
        gender,
        gender,
        gender,
        gender,
    ]

    cursor.execute(
        """
        SELECT
            target_profile.id,
            COUNT(review.id)::INTEGER,
            COALESCE(ROUND(AVG(review.rating)::NUMERIC, 1), 0)::FLOAT8,
            COUNT(*) FILTER (WHERE review.rating = 1)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 2)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 3)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 4)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 5)::INTEGER
        """ + base_from + " GROUP BY target_profile.id",
        params,
    )
    for row in cursor.fetchall():
        profile_id = int(row[0])
        stats_by_profile[profile_id] = {
            "totalReviews": int(row[1] or 0),
            "averageRating": float(row[2] or 0),
            "ratingDistribution": {
                str(i): int(row[i + 2] or 0) for i in range(1, 6)
            },
        }

    cursor.execute(
        """
        WITH ranked_reviews AS (
            SELECT
                target_profile.id AS target_profile_id,
                review.id,
                review.rating,
                review.comment,
                review.created_at,
                author.id AS author_id,
                author.first_name AS author_first_name,
                author.last_name AS author_last_name,
                author_profile.profile_image AS author_avatar,
                author_room.room_number AS author_room_number,
                author_room.floor_number AS author_floor,
                author_block.name AS author_building,
                target_room.id AS target_room_id,
                author_room.id AS author_room_id,
                target_room.floor_number AS target_floor,
                author_room.floor_number AS author_floor_number,
                target_block.id AS target_block_id,
                author_block.id AS author_block_id,
                author_reservation.end_date AS author_end_date,
                target_reservation.end_date AS target_end_date,
                ROW_NUMBER() OVER (
                    PARTITION BY target_profile.id
                    ORDER BY review.created_at DESC, review.id DESC
                ) AS review_rank
        """ + base_from + """
        )
        SELECT
            target_profile_id, id, rating, comment, created_at,
            author_id, author_first_name, author_last_name, author_avatar,
            author_room_number, author_floor, author_building,
            CASE
                WHEN author_room_id = target_room_id AND (
                    (author_end_date IS NOT NULL AND author_end_date <= CURRENT_DATE)
                    OR (target_end_date IS NOT NULL AND target_end_date <= CURRENT_DATE)
                ) THEN 'FORMER_ROOMMATE'
                WHEN author_room_id = target_room_id THEN 'ROOMMATE'
                WHEN author_block_id = target_block_id
                     AND author_floor_number IS NOT DISTINCT FROM target_floor
                    THEN 'FLOOR_MATE'
                ELSE 'OTHER_RESIDENT'
            END AS relationship_type
        FROM ranked_reviews
        WHERE review_rank <= 3
        ORDER BY target_profile_id, created_at DESC, id DESC
        """,
        params,
    )
    for row in cursor.fetchall():
        profile_id = int(row[0])
        relation = row[12]
        if relation == "FLOOR_MATE":
            title = "هم‌طبقه‌ای"
        elif relation == "FORMER_ROOMMATE":
            title = "هم‌اتاقی سابق"
        elif relation == "OTHER_RESIDENT":
            title = "ساکن دیگر خوابگاه"
        else:
            title = "هم‌اتاقی"
        reviews_by_profile.setdefault(profile_id, []).append({
            "id": int(row[1]),
            "rating": int(row[2] or 0),
            "comment": row[3] or "",
            "createdAt": row[4],
            "author": {
                "id": int(row[5]),
                "fullName": " ".join(
                    part for part in (row[6], row[7]) if part
                ),
                "avatarUrl": row[8],
            },
            "context": {
                "type": relation.lower().replace("_", "-"),
                "title": title,
                "description": " · ".join(
                    part for part in (
                        f"اتاق {row[9]}" if row[9] else None,
                        f"طبقه {row[10]}" if row[10] is not None else None,
                        row[11],
                    ) if part
                ),
            },
        })

    return stats_by_profile, reviews_by_profile


def get_student_room_detail(
    *,
    user_id,
    room_id,
):
    """Return a complete, student-visible room detail payload."""
    with connection.cursor() as cursor:
        student_gender = _require_student_gender(cursor, user_id=user_id)
        # Room must remain inside the authenticated student's organization and
        # gender-compatible block. The shared CTE also excludes inactive and
        # maintenance rooms.
        cursor.execute(
            _STUDENT_ROOM_CTE + """
            SELECT *
            FROM room_data
            WHERE id = %s
            """,
            [user_id, room_id],
        )
        row = cursor.fetchone()
        if row is None:
            raise NotFound("اتاق موردنظر در مجموعه شما پیدا نشد.")
        columns = [column[0] for column in cursor.description]
        room = dict(zip(columns, row))
        room["amenities"] = _normalize_amenities(room.get("amenities"))
        room["facilities"] = _normalize_amenities(room.get("facilities"))
        room["accommodation_rules"] = _json_array(
            room.get("accommodation_rules")
        )
        room["roomNumber"] = room.get("room_number")
        room["buildingName"] = room.get("building")
        room["buildingId"] = room.get("block_id")
        room["organizationId"] = room.get("organization_id")
        room["floor"] = room.get("floor_number")
        room["floorNumber"] = room.get("floor_number")
        room["locationLabel"] = room.get("location_label")
        room["side"] = room.get("location_label")
        room["campus"] = room.get("organization_name")
        room["organizationAddress"] = room.get("organization_address")
        room["gender"] = (room.get("block_gender") or "").lower() or None
        room["genderLabel"] = (
            "ویژه دانشجویان پسر"
            if room["gender"] == "male"
            else "ویژه دانشجویان دختر"
            if room["gender"] == "female"
            else None
        )
        room["occupied"] = int(room.get("occupied_beds") or 0)
        room["pending"] = int(room.get("pending_beds") or 0)
        room["available"] = int(room.get("available_beds") or 0)
        room["capacity"] = int(room.get("capacity") or 0)
        room["updatedAt"] = room.get("updated_at")
        room["createdAt"] = room.get("created_at")
        room["area"] = (
            float(room["area_sqm"])
            if room.get("area_sqm") is not None
            else None
        )
        room["balcony"] = bool(room.get("has_balcony"))
        room["privateBath"] = bool(room.get("has_private_bathroom"))
        room["status"] = room.get("availability_status")
        room["rules"] = room["accommodation_rules"]
        room["accommodationRules"] = room["accommodation_rules"]
        room["description"] = room.get("description")

        # Current approved residents and their academic/lifestyle profiles.
        cursor.execute(
            """
            SELECT DISTINCT ON (sp.id)
                u.id AS user_id,
                sp.id AS student_profile_id,
                u.first_name,
                u.last_name,
                registry.student_number,
                sp.major,
                sp.degree,
                sp.entry_year,
                sp.description,
                sp.profile_image,
                bd.id AS bed_id,
                bd.bed_number,
                br.id AS reservation_id,
                br.start_date,
                br.end_date,
                lp.sleep_schedule,
                lp.cleanliness_sensitivity,
                lp.noise_tolerance,
                lp.study_habits,
                lp.social_level,
                lp.guest_policy,
                lp.smoking_habit,
                lp.sensitivities,
                lp.interests
            FROM public.bed_reservations br
            JOIN public.beds bd
                ON bd.id = br.bed_id AND bd.is_active = TRUE
            JOIN public.student_profiles sp
                ON sp.id = br.student_profile_id
            JOIN public.users u
                ON u.id = sp.user_id
               AND u.role = 'STUDENT'
               AND u.is_active = TRUE
            JOIN public.rooms resident_room
                ON resident_room.id = bd.room_id
            JOIN public.blocks b
                ON b.id = resident_room.block_id
               AND b.organization_id = %s
            JOIN LATERAL (
                SELECT sr.student_number
                FROM public.student_registry sr
                WHERE sr.user_id = u.id
                  AND sr.organization_id = b.organization_id
                  AND sr.verification_status = 'VERIFIED'
                  AND sr.claimed_at IS NOT NULL
                ORDER BY sr.claimed_at DESC, sr.id DESC
                LIMIT 1
            ) registry ON TRUE
            LEFT JOIN public.lifestyle_profiles lp
                ON lp.student_profile_id = sp.id
            WHERE bd.room_id = %s
              AND br.status = 'APPROVED'
              AND br.start_date <= CURRENT_DATE
              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
              AND UPPER(sp.gender) = %s
            ORDER BY sp.id, bd.bed_number, br.id DESC
            """,
            [room.get("organization_id"), room_id, student_gender],
        )
        roommate_columns = [column[0] for column in cursor.description]
        raw_roommates = [
            dict(zip(roommate_columns, roommate_row))
            for roommate_row in cursor.fetchall()
        ]

        # Review summaries and the latest three published reviews per resident.
        profile_ids = [int(item["student_profile_id"]) for item in raw_roommates]
        roommate_review_stats, roommate_reviews = _roommate_review_data(
            cursor,
            profile_ids=profile_ids,
            organization_id=room.get("organization_id"),
            gender=student_gender,
        )

        # The AI cache maps scores to internal profile IDs saved by Django.
        # Older cache entries without that internal map deliberately return no
        # per-person score; do not guess by matching sorted percentages.
        ai_matching_by_room = _get_student_ai_matching_index(
            user_id=user_id,
            organization_id=room.get("organization_id"),
        )
        ai_room_data = ai_matching_by_room.get(int(room["id"]), {})
        ai_roommate_map = ai_room_data.get(
            "roommateMatchesByProfileId", {}
        )

        roommates = []
        roommate_by_bed_id = {}
        for item in raw_roommates:
            profile_id = int(item["student_profile_id"])
            match = ai_roommate_map.get(profile_id) or ai_roommate_map.get(
                str(profile_id)
            )
            roommate = {
                "id": int(item["user_id"]),
                "firstName": item.get("first_name"),
                "lastName": item.get("last_name"),
                "fullName": " ".join(
                    part for part in (
                        item.get("first_name"), item.get("last_name")
                    ) if part
                ),
                "studentNumber": item.get("student_number"),
                "major": item.get("major"),
                "degree": item.get("degree"),
                "entryYear": item.get("entry_year"),
                "description": item.get("description"),
                "profileImage": item.get("profile_image"),
                "bed": {
                    "id": int(item["bed_id"]),
                    "number": item.get("bed_number"),
                    "label": f"تخت {item.get('bed_number') or ''}".strip(),
                },
                "reservation": {
                    "id": int(item["reservation_id"]),
                    "startDate": item.get("start_date"),
                    "endDate": item.get("end_date"),
                },
                "lifestyle": {
                    "sleepSchedule": item.get("sleep_schedule"),
                    "cleanlinessSensitivity": item.get("cleanliness_sensitivity"),
                    "noiseTolerance": item.get("noise_tolerance"),
                    "studyHabits": item.get("study_habits"),
                    "socialLevel": item.get("social_level"),
                    "guestPolicy": item.get("guest_policy"),
                    "smokingHabit": item.get("smoking_habit"),
                    "sensitivities": _json_array(item.get("sensitivities")),
                    "interests": _json_array(item.get("interests")),
                },
                "compatibilityPercent": (
                    int(match["compatibilityPercent"])
                    if match and match.get("compatibilityPercent") is not None
                    else None
                ),
                "compatibilityReason": match.get("reason") if match else None,
                "reviewStats": roommate_review_stats.get(profile_id),
                "reviews": roommate_reviews.get(profile_id, []),
            }
            roommates.append(roommate)
            roommate_by_bed_id[int(item["bed_id"])] = roommate

        # Active beds and reservation state. Only approved occupants expose a
        # student profile; pending reservations remain anonymous to other users.
        cursor.execute(
            """
            SELECT
                bd.id,
                bd.room_id,
                bd.bed_number,
                bd.description,
                CASE active_reservation.status
                    WHEN 'APPROVED' THEN 'occupied'
                    WHEN 'PENDING' THEN 'pending'
                    ELSE 'available'
                END AS status
            FROM public.beds bd
            LEFT JOIN LATERAL (
                SELECT br.status
                FROM public.bed_reservations br
                WHERE br.bed_id = bd.id
                  AND br.status IN ('APPROVED', 'PENDING')
                  AND br.start_date <= CURRENT_DATE
                  AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                ORDER BY CASE br.status WHEN 'APPROVED' THEN 1 ELSE 2 END
                LIMIT 1
            ) active_reservation ON TRUE
            WHERE bd.room_id = %s
              AND bd.is_active = TRUE
            ORDER BY
                CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN 0 ELSE 1 END,
                CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN bd.bed_number::BIGINT END,
                bd.bed_number,
                bd.id
            """,
            [room_id],
        )
        bed_columns = [column[0] for column in cursor.description]
        beds = []
        for bed_row in cursor.fetchall():
            bed = dict(zip(bed_columns, bed_row))
            bed["id"] = int(bed["id"])
            bed["roomId"] = int(bed["room_id"])
            bed["bedNumber"] = bed.get("bed_number")
            bed["label"] = (
                "در حال بررسی" if bed["status"] == "pending"
                else "اشغال‌شده" if bed["status"] == "occupied"
                else "آزاد"
            )
            resident = roommate_by_bed_id.get(bed["id"])
            bed["student"] = (
                {
                    "id": resident["id"],
                    "fullName": resident["fullName"],
                    "firstName": resident["firstName"],
                    "lastName": resident["lastName"],
                    "major": resident["major"],
                    "degree": resident["degree"],
                    "profileImage": resident["profileImage"],
                    "compatibilityPercent": resident["compatibilityPercent"],
                }
                if bed["status"] == "occupied" and resident
                else None
            )
            bed["name"] = resident["fullName"] if resident else ""
            bed["major"] = resident["major"] if resident else (bed.get("description") or "")
            bed["photo"] = resident["profileImage"] if resident else None
            beds.append(bed)

        review_stats, room_reviews = _room_review_data(
            cursor, room_id=room_id
        )

    room["rating"] = review_stats["averageRating"]
    room["review_count"] = review_stats["totalReviews"]
    room["reviewCount"] = review_stats["totalReviews"]
    room["reviewStats"] = review_stats
    room["reviews"] = room_reviews
    room["roommates"] = roommates
    room["beds"] = beds
    room["aiMatching"] = _serialize_ai_matching_for_room(
        room.get("id"), ai_matching_by_room
    )

    return {
        "room": room,
        "beds": beds,
        "roommates": roommates,
        "reviewStats": review_stats,
        "reviews": room_reviews,
    }


# ---------------------------------------------------------------------------
# Organization administrator room management (edit, list, soft-delete)
# ---------------------------------------------------------------------------

def _lock_organization_admin(cursor, *, organization_id, actor_user_id):
    """Verify and lock the active organization and administrator membership."""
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
        [organization_id, actor_user_id],
    )
    if cursor.fetchone() is None:
        raise PermissionDenied("شما دسترسی مدیریت فعال این مجموعه را ندارید.")


def _organization_room_payload(cursor, *, organization_id, block_id, room_id):
    """Build the same camelCase room representation used by room creation."""
    cursor.execute(
        """
        SELECT
            r.id,
            r.block_id,
            r.room_number,
            r.floor_number,
            r.description,
            r.area_sqm,
            r.location_label,
            EXISTS (
                SELECT 1
                FROM public.room_amenities ra
                JOIN public.amenities a ON a.id = ra.amenity_id
                WHERE ra.room_id = r.id
                  AND a.code = 'BALCONY'
                  AND a.is_active = TRUE
            ) AS balcony,
            EXISTS (
                SELECT 1
                FROM public.room_amenities ra
                JOIN public.amenities a ON a.id = ra.amenity_id
                WHERE ra.room_id = r.id
                  AND a.code = 'PRIVATE_BATHROOM'
                  AND a.is_active = TRUE
            ) AS private_bath,
            COALESCE(r.facilities, '[]'::jsonb) AS facilities,
            r.is_under_maintenance,
            r.is_active,
            r.created_at,
            (
                SELECT COUNT(*)
                FROM public.beds bd
                WHERE bd.room_id = r.id AND bd.is_active = TRUE
            )::INTEGER AS capacity,
            (
                SELECT COUNT(*)
                FROM public.beds bd
                WHERE bd.room_id = r.id
                  AND bd.is_active = TRUE
                  AND EXISTS (
                      SELECT 1
                      FROM public.bed_reservations br
                      WHERE br.bed_id = bd.id
                        AND br.status = 'APPROVED'
                        AND br.start_date <= CURRENT_DATE
                        AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                  )
            )::INTEGER AS occupied,
            (
                SELECT COUNT(*)
                FROM public.beds bd
                WHERE bd.room_id = r.id
                  AND bd.is_active = TRUE
                  AND EXISTS (
                      SELECT 1
                      FROM public.bed_reservations br
                      WHERE br.bed_id = bd.id
                        AND br.status = 'PENDING'
                        AND br.start_date <= CURRENT_DATE
                        AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                  )
            )::INTEGER AS pending
        FROM public.rooms r
        JOIN public.blocks b ON b.id = r.block_id
        WHERE r.id = %s
          AND r.block_id = %s
          AND b.organization_id = %s
        """,
        [room_id, block_id, organization_id],
    )
    row = cursor.fetchone()
    if row is None:
        raise NotFound("اتاق موردنظر در این مجموعه پیدا نشد.")

    columns = [column[0] for column in cursor.description]
    room = dict(zip(columns, row))
    facilities = _normalize_amenities(room.get("facilities"))

    cursor.execute(
        """
        SELECT
            bd.id,
            bd.room_id,
            bd.bed_number,
            bd.description,
            bd.is_active,
            bd.created_by,
            bd.created_at,
            bd.updated_at
        FROM public.beds bd
        WHERE bd.room_id = %s
          AND bd.is_active = TRUE
        ORDER BY
            CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN 0 ELSE 1 END,
            CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN bd.bed_number::BIGINT END,
            bd.bed_number,
            bd.id
        """,
        [room_id],
    )
    beds = []
    for bed in cursor.fetchall():
        beds.append({
            "id": str(bed[0]),
            "roomId": str(bed[1]),
            "bedNumber": bed[2],
            "description": bed[3],
            "isActive": bed[4],
            "createdBy": bed[5],
            "createdAt": bed[6],
            "updatedAt": bed[7],
        })

    # cursor rows are converted to a dictionary above, so access every
    # selected field by its SQL alias rather than positional indexes.
    capacity = int(room["capacity"] or 0)
    occupied = int(room["occupied"] or 0)
    pending = int(room["pending"] or 0)

    if not room["is_active"]:
        status = "inactive"
    elif room["is_under_maintenance"]:
        status = "maintenance"
    elif capacity > 0 and occupied + pending >= capacity:
        status = "full"
    elif capacity > 0:
        status = "available"
    else:
        status = "unavailable"

    return {
        "id": str(room["id"]),
        "buildingId": str(room["block_id"]),
        "number": room["room_number"],
        "floor": room["floor_number"],
        "capacity": capacity,
        "occupied": occupied,
        "pending": pending,
        "locationLabel": room.get("location_label"),
        "side": room.get("location_label"),
        "area": (
            float(room["area_sqm"])
            if room.get("area_sqm") is not None
            else None
        ),
        "balcony": bool(room.get("balcony")),
        "privateBath": bool(room.get("private_bath")),
        "facilities": facilities,
        "status": status,
        "description": room["description"],
        "beds": beds,
        "createdAt": room["created_at"],
        "isActive": room["is_active"],
    }


def get_organization_block_rooms(*, organization_id, block_id, actor_user_id):
    """List active rooms in one block for its organization administrator."""
    with transaction.atomic():
        with connection.cursor() as cursor:
            _lock_organization_admin(
                cursor,
                organization_id=organization_id,
                actor_user_id=actor_user_id,
            )
            cursor.execute(
                """
                SELECT id
                FROM public.blocks
                WHERE id = %s
                  AND organization_id = %s
                  AND is_active = TRUE
                FOR UPDATE
                """,
                [block_id, organization_id],
            )
            if cursor.fetchone() is None:
                raise NotFound("بلوک موردنظر در این مجموعه پیدا نشد.")

            cursor.execute(
                """
                SELECT id
                FROM public.rooms
                WHERE block_id = %s AND is_active = TRUE
                ORDER BY floor_number NULLS LAST, room_number, id
                """,
                [block_id],
            )
            room_ids = [row[0] for row in cursor.fetchall()]
            rooms = [
                _organization_room_payload(
                    cursor,
                    organization_id=organization_id,
                    block_id=block_id,
                    room_id=room_id,
                )
                for room_id in room_ids
            ]
            return {"count": len(rooms), "rooms": rooms}


def get_organization_room_detail(
    *, organization_id, block_id, room_id, actor_user_id
):
    """Retrieve a room and its active beds for its organization administrator."""
    with transaction.atomic():
        with connection.cursor() as cursor:
            _lock_organization_admin(
                cursor,
                organization_id=organization_id,
                actor_user_id=actor_user_id,
            )
            cursor.execute(
                """
                SELECT r.id
                FROM public.rooms r
                JOIN public.blocks b ON b.id = r.block_id
                WHERE r.id = %s
                  AND r.block_id = %s
                  AND b.organization_id = %s
                  AND r.is_active = TRUE
                """,
                [room_id, block_id, organization_id],
            )
            if cursor.fetchone() is None:
                raise NotFound("اتاق موردنظر پیدا نشد یا غیرفعال است.")
            return _organization_room_payload(
                cursor,
                organization_id=organization_id,
                block_id=block_id,
                room_id=room_id,
            )


def update_organization_room(
    *, organization_id, block_id, room_id, actor_user_id, data
):
    """Update room fields and safely reconcile active bed capacity."""
    if not data:
        raise ValidationError("حداقل یک فیلد برای ویرایش ارسال کنید.")

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                _lock_organization_admin(
                    cursor,
                    organization_id=organization_id,
                    actor_user_id=actor_user_id,
                )

                cursor.execute(
                    """
                    SELECT r.id, r.block_id, r.room_number, r.is_active,
                           b.is_active
                    FROM public.rooms r
                    JOIN public.blocks b ON b.id = r.block_id
                    WHERE r.id = %s
                      AND r.block_id = %s
                      AND b.organization_id = %s
                    FOR UPDATE OF r, b
                    """,
                    [room_id, block_id, organization_id],
                )
                room_row = cursor.fetchone()
                if room_row is None:
                    raise NotFound("اتاق موردنظر در این مجموعه پیدا نشد.")
                if not room_row[3] or not room_row[4]:
                    raise ValidationError("اتاق یا بلوک غیرفعال است و امکان ویرایش وجود ندارد.")

                # Lock every bed row before changing the room's capacity.
                cursor.execute(
                    """
                    SELECT id, bed_number, is_active
                    FROM public.beds
                    WHERE room_id = %s
                    ORDER BY id
                    FOR UPDATE
                    """,
                    [room_id],
                )
                all_beds = cursor.fetchall()
                active_beds = [row for row in all_beds if row[2]]
                current_capacity = len(active_beds)
                requested_capacity = data.get("capacity", current_capacity)

                if requested_capacity < current_capacity:
                    reduce_by = current_capacity - requested_capacity
                    cursor.execute(
                        """
                        SELECT bd.id
                        FROM public.beds bd
                        WHERE bd.room_id = %s
                          AND bd.is_active = TRUE
                          AND NOT EXISTS (
                              SELECT 1
                              FROM public.bed_reservations br
                              WHERE br.bed_id = bd.id
                          )
                          AND NOT EXISTS (
                              SELECT 1
                              FROM public.relocation_requests lr
                              WHERE lr.requested_bed_id = bd.id
                                AND lr.status IN ('PENDING', 'WAITING_STUDENT')
                          )
                        ORDER BY
                            CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN 0 ELSE 1 END DESC,
                            CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN bd.bed_number::BIGINT END DESC NULLS LAST,
                            bd.bed_number DESC,
                            bd.id DESC
                        LIMIT %s
                        FOR UPDATE OF bd
                        """,
                        [room_id, reduce_by],
                    )
                    removable_ids = [row[0] for row in cursor.fetchall()]
                    if len(removable_ids) < reduce_by:
                        raise ValidationError({
                            "capacity": (
                                "کاهش ظرفیت ممکن نیست؛ به تعداد لازم تختِ فعال و بدون سابقه رزرو وجود ندارد. "
                                "برای حفظ تاریخچه، تخت‌های دارای هرگونه سابقه رزرو غیرفعال نمی‌شوند."
                            ),
                            "currentCapacity": current_capacity,
                            "requestedCapacity": requested_capacity,
                            "reducibleBeds": len(removable_ids),
                        })

                    cursor.execute(
                        """
                        UPDATE public.beds
                        SET is_active = FALSE,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE room_id = %s
                          AND id = ANY(%s::BIGINT[])
                        """,
                        [room_id, removable_ids],
                    )

                elif requested_capacity > current_capacity:
                    increase_by = requested_capacity - current_capacity
                    cursor.execute(
                        """
                        SELECT id, bed_number
                        FROM public.beds bd
                        WHERE bd.room_id = %s
                          AND bd.is_active = FALSE
                          AND NOT EXISTS (
                              SELECT 1
                              FROM public.bed_reservations br
                              WHERE br.bed_id = bd.id
                          )
                          AND NOT EXISTS (
                              SELECT 1
                              FROM public.relocation_requests lr
                              WHERE lr.requested_bed_id = bd.id
                                AND lr.status IN ('PENDING', 'WAITING_STUDENT')
                          )
                        ORDER BY
                            CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN 0 ELSE 1 END,
                            CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN bd.bed_number::BIGINT END,
                            bd.bed_number,
                            bd.id
                        LIMIT %s
                        FOR UPDATE OF bd
                        """,
                        [room_id, increase_by],
                    )
                    reusable_beds = cursor.fetchall()
                    reactivated_ids = [row[0] for row in reusable_beds]
                    if reactivated_ids:
                        cursor.execute(
                            """
                            UPDATE public.beds
                            SET is_active = TRUE,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE room_id = %s
                              AND id = ANY(%s::BIGINT[])
                            """,
                            [room_id, reactivated_ids],
                        )
                    remaining = increase_by - len(reactivated_ids)

                    if remaining > 0:
                        existing_numbers = {
                            str(row[1]).strip().casefold()
                            for row in all_beds
                        }
                        next_number = 1
                        while remaining > 0:
                            candidate = str(next_number)
                            if candidate.casefold() not in existing_numbers:
                                cursor.execute(
                                    """
                                    INSERT INTO public.beds (
                                        room_id, bed_number, description,
                                        is_active, created_by
                                    )
                                    VALUES (%s, %s, NULL, TRUE, %s)
                                    """,
                                    [room_id, candidate, actor_user_id],
                                )
                                existing_numbers.add(candidate.casefold())
                                remaining -= 1
                            next_number += 1
                            if next_number > 10000:
                                raise ValidationError({
                                    "capacity": "برای ایجاد شماره جدید تخت فضای شماره‌گذاری کافی پیدا نشد."
                                })

                update_fields = []
                update_values = []
                if "room_number" in data:
                    update_fields.append("room_number = %s")
                    update_values.append(data["room_number"])
                if "floor_number" in data:
                    update_fields.append("floor_number = %s")
                    update_values.append(data["floor_number"])
                if "description" in data:
                    update_fields.append("description = %s")
                    update_values.append(data["description"])
                if "area_sqm" in data:
                    update_fields.append("area_sqm = %s")
                    update_values.append(data["area_sqm"])
                if "location_label" in data:
                    update_fields.append("location_label = %s")
                    update_values.append(data["location_label"])
                if "facilities" in data:
                    update_fields.append("facilities = %s::jsonb")
                    update_values.append(json.dumps(data["facilities"], ensure_ascii=False))
                if "status" in data:
                    update_fields.append("is_under_maintenance = %s")
                    update_values.append(data["status"] == "maintenance")

                if update_fields:
                    update_values.extend([room_id, block_id, organization_id])
                    cursor.execute(
                        f"""
                        UPDATE public.rooms r
                        SET {', '.join(update_fields)},
                            updated_at = CURRENT_TIMESTAMP
                        FROM public.blocks b
                        WHERE r.id = %s
                          AND r.block_id = %s
                          AND b.id = r.block_id
                          AND b.organization_id = %s
                        """,
                        update_values,
                    )

                if "balcony" in data:
                    _set_room_amenity(
                        cursor,
                        room_id=room_id,
                        amenity_code="BALCONY",
                        enabled=data["balcony"],
                        actor_user_id=actor_user_id,
                    )

                if "privateBath" in data:
                    _set_room_amenity(
                        cursor,
                        room_id=room_id,
                        amenity_code="PRIVATE_BATHROOM",
                        enabled=data["privateBath"],
                        actor_user_id=actor_user_id,
                    )

                return _organization_room_payload(
                    cursor,
                    organization_id=organization_id,
                    block_id=block_id,
                    room_id=room_id,
                )

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        diagnostic = getattr(cause, "diag", None)
        constraint_name = getattr(diagnostic, "constraint_name", None)
        if constraint_name == "uq_rooms_block_number":
            raise ValidationError({
                "number": "این شماره اتاق قبلاً در این بلوک ثبت شده است."
            }) from exc
        if constraint_name == "uq_beds_room_number":
            raise ValidationError({
                "capacity": "شماره‌گذاری تخت‌ها با داده‌های موجود تداخل دارد."
            }) from exc
        raise


def delete_organization_room(
    *, organization_id, block_id, room_id, actor_user_id
):
    """Soft-delete a room and its beds after checking active reservations."""
    with transaction.atomic():
        with connection.cursor() as cursor:
            _lock_organization_admin(
                cursor,
                organization_id=organization_id,
                actor_user_id=actor_user_id,
            )

            cursor.execute(
                """
                SELECT r.id, r.is_active
                FROM public.rooms r
                JOIN public.blocks b ON b.id = r.block_id
                WHERE r.id = %s
                  AND r.block_id = %s
                  AND b.organization_id = %s
                FOR UPDATE OF r
                """,
                [room_id, block_id, organization_id],
            )
            room_row = cursor.fetchone()
            if room_row is None:
                raise NotFound("اتاق موردنظر در این مجموعه پیدا نشد.")
            if not room_row[1]:
                return {
                    "roomId": str(room_id),
                    "deleted": True,
                    "alreadyDeleted": True,
                }

            # Lock the beds so a concurrent reservation cannot target them
            # while the room is being deactivated.
            cursor.execute(
                """
                SELECT id
                FROM public.beds
                WHERE room_id = %s
                ORDER BY id
                FOR UPDATE
                """,
                [room_id],
            )
            bed_ids = [row[0] for row in cursor.fetchall()]

            # Pending requests always block deletion. Approved reservations
            # block deletion while their stay is current or in the future.
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.bed_reservations br
                    WHERE br.bed_id = ANY(%s::BIGINT[])
                      AND (
                          br.status = 'PENDING'
                          OR (
                              br.status = 'APPROVED'
                              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                          )
                      )
                )
                OR EXISTS (
                    SELECT 1
                    FROM public.relocation_requests lr
                    WHERE lr.status IN ('PENDING', 'WAITING_STUDENT')
                      AND (
                          lr.requested_bed_id = ANY(%s::BIGINT[])
                          OR lr.current_reservation_id IN (
                              SELECT br.id
                              FROM public.bed_reservations br
                              WHERE br.bed_id = ANY(%s::BIGINT[])
                          )
                      )
                )
                """,
                [bed_ids, bed_ids, bed_ids],
            )
            if cursor.fetchone()[0]:
                raise ValidationError({
                    "room": (
                        "این اتاق رزرو جاری، رزرو در انتظار یا درخواست جابه‌جایی فعال دارد؛ "
                        "ابتدا درخواست‌ها را تعیین تکلیف کنید."
                    )
                })

            if bed_ids:
                cursor.execute(
                    """
                    UPDATE public.beds
                    SET is_active = FALSE,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE room_id = %s AND is_active = TRUE
                    """,
                    [room_id],
                )

            cursor.execute(
                """
                UPDATE public.rooms
                SET is_active = FALSE,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s AND block_id = %s
                """,
                [room_id, block_id],
            )

            return {
                "roomId": str(room_id),
                "deleted": True,
                "alreadyDeleted": False,
            }

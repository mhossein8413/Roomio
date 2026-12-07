from django.db import connection, transaction, IntegrityError
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.exceptions import NotFound

def create_block(*, organization_id, actor_user_id, data):
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:

                # بررسی فعال بودن مجموعه و دسترسی مدیر محلی
                cursor.execute("""
                    SELECT o.id
                    FROM public.organizations AS o
                    JOIN public.organization_memberships AS om
                        ON om.organization_id = o.id
                    JOIN public.users AS u
                        ON u.id = om.user_id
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
                    raise PermissionDenied(
                        "شما دسترسی مدیریت فعال این مجموعه را ندارید."
                    )

                name = data["name"].strip()
                description = data.get("description")

                # بررسی تکراری نبودن نام بلوک در همان مجموعه
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.blocks
                        WHERE organization_id = %s
                          AND LOWER(TRIM(name)) = LOWER(TRIM(%s))
                    )
                """, [organization_id, name])

                if cursor.fetchone()[0]:
                    raise ValidationError({
                        "name": "بلوک دیگری با این نام در این مجموعه وجود دارد."
                    })

                # ایجاد بلوک
                cursor.execute("""
                    INSERT INTO public.blocks (
                        organization_id,
                        name,
                        description,
                        created_by
                    )
                    VALUES (%s, %s, %s, %s)
                    RETURNING
                        id,
                        organization_id,
                        name,
                        description,
                        is_active,
                        created_by,
                        created_at,
                        updated_at
                """, [
                    organization_id,
                    name,
                    description,
                    actor_user_id
                ])

                row = cursor.fetchone()

                return {
                    "id": row[0],
                    "organization_id": row[1],
                    "name": row[2],
                    "description": row[3],
                    "is_active": row[4],
                    "created_by": row[5],
                    "created_at": row[6],
                    "updated_at": row[7],
                }

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        diagnostic = getattr(cause, "diag", None)
        constraint_name = getattr(diagnostic, "constraint_name", None)

        if constraint_name == "uq_blocks_org_name":
            raise ValidationError({
                "name": "بلوک دیگری با این نام در این مجموعه وجود دارد."
            }) from exc

        raise


def get_organization_blocks(*, organization_id):
    """
    Retrieve all blocks belonging to a specific organization.
    Uses raw SQL without Django ORM.
    """

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                id,
                organization_id,
                name,
                description,
                is_active,
                created_by,
                created_at,
                updated_at
            FROM public.blocks
            WHERE organization_id = %s
            ORDER BY created_at DESC, id DESC
            """,
            [organization_id],
        )

        rows = cursor.fetchall()

        columns = [
            column[0]
            for column in cursor.description
        ]

        blocks = [
            dict(zip(columns, row))
            for row in rows
        ]

    return {
        "count": len(blocks),
        "blocks": blocks,
    }

def create_room(*, organization_id, block_id, actor_user_id, data):
    """
    ایجاد اتاق در یک بلوک، با بررسی دسترسی مدیر محلی.
    """

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:

                # بررسی فعال بودن سازمان و عضویت مدیر محلی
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

                if not cursor.fetchone():
                    raise PermissionDenied(
                        "You do not have permission to manage this organization."
                    )

                # بررسی تعلق بلوک به سازمان
                cursor.execute(
                    """
                    SELECT id, is_active
                    FROM public.blocks
                    WHERE id = %s
                      AND organization_id = %s
                    FOR UPDATE
                    """,
                    [block_id, organization_id],
                )

                block = cursor.fetchone()

                if not block:
                    raise NotFound("Block not found.")

                if not block[1]:
                    raise ValidationError(
                        {"block_id": "Cannot create a room in an inactive block."}
                    )

                room_number = data["room_number"].strip()

                # بررسی تکراری نبودن شماره اتاق در همان بلوک
                cursor.execute(
                    """
                    SELECT id
                    FROM public.rooms
                    WHERE block_id = %s
                      AND LOWER(TRIM(room_number)) = LOWER(TRIM(%s))
                    LIMIT 1
                    """,
                    [block_id, room_number],
                )

                if cursor.fetchone():
                    raise ValidationError(
                        {"room_number": "A room with this number already exists in this block."}
                    )

                # ایجاد اتاق
                cursor.execute(
                    """
                    INSERT INTO public.rooms (
                        block_id,
                        room_number,
                        floor_number,
                        description,
                        created_by
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING
                        id,
                        block_id,
                        room_number,
                        floor_number,
                        description,
                        is_active,
                        created_by,
                        created_at,
                        updated_at
                    """,
                    [
                        block_id,
                        room_number,
                        data.get("floor_number"),
                        data.get("description"),
                        actor_user_id,
                    ],
                )

                columns = [column[0] for column in cursor.description]
                room = dict(zip(columns, cursor.fetchone()))

                return room

    except IntegrityError as exc:
        cause = getattr(exc, "__cause__", None)
        constraint_name = getattr(
            getattr(cause, "diag", None),
            "constraint_name",
            None,
        )

        if constraint_name == "uq_rooms_block_number":
            raise ValidationError(
                {"room_number": "A room with this number already exists in this block."}
            )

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

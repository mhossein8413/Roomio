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

_STUDENT_ROOM_CTE = """
WITH student_organization AS (
    SELECT sr.organization_id
    FROM public.student_registry sr
    JOIN public.organizations o
        ON o.id = sr.organization_id
    WHERE sr.user_id = %s
      AND sr.verification_status = 'VERIFIED'
      AND o.is_active = TRUE
    ORDER BY sr.claimed_at DESC, sr.id DESC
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
          AND (
              br.end_date IS NULL
              OR br.end_date > CURRENT_DATE
          )
        ORDER BY
            CASE br.status
                WHEN 'APPROVED' THEN 1
                ELSE 2
            END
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
        BOOL_OR(
            a.code = 'PRIVATE_BATHROOM'
        ) AS has_private_bathroom,
        COALESCE(
            JSONB_AGG(
                JSONB_BUILD_OBJECT(
                    'id', a.id,
                    'code', a.code,
                    'name', a.name,
                    'description', a.description
                )
                ORDER BY a.name
            ),
            '[]'::JSONB
        ) AS amenities
    FROM public.room_amenities ra
    JOIN public.amenities a
        ON a.id = ra.amenity_id
       AND a.is_active = TRUE
    GROUP BY ra.room_id
),
room_base AS (
    SELECT
        r.id,
        r.block_id,
        b.organization_id,
        b.name AS building,
        r.room_number,
        r.floor_number,
        r.description,
        COALESCE(bc.capacity, 0)::INTEGER AS capacity,
        COALESCE(
            bc.occupied_beds, 0
        )::INTEGER AS occupied_beds,
        COALESCE(
            bc.pending_beds, 0
        )::INTEGER AS pending_beds,
        COALESCE(
            am.has_balcony, FALSE
        ) AS has_balcony,
        COALESCE(
            am.has_private_bathroom, FALSE
        ) AS has_private_bathroom,
        COALESCE(
            am.amenities, '[]'::JSONB
        ) AS amenities,
        r.created_at
    FROM public.rooms r
    JOIN public.blocks b
        ON b.id = r.block_id
    JOIN student_organization so
        ON so.organization_id = b.organization_id
    LEFT JOIN bed_counts bc
        ON bc.room_id = r.id
    LEFT JOIN amenity_summary am
        ON am.room_id = r.id
    WHERE r.is_active = TRUE
      AND b.is_active = TRUE
),
room_data AS (
    SELECT
        *,
        GREATEST(
            capacity - occupied_beds - pending_beds,
            0
        )::INTEGER AS available_beds,
        CASE
            WHEN capacity = 0 THEN 'unavailable'
            WHEN occupied_beds = 0
             AND pending_beds = 0
                THEN 'available'
            WHEN capacity - occupied_beds - pending_beds <= 0
                THEN 'full'
            ELSE 'partial'
        END AS availability_status
    FROM room_base
)
"""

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

def get_student_room_detail(
    *,
    user_id,
    room_id,
):
    """
    Retrieve room details and active beds
    within the authenticated student's organization.
    """
    with connection.cursor() as cursor:
        # 1. Retrieve the room within the student's organization.
        cursor.execute(
            _STUDENT_ROOM_CTE
            + """
            SELECT *
            FROM room_data
            WHERE id = %s
            """,
            [user_id, room_id],
        )
        row = cursor.fetchone()
        if row is None:
            raise NotFound(
                "اتاق موردنظر در مجموعه شما پیدا نشد."
            )
        columns = [
            column[0]
            for column in cursor.description
        ]
        room = dict(zip(columns, row))
        room["amenities"] = _normalize_amenities(
            room.get("amenities")
        )
        # 2. Retrieve active beds and their current status.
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
                  AND (
                      br.end_date IS NULL
                      OR br.end_date > CURRENT_DATE
                  )
                ORDER BY
                    CASE br.status
                        WHEN 'APPROVED' THEN 1
                        ELSE 2
                    END
                LIMIT 1
            ) active_reservation ON TRUE
            WHERE bd.room_id = %s
              AND bd.is_active = TRUE
            ORDER BY bd.bed_number, bd.id
            """,
            [room_id],
        )
        bed_columns = [
            column[0]
            for column in cursor.description
        ]
        beds = [
            dict(zip(bed_columns, bed_row))
            for bed_row in cursor.fetchall()
        ]
        # 3. Retrieve actual room review statistics.
        cursor.execute(
            """
            SELECT
                ROUND(AVG(rr.rating)::NUMERIC, 2)::FLOAT8,
                COUNT(rr.id)
            FROM public.room_reviews rr
            JOIN public.bed_reservations br
                ON br.id = rr.reservation_id
            JOIN public.beds bd
                ON bd.id = br.bed_id
            WHERE bd.room_id = %s
            """,
            [room_id],
        )
        rating, review_count = cursor.fetchone()
    room["rating"] = rating
    room["review_count"] = review_count
    room["beds"] = beds
    return {
        "room": room,
        "beds": beds,
    }

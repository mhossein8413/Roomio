from math import ceil

from django.db import connection, transaction
from rest_framework.exceptions import PermissionDenied, ValidationError
from accounts.events import create_user_event


MAX_MESSAGE_LENGTH = 4000


def _rows_as_dicts(cursor, rows):
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in rows]


def _get_active_student_room(cursor, *, user_id):
    """Resolve the authenticated student's currently approved room stay."""
    cursor.execute(
        """
        SELECT
            sp.id AS student_profile_id,
            br.id AS reservation_id,
            r.id AS room_id,
            r.room_number,
            r.floor_number,
            bl.id AS block_id,
            bl.name AS block_name,
            org.id AS organization_id,
            org.name AS organization_name
        FROM public.users u
        JOIN public.student_profiles sp
            ON sp.user_id = u.id
        JOIN public.bed_reservations br
            ON br.student_profile_id = sp.id
        JOIN public.beds bd
            ON bd.id = br.bed_id
        JOIN public.rooms r
            ON r.id = bd.room_id
        JOIN public.blocks bl
            ON bl.id = r.block_id
        JOIN public.organizations org
            ON org.id = bl.organization_id
        WHERE u.id = %s
          AND u.role = 'STUDENT'
          AND u.is_active = TRUE
          AND org.is_active = TRUE
          AND br.status = 'APPROVED'
          AND br.start_date <= CURRENT_DATE
          AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
        ORDER BY br.start_date DESC, br.id DESC
        LIMIT 1
        """,
        [user_id],
    )
    row = cursor.fetchone()
    if row is None:
        raise PermissionDenied(
            "برای استفاده از گفت‌وگوی اتاق، باید اقامت فعال و تأییدشده داشته باشید."
        )

    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def _get_current_room_student_profile_ids(cursor, *, room_id):
    """Return and lock all active student profiles currently residing in a room."""
    cursor.execute(
        """
        SELECT sp.id
        FROM public.bed_reservations br
        JOIN public.student_profiles sp
            ON sp.id = br.student_profile_id
        JOIN public.users u
            ON u.id = sp.user_id
        JOIN public.beds bd
            ON bd.id = br.bed_id
        WHERE bd.room_id = %s
          AND br.status = 'APPROVED'
          AND br.start_date <= CURRENT_DATE
          AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
          AND u.role = 'STUDENT'
          AND u.is_active = TRUE
        ORDER BY sp.id
        FOR UPDATE OF sp
        """,
        [room_id],
    )
    return [row[0] for row in cursor.fetchall()]


def _close_conversations(cursor, *, conversation_ids):
    """Close conversations and end all currently active memberships in them."""
    conversation_ids = sorted(set(conversation_ids))
    if not conversation_ids:
        return

    cursor.execute(
        """
        UPDATE public.room_conversations
        SET ended_at = COALESCE(ended_at, CURRENT_TIMESTAMP),
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ANY(%s)
          AND ended_at IS NULL
        """,
        [conversation_ids],
    )
    cursor.execute(
        """
        UPDATE public.room_conversation_participants
        SET left_at = COALESCE(left_at, CURRENT_TIMESTAMP)
        WHERE conversation_id = ANY(%s)
          AND left_at IS NULL
        """,
        [conversation_ids],
    )


def _get_or_create_current_conversation(cursor, *, user_id):
    """Synchronize the room conversation with the room's current residents.

    A change in the resident set closes the previous conversation and starts a
    fresh one. This prevents a newly assigned roommate from seeing messages
    belonging to a previous group of residents.
    """
    student = _get_active_student_room(cursor, user_id=user_id)
    room_id = student["room_id"]
    student_profile_id = student["student_profile_id"]

    # Serialize conversation creation/synchronization for this room.
    cursor.execute(
        "SELECT id FROM public.rooms WHERE id = %s FOR UPDATE",
        [room_id],
    )
    if cursor.fetchone() is None:
        raise PermissionDenied("اتاق محل اقامت فعال شما پیدا نشد.")

    current_profile_ids = _get_current_room_student_profile_ids(
        cursor,
        room_id=room_id,
    )
    if student_profile_id not in current_profile_ids:
        raise PermissionDenied("شما ساکن فعال این اتاق نیستید.")

    cursor.execute(
        """
        SELECT id, started_at
        FROM public.room_conversations
        WHERE room_id = %s
          AND ended_at IS NULL
        FOR UPDATE
        """,
        [room_id],
    )
    active_conversation = cursor.fetchone()

    conversation_id = None
    started_at = None
    if active_conversation is not None:
        conversation_id, started_at = active_conversation
        cursor.execute(
            """
            SELECT student_profile_id
            FROM public.room_conversation_participants
            WHERE conversation_id = %s
              AND left_at IS NULL
            ORDER BY student_profile_id
            """,
            [conversation_id],
        )
        active_member_ids = [row[0] for row in cursor.fetchall()]

        if active_member_ids == current_profile_ids:
            # The existing conversation already belongs to this exact resident set.
            return _build_conversation_payload(
                cursor,
                conversation_id=conversation_id,
                started_at=started_at,
                student=student,
            )

        # Any change in room occupancy starts a new private conversation period.
        _close_conversations(cursor, conversation_ids=[conversation_id])
        conversation_id = None
        started_at = None

    # A student who moved from another room may still have an active membership
    # in that room's previous conversation. Close those conversation periods
    # before creating this one, so the partial unique membership index is kept.
    cursor.execute(
        """
        SELECT DISTINCT conversation_id
        FROM public.room_conversation_participants
        WHERE student_profile_id = ANY(%s)
          AND left_at IS NULL
        """,
        [current_profile_ids],
    )
    stale_conversation_ids = [row[0] for row in cursor.fetchall()]
    _close_conversations(cursor, conversation_ids=stale_conversation_ids)

    cursor.execute(
        """
        INSERT INTO public.room_conversations (room_id)
        VALUES (%s)
        RETURNING id, started_at
        """,
        [room_id],
    )
    conversation_id, started_at = cursor.fetchone()

    cursor.executemany(
        """
        INSERT INTO public.room_conversation_participants (
            conversation_id,
            student_profile_id
        )
        VALUES (%s, %s)
        """,
        [(conversation_id, profile_id) for profile_id in current_profile_ids],
    )

    return _build_conversation_payload(
        cursor,
        conversation_id=conversation_id,
        started_at=started_at,
        student=student,
    )


def _build_conversation_payload(cursor, *, conversation_id, started_at, student):
    cursor.execute(
        """
        SELECT
            u.id AS user_id,
            sp.id AS student_profile_id,
            u.first_name,
            u.last_name,
            sp.profile_image
        FROM public.room_conversation_participants cp
        JOIN public.student_profiles sp
            ON sp.id = cp.student_profile_id
        JOIN public.users u
            ON u.id = sp.user_id
        WHERE cp.conversation_id = %s
          AND cp.left_at IS NULL
        ORDER BY u.first_name, u.last_name, u.id
        """,
        [conversation_id],
    )
    participants = _rows_as_dicts(cursor, cursor.fetchall())

    return {
        "id": conversation_id,
        "started_at": started_at,
        "room": {
            "id": student["room_id"],
            "room_number": student["room_number"],
            "floor_number": student["floor_number"],
            "block": {
                "id": student["block_id"],
                "name": student["block_name"],
            },
            "organization": {
                "id": student["organization_id"],
                "name": student["organization_name"],
            },
        },
        "participants": participants,
    }


def get_student_chat(*, user_id):
    """Get (or create) the authenticated student's current room conversation."""
    with transaction.atomic():
        with connection.cursor() as cursor:
            conversation = _get_or_create_current_conversation(
                cursor,
                user_id=user_id,
            )
    return {"conversation": conversation}


def get_student_chat_messages(*, user_id, page=1, page_size=30):
    """Return messages from the authenticated student's current room chat."""
    if page < 1:
        raise ValidationError({"page": "شماره صفحه باید حداقل ۱ باشد."})
    if page_size < 1 or page_size > 100:
        raise ValidationError({"page_size": "تعداد پیام در هر صفحه باید بین ۱ تا ۱۰۰ باشد."})

    with transaction.atomic():
        with connection.cursor() as cursor:
            conversation = _get_or_create_current_conversation(
                cursor,
                user_id=user_id,
            )
            conversation_id = conversation["id"]
            offset = (page - 1) * page_size

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM public.messages m
                WHERE m.conversation_id = %s
                """,
                [conversation_id],
            )
            total_count = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT
                    m.id,
                    m.conversation_id,
                    m.sender_user_id,
                    m.content,
                    m.created_at,
                    m.updated_at,
                    u.first_name AS sender_first_name,
                    u.last_name AS sender_last_name,
                    sp.profile_image AS sender_profile_image
                FROM public.messages m
                JOIN public.users u
                    ON u.id = m.sender_user_id
                LEFT JOIN public.student_profiles sp
                    ON sp.user_id = u.id
                WHERE m.conversation_id = %s
                ORDER BY m.created_at DESC, m.id DESC
                LIMIT %s OFFSET %s
                """,
                [conversation_id, page_size, offset],
            )
            messages = _rows_as_dicts(cursor, cursor.fetchall())
            messages.reverse()

    return {
        "conversation": conversation,
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": ceil(total_count / page_size) if total_count else 0,
        "next_page": page + 1 if offset + page_size < total_count else None,
        "previous_page": page - 1 if page > 1 and total_count else None,
        "messages": messages,
    }


def send_student_chat_message(*, user_id, content):
    """Send a message to the authenticated student's current room chat."""
    content = (content or "").strip()
    if not content:
        raise ValidationError({"content": "متن پیام الزامی است."})
    if len(content) > MAX_MESSAGE_LENGTH:
        raise ValidationError({"content": f"متن پیام نباید بیشتر از {MAX_MESSAGE_LENGTH} کاراکتر باشد."})

    with transaction.atomic():
        with connection.cursor() as cursor:
            conversation = _get_or_create_current_conversation(
                cursor,
                user_id=user_id,
            )
            conversation_id = conversation["id"]

            # Defense in depth: only a currently active participant can send.
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.room_conversation_participants cp
                    JOIN public.student_profiles sp
                        ON sp.id = cp.student_profile_id
                    WHERE cp.conversation_id = %s
                      AND sp.user_id = %s
                      AND cp.left_at IS NULL
                )
                """,
                [conversation_id, user_id],
            )
            if not cursor.fetchone()[0]:
                raise PermissionDenied("شما عضو فعال این گفت‌وگو نیستید.")

            cursor.execute(
                """
                INSERT INTO public.messages (
                    conversation_id,
                    sender_user_id,
                    content
                )
                VALUES (%s, %s, %s)
                RETURNING id, conversation_id, sender_user_id,
                          content, created_at, updated_at
                """,
                [conversation_id, user_id, content],
            )
            message = _rows_as_dicts(cursor, [cursor.fetchone()])[0]

            cursor.execute(
                """
                SELECT first_name, last_name
                FROM public.users
                WHERE id = %s
                """,
                [user_id],
            )
            sender = cursor.fetchone()
            message["sender_first_name"] = sender[0]
            message["sender_last_name"] = sender[1]
            message["sender_profile_image"] = None

            cursor.execute(
                """
                SELECT profile_image
                FROM public.student_profiles
                WHERE user_id = %s
                """,
                [user_id],
            )
            profile = cursor.fetchone()
            if profile is not None:
                message["sender_profile_image"] = profile[0]

            organization_id = conversation.get("room", {}).get("organization", {}).get("id")
            sender_name = f"{message['sender_first_name']} {message['sender_last_name']}".strip()
            create_user_event(
                cursor=cursor,
                recipient_user_id=user_id,
                actor_user_id=user_id,
                organization_id=organization_id,
                kind="ACTIVITY",
                event_type="CHAT_MESSAGE_SENT",
                title="پیام در گفتگوی اتاق ارسال شد",
                body="پیام شما با موفقیت در گفتگوی اتاق ارسال شد.",
                entity_type="CHAT_MESSAGE",
                entity_id=message["id"],
                payload={
                    "conversationId": int(conversation_id),
                    "messageId": int(message["id"]),
                },
            )

            cursor.execute(
                """
                SELECT sp.user_id
                FROM public.room_conversation_participants cp
                JOIN public.student_profiles sp
                  ON sp.id = cp.student_profile_id
                JOIN public.users u ON u.id = sp.user_id
                WHERE cp.conversation_id = %s
                  AND cp.left_at IS NULL
                  AND sp.user_id <> %s
                  AND u.is_active = TRUE
                ORDER BY sp.user_id
                """,
                [conversation_id, user_id],
            )
            recipient_user_ids = [row[0] for row in cursor.fetchall()]
            preview = content.replace("\n", " ").strip()
            if len(preview) > 120:
                preview = preview[:117] + "..."
            for recipient_user_id in recipient_user_ids:
                create_user_event(
                    cursor=cursor,
                    recipient_user_id=recipient_user_id,
                    actor_user_id=user_id,
                    organization_id=organization_id,
                    kind="NOTIFICATION",
                    event_type="CHAT_MESSAGE_RECEIVED",
                    title="پیام جدید در گفتگوی اتاق",
                    body=f"{sender_name}: {preview}",
                    entity_type="CHAT_MESSAGE",
                    entity_id=message["id"],
                    payload={
                        "conversationId": int(conversation_id),
                        "messageId": int(message["id"]),
                    },
                )

    return {
        "conversation_id": conversation_id,
        "message": message,
    }


# Frontend-compatible cursor pagination. Kept in this module so callers use
# one stable service import regardless of the internal adapter file.
from chat.services_cursor import get_student_chat_messages_cursor  # noqa: E402

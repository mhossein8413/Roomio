"""Cursor-pagination adapter for frontend chat messages."""

import base64
import binascii

from django.db import connection, transaction
from rest_framework.exceptions import ValidationError


def _encode_cursor(message_id):
    raw = f"message:{int(message_id)}".encode("ascii")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _decode_cursor(cursor):
    if cursor is None:
        return None

    if not isinstance(cursor, str) or not cursor or len(cursor) > 128:
        raise ValidationError({"cursor": "نشانگر صفحه‌بندی معتبر نیست."})

    try:
        padded = cursor + ("=" * (-len(cursor) % 4))
        decoded = base64.urlsafe_b64decode(padded.encode("ascii")).decode("ascii")
        prefix, raw_id = decoded.split(":", 1)
        message_id = int(raw_id)
        if prefix != "message" or message_id <= 0:
            raise ValueError
        return message_id
    except (ValueError, UnicodeDecodeError, binascii.Error):
        raise ValidationError({"cursor": "نشانگر صفحه‌بندی معتبر نیست."})


def get_student_chat_messages_cursor(*, user_id, limit=30, cursor=None):
    # Import locally to avoid circular imports with chat.services.
    from chat.services import _get_or_create_current_conversation, _rows_as_dicts

    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValidationError({"limit": "تعداد پیام باید بین ۱ تا ۱۰۰ باشد."})

    before_id = _decode_cursor(cursor)

    with transaction.atomic():
        with connection.cursor() as db_cursor:
            conversation = _get_or_create_current_conversation(
                db_cursor,
                user_id=user_id,
            )
            conversation_id = conversation["id"]

            where_cursor = ""
            params = [conversation_id]
            if before_id is not None:
                where_cursor = "AND m.id < %s"
                params.append(before_id)

            db_cursor.execute(
                f"""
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
                  {where_cursor}
                ORDER BY m.id DESC
                LIMIT %s
                """,
                [*params, limit + 1],
            )
            rows = _rows_as_dicts(db_cursor, db_cursor.fetchall())

            has_more = len(rows) > limit
            rows = rows[:limit]
            rows.reverse()

    next_cursor = _encode_cursor(rows[0]["id"]) if has_more and rows else None

    return {
        "conversation": conversation,
        "messages": rows,
        "next_cursor": next_cursor,
        "total_count": None,
    }

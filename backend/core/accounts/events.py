"""User-facing notifications and activity feed backed by PostgreSQL raw SQL."""

import json
from math import ceil

from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection
from rest_framework.exceptions import NotFound


def create_user_event(
    *,
    cursor,
    recipient_user_id,
    event_type,
    title,
    body,
    kind="NOTIFICATION",
    actor_user_id=None,
    organization_id=None,
    entity_type=None,
    entity_id=None,
    payload=None,
):
    """Insert one notification/activity event inside caller's transaction."""
    if not recipient_user_id:
        return None

    normalized_kind = (kind or "NOTIFICATION").upper()
    if normalized_kind not in {"NOTIFICATION", "ACTIVITY"}:
        raise ValueError("kind must be NOTIFICATION or ACTIVITY")

    payload_json = json.dumps(
        payload or {},
        cls=DjangoJSONEncoder,
        ensure_ascii=False,
    )

    dedupe_key = None
    if entity_type and entity_id is not None:
        dedupe_key = ":".join(
            [
                normalized_kind,
                str(event_type),
                str(entity_type),
                str(entity_id),
                str(recipient_user_id),
            ]
        )

    cursor.execute(
        """
        INSERT INTO public.user_notifications (
            recipient_user_id,
            actor_user_id,
            organization_id,
            kind,
            event_type,
            title,
            body,
            entity_type,
            entity_id,
            payload,
            is_read,
            read_at,
            dedupe_key
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb,
            %s,
            CASE WHEN %s = 'ACTIVITY' THEN CURRENT_TIMESTAMP ELSE NULL END,
            %s
        )
        ON CONFLICT (dedupe_key) DO NOTHING
        RETURNING id
        """,
        [
            recipient_user_id,
            actor_user_id,
            organization_id,
            normalized_kind,
            event_type,
            title,
            body,
            entity_type,
            entity_id,
            payload_json,
            normalized_kind == "ACTIVITY",
            normalized_kind,
            dedupe_key,
        ],
    )
    row = cursor.fetchone()
    return row[0] if row else None


def notify_organization_admins(
    *,
    cursor,
    organization_id,
    actor_user_id,
    event_type,
    title,
    body,
    entity_type=None,
    entity_id=None,
    payload=None,
):
    """Create a notification for every active admin of one organization."""
    cursor.execute(
        """
        SELECT DISTINCT om.user_id
        FROM public.organization_memberships om
        JOIN public.users u ON u.id = om.user_id
        JOIN public.organizations o ON o.id = om.organization_id
        WHERE om.organization_id = %s
          AND om.membership_role = 'ADMIN'
          AND om.is_active = TRUE
          AND u.is_active = TRUE
          AND o.is_active = TRUE
        ORDER BY om.user_id
        """,
        [organization_id],
    )
    for (admin_user_id,) in cursor.fetchall():
        create_user_event(
            cursor=cursor,
            recipient_user_id=admin_user_id,
            actor_user_id=actor_user_id,
            organization_id=organization_id,
            event_type=event_type,
            title=title,
            body=body,
            kind="NOTIFICATION",
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload,
        )


def get_user_notifications(*, user_id, page=1, page_size=20, unread_only=False):
    if page < 1:
        raise ValidationError({"page": "شماره صفحه باید حداقل ۱ باشد."})
    if page_size < 1 or page_size > 100:
        raise ValidationError({"pageSize": "تعداد موارد باید بین ۱ تا ۱۰۰ باشد."})

    offset = (page - 1) * page_size
    where_sql = "recipient_user_id = %s"
    params = [user_id]
    if unread_only:
        where_sql += " AND kind = 'NOTIFICATION' AND is_read = FALSE"

    with connection.cursor() as cursor:
        cursor.execute(
            f"SELECT COUNT(*) FROM public.user_notifications WHERE {where_sql}",
            params,
        )
        total = cursor.fetchone()[0]

        cursor.execute(
            f"""
            SELECT
                n.id,
                n.kind,
                n.event_type,
                n.title,
                n.body,
                n.actor_user_id,
                n.organization_id,
                n.entity_type,
                n.entity_id,
                n.payload,
                n.is_read,
                n.read_at,
                n.created_at,
                actor.first_name AS actor_first_name,
                actor.last_name AS actor_last_name
            FROM public.user_notifications n
            LEFT JOIN public.users actor ON actor.id = n.actor_user_id
            WHERE {where_sql}
            ORDER BY n.created_at DESC, n.id DESC
            LIMIT %s OFFSET %s
            """,
            [*params, page_size, offset],
        )
        columns = [column[0] for column in cursor.description]
        items = [dict(zip(columns, row)) for row in cursor.fetchall()]

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM public.user_notifications
            WHERE recipient_user_id = %s
              AND kind = 'NOTIFICATION'
              AND is_read = FALSE
            """,
            [user_id],
        )
        unread_count = cursor.fetchone()[0]

    serialized = []
    for item in items:
        actor_name = " ".join(
            part for part in (
                item.pop("actor_first_name"),
                item.pop("actor_last_name"),
            ) if part
        ) or None
        serialized.append({
            "id": int(item["id"]),
            "kind": item["kind"].lower(),
            "eventType": item["event_type"],
            "title": item["title"],
            "body": item["body"],
            "actorUserId": item["actor_user_id"],
            "actorName": actor_name,
            "organizationId": item["organization_id"],
            "entityType": item["entity_type"],
            "entityId": item["entity_id"],
            "payload": item["payload"] or {},
            "isRead": bool(item["is_read"]),
            "readAt": item["read_at"],
            "createdAt": item["created_at"],
        })

    return {
        "count": total,
        "page": page,
        "pageSize": page_size,
        "totalPages": ceil(total / page_size) if total else 0,
        "nextPage": page + 1 if offset + page_size < total else None,
        "previousPage": page - 1 if page > 1 and total else None,
        "unreadCount": unread_count,
        "notifications": serialized,
    }


def get_unread_notification_count(*, user_id):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM public.user_notifications
            WHERE recipient_user_id = %s
              AND kind = 'NOTIFICATION'
              AND is_read = FALSE
            """,
            [user_id],
        )
        return int(cursor.fetchone()[0])


def mark_user_notification_read(*, user_id, notification_id):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE public.user_notifications
            SET is_read = TRUE,
                read_at = COALESCE(read_at, CURRENT_TIMESTAMP)
            WHERE id = %s
              AND recipient_user_id = %s
              AND kind = 'NOTIFICATION'
            RETURNING id, is_read, read_at
            """,
            [notification_id, user_id],
        )
        row = cursor.fetchone()
    if row is None:
        raise NotFound("اعلان موردنظر پیدا نشد.")
    return {"id": int(row[0]), "isRead": bool(row[1]), "readAt": row[2]}


def mark_all_user_notifications_read(*, user_id):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE public.user_notifications
            SET is_read = TRUE,
                read_at = CURRENT_TIMESTAMP
            WHERE recipient_user_id = %s
              AND kind = 'NOTIFICATION'
              AND is_read = FALSE
            """,
            [user_id],
        )
        return int(cursor.rowcount)

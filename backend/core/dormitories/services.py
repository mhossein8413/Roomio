from django.db import connection, transaction, IntegrityError
from rest_framework.exceptions import PermissionDenied, ValidationError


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

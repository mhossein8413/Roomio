from django.db import connection, transaction
from django.contrib.auth.hashers import make_password
from tenants.audit import log_activity

from rest_framework.exceptions import NotFound, ValidationError

def _row_to_dict(cursor, row):
    """
    Convert a database row into a dictionary.
    """
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))



def create_organization(*, data, created_by, actor_role):
    """
    Create an organization and log the activity
    within the same database transaction.
    """

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Create organization.
            cursor.execute(
                """
                INSERT INTO public.organizations (
                    name,
                    organization_type,
                    description,
                    contact_phone,
                    contact_email,
                    address,
                    created_by
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING
                    id,
                    name,
                    organization_type,
                    description,
                    contact_phone,
                    contact_email,
                    address,
                    is_active,
                    created_by,
                    created_at,
                    updated_at
                """,
                [
                    data["name"],
                    data["organization_type"],
                    data.get("description"),
                    data.get("contact_phone"),
                    data.get("contact_email"),
                    data.get("address"),
                    created_by,
                ],
            )

            row = cursor.fetchone()
            organization = _row_to_dict(cursor, row)

            # 2. Record organization creation.
            log_activity(
                cursor=cursor,
                actor_user_id=created_by,
                actor_role=actor_role,
                action="ORGANIZATION_CREATED",
                entity_type="ORGANIZATION",
                entity_id=organization["id"],
                organization_id=organization["id"],
                changes={
                    "name": {
                        "new": organization["name"]
                    },
                    "organization_type": {
                        "new": organization["organization_type"]
                    }
                },
            )

            return organization




def get_organizations(*, page=1, page_size=10):
    """
    Retrieve organizations with pagination.
    Newest organizations appear first.
    Uses raw SQL without Django ORM.
    """

    # 1. Validate pagination parameters.
    if page < 1:
        raise ValueError("Page must be greater than zero.")

    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")

    # 2. Calculate offset.
    offset = (page - 1) * page_size

    with connection.cursor() as cursor:

        # 3. Get total number of organizations.
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM public.organizations
            """
        )

        total_count = cursor.fetchone()[0]

        # 4. Retrieve current page.
        cursor.execute(
            """
            SELECT
                id,
                name,
                organization_type,
                description,
                contact_phone,
                contact_email,
                address,
                is_active,
                created_by,
                created_at,
                updated_at
            FROM public.organizations
            ORDER BY created_at DESC, id DESC
            LIMIT %s
            OFFSET %s
            """,
            [page_size, offset],
        )

        rows = cursor.fetchall()

        organizations = [
            _row_to_dict(cursor, row)
            for row in rows
        ]

    # 5. Calculate pagination metadata.
    total_pages = (
        (total_count + page_size - 1) // page_size
    )

    return {
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": (
            page + 1 if page < total_pages else None
        ),
        "previous_page": (
            page - 1 if page > 1 and page <= total_pages + 1
            else None
        ),
        "organizations": organizations,
    }


def create_organization_admin(
    *,
    organization_id,
    data,
    assigned_by,
    actor_role,
):
    """
    Create an organization administrator and record
    the creation activity in the same transaction.
    """

    national_id = data["national_id"]
    password_hash = make_password(national_id)

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Check organization and lock its record.
            cursor.execute(
                """
                SELECT id, is_active
                FROM public.organizations
                WHERE id = %s
                FOR UPDATE
                """,
                [organization_id],
            )

            organization = cursor.fetchone()

            if organization is None:
                raise NotFound("مجموعه موردنظر پیدا نشد.")

            if not organization[1]:
                raise ValidationError(
                    "امکان ایجاد مدیر برای مجموعه غیرفعال وجود ندارد."
                )

            # 2. Check username and email uniqueness.
            cursor.execute(
                """
                SELECT
                    EXISTS (
                        SELECT 1 FROM public.users
                        WHERE LOWER(TRIM(username)) =
                              LOWER(TRIM(%s))
                    ),
                    EXISTS (
                        SELECT 1 FROM public.users
                        WHERE LOWER(TRIM(email)) =
                              LOWER(TRIM(%s))
                    )
                """,
                [
                    data["username"],
                    data["email"],
                ],
            )

            username_exists, email_exists = cursor.fetchone()

            if username_exists:
                raise ValidationError({
                    "username": "این نام کاربری قبلاً ثبت شده است."
                })

            if email_exists:
                raise ValidationError({
                    "email": "این ایمیل قبلاً ثبت شده است."
                })

            # 3. Create administrator account.
            cursor.execute(
                """
                INSERT INTO public.users (
                    first_name,
                    last_name,
                    email,
                    password_hash,
                    is_super_admin,
                    is_active,
                    username,
                    role,
                    must_change_password
                )
                VALUES (
                    %s, %s, %s, %s,
                    FALSE, TRUE, %s,
                    'ORGANIZATION_ADMIN', TRUE
                )
                RETURNING
                    id,
                    username,
                    first_name,
                    last_name,
                    email,
                    role,
                    is_active,
                    must_change_password
                """,
                [
                    data["first_name"],
                    data["last_name"],
                    data["email"],
                    password_hash,
                    data["username"],
                ],
            )

            user = cursor.fetchone()

            # 4. Create organization membership.
            cursor.execute(
                """
                INSERT INTO public.organization_memberships (
                    organization_id,
                    user_id,
                    membership_role,
                    is_active,
                    assigned_by
                )
                VALUES (%s, %s, 'ADMIN', TRUE, %s)
                RETURNING
                    id,
                    organization_id,
                    user_id,
                    membership_role,
                    is_active,
                    assigned_by
                """,
                [
                    organization_id,
                    user[0],
                    assigned_by,
                ],
            )

            membership = cursor.fetchone()

            # 5. Record administrator creation.
            log_activity(
                cursor=cursor,
                actor_user_id=assigned_by,
                actor_role=actor_role,
                action="ORGANIZATION_ADMIN_CREATED",
                entity_type="USER",
                entity_id=user[0],
                organization_id=organization_id,
                changes={
                    "username": {
                        "new": user[1]
                    },
                    "first_name": {
                        "new": user[2]
                    },
                    "last_name": {
                        "new": user[3]
                    },
                    "email": {
                        "new": user[4]
                    },
                    "role": {
                        "new": user[5]
                    },
                    "membership_id": {
                        "new": membership[0]
                    }
                },
            )

            return {
                "admin": {
                    "id": user[0],
                    "username": user[1],
                    "first_name": user[2],
                    "last_name": user[3],
                    "email": user[4],
                    "role": user[5],
                    "is_active": user[6],
                    "must_change_password": user[7],
                },
                "membership": {
                    "id": membership[0],
                    "organization_id": membership[1],
                    "user_id": membership[2],
                    "membership_role": membership[3],
                    "is_active": membership[4],
                    "assigned_by": membership[5],
                },
            }

def get_organization_admins(*, organization_id):
    """
    Retrieve all administrators assigned to an organization.
    Uses raw SQL without Django ORM.
    """

    with connection.cursor() as cursor:

        # 1. Check whether the organization exists.
        cursor.execute(
            """
            SELECT id, name, is_active
            FROM public.organizations
            WHERE id = %s
            """,
            [organization_id],
        )

        organization_row = cursor.fetchone()

        if organization_row is None:
            raise NotFound("مجموعه موردنظر پیدا نشد.")

        organization = {
            "id": organization_row[0],
            "name": organization_row[1],
            "is_active": organization_row[2],
        }

        # 2. Retrieve assigned organization administrators.
        cursor.execute(
            """
            SELECT
                om.id AS membership_id,
                om.organization_id,
                u.id AS user_id,
                u.username,
                u.first_name,
                u.last_name,
                u.email,
                u.is_active AS user_is_active,
                u.must_change_password,
                om.membership_role,
                om.is_active AS membership_is_active,
                om.assigned_by,
                om.created_at AS membership_created_at,
                om.updated_at AS membership_updated_at

            FROM public.organization_memberships om

            INNER JOIN public.users u
                ON u.id = om.user_id

            WHERE om.organization_id = %s
              AND u.role = 'ORGANIZATION_ADMIN'

            ORDER BY om.created_at DESC, om.id DESC
            """,
            [organization_id],
        )

        rows = cursor.fetchall()

        admins = [
            _row_to_dict(cursor, row)
            for row in rows
        ]

    return {
        "organization": organization,
        "admins": admins,
    }


def get_organization_admin_detail(
    *,
    organization_id,
    admin_id,
):
    """
    Retrieve one administrator's details within an organization.
    Uses raw SQL without Django ORM.
    """

    with connection.cursor() as cursor:

        # 1. Check organization existence.
        cursor.execute(
            """
            SELECT id, name, is_active
            FROM public.organizations
            WHERE id = %s
            """,
            [organization_id],
        )

        organization_row = cursor.fetchone()

        if organization_row is None:
            raise NotFound("مجموعه موردنظر پیدا نشد.")

        organization = {
            "id": organization_row[0],
            "name": organization_row[1],
            "is_active": organization_row[2],
        }

        # 2. Retrieve administrator details.
        cursor.execute(
            """
            SELECT
                om.id AS membership_id,
                om.organization_id,
                u.id AS user_id,
                u.username,
                u.first_name,
                u.last_name,
                u.email,
                u.role,
                u.is_active AS user_is_active,
                u.must_change_password,
                om.membership_role,
                om.is_active AS membership_is_active,
                om.assigned_by,
                om.created_at AS membership_created_at,
                om.updated_at AS membership_updated_at

            FROM public.organization_memberships om

            INNER JOIN public.users u
                ON u.id = om.user_id

            WHERE om.organization_id = %s
              AND u.id = %s
              AND u.role = 'ORGANIZATION_ADMIN'
            """,
            [organization_id, admin_id],
        )

        row = cursor.fetchone()

        if row is None:
            raise NotFound(
                "مدیر موردنظر در این مجموعه پیدا نشد."
            )

        admin = _row_to_dict(cursor, row)

    return {
        "organization": organization,
        "admin": admin,
    }


def get_organization_detail(*, organization_id):
    """
    Retrieve details of a specific organization using raw SQL.
    """

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                id,
                name,
                organization_type,
                description,
                contact_phone,
                contact_email,
                address,
                is_active,
                created_by,
                created_at,
                updated_at
            FROM public.organizations
            WHERE id = %s
            """,
            [organization_id],
        )

        row = cursor.fetchone()

        if row is None:
            raise NotFound(
                "مجموعه موردنظر پیدا نشد."
            )

        organization = _row_to_dict(cursor, row)

    return organization



def update_organization(
    *,
    organization_id,
    data,
    actor_user_id,
    actor_role,
):
    """
    Update an organization and record actual field changes
    within the same database transaction.
    """

    allowed_fields = (
        "name",
        "organization_type",
        "description",
        "contact_phone",
        "contact_email",
        "address",
    )

    updates = {
        field: data[field]
        for field in allowed_fields
        if field in data
    }

    if not updates:
        raise ValidationError(
            "حداقل یک فیلد برای ویرایش ارسال کنید."
        )

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Retrieve and lock the organization.
            cursor.execute(
                """
                SELECT
                    id,
                    name,
                    organization_type,
                    description,
                    contact_phone,
                    contact_email,
                    address,
                    is_active,
                    created_by,
                    created_at,
                    updated_at
                FROM public.organizations
                WHERE id = %s
                FOR UPDATE
                """,
                [organization_id],
            )

            row = cursor.fetchone()

            if row is None:
                raise NotFound(
                    "مجموعه موردنظر پیدا نشد."
                )

            old_organization = _row_to_dict(cursor, row)

            # 2. Keep only fields whose values actually changed.
            actual_updates = {
                field: value
                for field, value in updates.items()
                if old_organization[field] != value
            }

            # No effective change: do not create an audit event.
            if not actual_updates:
                return old_organization

            # 3. Update organization.
            set_clause = ", ".join(
                f"{field} = %s"
                for field in actual_updates
            )

            cursor.execute(
                f"""
                UPDATE public.organizations
                SET
                    {set_clause},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING
                    id,
                    name,
                    organization_type,
                    description,
                    contact_phone,
                    contact_email,
                    address,
                    is_active,
                    created_by,
                    created_at,
                    updated_at
                """,
                [*actual_updates.values(), organization_id],
            )

            updated_organization = _row_to_dict(
                cursor,
                cursor.fetchone(),
            )

            # 4. Build before/after changes.
            changes = {
                field: {
                    "old": old_organization[field],
                    "new": updated_organization[field],
                }
                for field in actual_updates
            }

            # 5. Record activity in the same transaction.
            log_activity(
                cursor=cursor,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
                action="ORGANIZATION_UPDATED",
                entity_type="ORGANIZATION",
                entity_id=organization_id,
                organization_id=organization_id,
                changes=changes,
            )

            return updated_organization





def update_organization_status(
    *,
    organization_id,
    is_active,
    actor_user_id,
    actor_role,
):
    """
    Update organization status and record the activity
    within the same database transaction.
    """

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Retrieve and lock organization.
            cursor.execute(
                """
                SELECT
                    id,
                    name,
                    is_active
                FROM public.organizations
                WHERE id = %s
                FOR UPDATE
                """,
                [organization_id],
            )

            old_row = cursor.fetchone()

            if old_row is None:
                raise NotFound(
                    "مجموعه موردنظر پیدا نشد."
                )

            old_organization = _row_to_dict(
                cursor,
                old_row,
            )

            old_status = old_organization["is_active"]

            # 2. Avoid unnecessary updates and logs.
            if old_status == is_active:

                cursor.execute(
                    """
                    SELECT
                        id,
                        name,
                        organization_type,
                        is_active,
                        updated_at,
                        created_at
                    FROM public.organizations
                    WHERE id = %s
                    """,
                    [organization_id],
                )

                return _row_to_dict(
                    cursor,
                    cursor.fetchone(),
                )

            # 3. Update organization status.
            cursor.execute(
                """
                UPDATE public.organizations
                SET
                    is_active = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING
                    id,
                    name,
                    organization_type,
                    is_active,
                    updated_at,
                    created_at
                """,
                [is_active, organization_id],
            )

            organization = _row_to_dict(
                cursor,
                cursor.fetchone(),
            )

            # 4. Record activity.
            log_activity(
                cursor=cursor,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
                action="ORGANIZATION_STATUS_CHANGED",
                entity_type="ORGANIZATION",
                entity_id=organization_id,
                organization_id=organization_id,
                changes={
                    "is_active": {
                        "old": old_status,
                        "new": is_active,
                    }
                },
            )

            return organization

def update_organization_admin(
    *,
    organization_id,
    admin_id,
    data,
    actor_user_id,
    actor_role,
):
    """
    Update organization administrator information
    and record the changes in activity_logs.
    """

    allowed_fields = (
        "username",
        "first_name",
        "last_name",
        "email",
    )

    updates = {
        field: data[field]
        for field in allowed_fields
        if field in data
    }

    if not updates:
        raise ValidationError(
            "حداقل یک فیلد برای ویرایش ارسال کنید."
        )

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Find and lock administrator membership and user.
            cursor.execute(
                """
                SELECT
                    u.id,
                    u.username,
                    u.first_name,
                    u.last_name,
                    u.email
                FROM public.organization_memberships om
                INNER JOIN public.users u
                    ON u.id = om.user_id
                WHERE om.organization_id = %s
                  AND u.id = %s
                  AND u.role = 'ORGANIZATION_ADMIN'
                FOR UPDATE OF om, u
                """,
                [organization_id, admin_id],
            )

            row = cursor.fetchone()

            if row is None:
                raise NotFound(
                    "مدیر موردنظر در این مجموعه پیدا نشد."
                )

            old_user = _row_to_dict(cursor, row)

            # 2. Validate username uniqueness.
            if "username" in updates:
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.users
                        WHERE LOWER(TRIM(username)) =
                              LOWER(TRIM(%s))
                          AND id <> %s
                    )
                    """,
                    [updates["username"], admin_id],
                )

                if cursor.fetchone()[0]:
                    raise ValidationError({
                        "username": "این نام کاربری قبلاً ثبت شده است."
                    })

            # 3. Validate email uniqueness.
            if "email" in updates:
                cursor.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.users
                        WHERE LOWER(TRIM(email)) =
                              LOWER(TRIM(%s))
                          AND id <> %s
                    )
                    """,
                    [updates["email"], admin_id],
                )

                if cursor.fetchone()[0]:
                    raise ValidationError({
                        "email": "این ایمیل قبلاً ثبت شده است."
                    })

            # 4. Keep only fields that actually changed.
            actual_updates = {
                field: value
                for field, value in updates.items()
                if old_user[field] != value
            }

            # 5. Return without creating an unnecessary log.
            if not actual_updates:
                return {
                    "id": admin_id,
                    "username": old_user["username"],
                    "first_name": old_user["first_name"],
                    "last_name": old_user["last_name"],
                    "email": old_user["email"],
                }

            # 6. Update user information.
            set_clause = ", ".join(
                f"{field} = %s"
                for field in actual_updates
            )

            cursor.execute(
                f"""
                UPDATE public.users
                SET
                    {set_clause},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING
                    id,
                    username,
                    first_name,
                    last_name,
                    email,
                    role,
                    is_active,
                    must_change_password,
                    created_at,
                    updated_at
                """,
                [*actual_updates.values(), admin_id],
            )

            updated_user = _row_to_dict(
                cursor,
                cursor.fetchone(),
            )

            # 7. Build before/after changes.
            changes = {
                field: {
                    "old": old_user[field],
                    "new": updated_user[field],
                }
                for field in actual_updates
            }

            # 8. Record administrator update.
            log_activity(
                cursor=cursor,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
                action="ORGANIZATION_ADMIN_UPDATED",
                entity_type="USER",
                entity_id=admin_id,
                organization_id=organization_id,
                changes=changes,
            )

            return updated_user

def update_organization_admin_status(
    *,
    organization_id,
    admin_id,
    is_active,
    actor_user_id,
    actor_role,
):
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    om.id,
                    om.user_id,
                    om.is_active,
                    u.username
                FROM organization_memberships om
                JOIN users u ON u.id = om.user_id
                WHERE
                    om.organization_id = %s
                    AND om.user_id = %s
                    AND u.role = 'ORGANIZATION_ADMIN'
                FOR UPDATE OF om
                """,
                [organization_id, admin_id],
            )

            row = cursor.fetchone()

            if not row:
                raise NotFound("ادمین موردنظر در این سازمان یافت نشد.")

            membership_id, user_id, old_status, username = row

            # اگر وضعیت تغییری نکرده باشد، رویداد ثبت نمی‌کنیم.
            if old_status == is_active:
                return {
                    "membership_id": membership_id,
                    "user_id": user_id,
                    "username": username,
                    "organization_id": organization_id,
                    "is_active": old_status,
                }

            cursor.execute(
                """
                UPDATE organization_memberships
                SET
                    is_active = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING
                    id,
                    organization_id,
                    user_id,
                    membership_role,
                    is_active,
                    assigned_by,
                    created_at,
                    updated_at
                """,
                [is_active, membership_id],
            )

            updated_membership = _row_to_dict(
                cursor,
                cursor.fetchone(),
            )

            log_activity(
                cursor=cursor,
                actor_user_id=actor_user_id,
                actor_role=actor_role,
                action="ORGANIZATION_ADMIN_STATUS_CHANGED",
                entity_type="ORGANIZATION_MEMBERSHIP",
                entity_id=membership_id,
                organization_id=organization_id,
                changes={
                    "is_active": {
                        "old": old_status,
                        "new": is_active,
                    }
                },
            )

            return updated_membership



def get_organization_distribution():
    """
    Return organization distribution and organization administrator counts.
    Uses raw SQL without Django ORM.
    """

    with connection.cursor() as cursor:
        # 1. Retrieve organization distribution by type.
        cursor.execute("""
            WITH organization_types AS (
                SELECT *
                FROM (
                    VALUES
                        ('UNIVERSITY'),
                        ('PRIVATE_OPERATOR'),
                        ('INDIVIDUAL_OWNER')
                ) AS types(organization_type)
            ),
            organization_counts AS (
                SELECT
                    organization_type,
                    COUNT(*) AS total_count,
                    COUNT(*) FILTER (
                        WHERE is_active = TRUE
                    ) AS active_count,
                    COUNT(*) FILTER (
                        WHERE is_active = FALSE
                    ) AS inactive_count
                FROM public.organizations
                GROUP BY organization_type
            )
            SELECT
                types.organization_type,
                COALESCE(counts.total_count, 0),
                COALESCE(counts.active_count, 0),
                COALESCE(counts.inactive_count, 0)
            FROM organization_types types
            LEFT JOIN organization_counts counts
                ON counts.organization_type = types.organization_type
            ORDER BY types.organization_type;
        """)

        rows = cursor.fetchall()

        # 2. Count unique organization administrators.
        cursor.execute("""
            WITH manager_access AS (
                SELECT
                    u.id AS user_id,
                    BOOL_OR(
                        u.is_active = TRUE
                        AND om.is_active = TRUE
                        AND o.is_active = TRUE
                    ) AS has_active_access
                FROM public.users u
                INNER JOIN public.organization_memberships om
                    ON om.user_id = u.id
                INNER JOIN public.organizations o
                    ON o.id = om.organization_id
                WHERE u.role = 'ORGANIZATION_ADMIN'
                  AND om.membership_role = 'ADMIN'
                GROUP BY u.id
            )
            SELECT
                COUNT(*) AS total_count,
                COUNT(*) FILTER (
                    WHERE has_active_access = TRUE
                ) AS active_count,
                COUNT(*) FILTER (
                    WHERE has_active_access = FALSE
                ) AS inactive_count
            FROM manager_access;
        """)

        manager_row = cursor.fetchone()

    # 3. Prepare organization distribution.
    distribution = []

    total_organizations = 0
    active_organizations = 0
    inactive_organizations = 0

    for row in rows:
        organization_type = row[0]
        total_count = int(row[1])
        active_count = int(row[2])
        inactive_count = int(row[3])

        total_organizations += total_count
        active_organizations += active_count
        inactive_organizations += inactive_count

        distribution.append({
            "organization_type": organization_type,
            "count": total_count,
            "active_count": active_count,
            "inactive_count": inactive_count,
        })

    # 4. Calculate organization percentages.
    for item in distribution:
        item["percentage"] = (
            round(item["count"] * 100 / total_organizations, 2)
            if total_organizations > 0
            else 0
        )

    # 5. Return combined dashboard statistics.
    return {
        "total_organizations": total_organizations,
        "active_organizations": active_organizations,
        "inactive_organizations": inactive_organizations,
        "total_organization_admins": int(manager_row[0]),
        "active_organization_admins": int(manager_row[1]),
        "inactive_organization_admins": int(manager_row[2]),
        "distribution": distribution,
    }


def get_super_admin_activity_logs(*, page=1, page_size=20):
    """
    Retrieve recent SUPER_ADMIN activities with pagination.
    Uses raw SQL without Django ORM.
    """

    # 1. Validate pagination parameters.
    if page < 1:
        raise ValueError("Page must be greater than zero.")

    if not 1 <= page_size <= 100:
        raise ValueError(
            "Page size must be between 1 and 100."
        )

    # 2. Calculate offset.
    offset = (page - 1) * page_size

    with connection.cursor() as cursor:

        # 3. Count total SUPER_ADMIN activities.
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM public.activity_logs
            WHERE actor_role = 'SUPER_ADMIN'
            """
        )

        total_count = cursor.fetchone()[0]

        # 4. Retrieve current page.
        cursor.execute(
            """
            SELECT
                al.id,
                al.actor_user_id,
                u.username AS actor_username,
                u.first_name AS actor_first_name,
                u.last_name AS actor_last_name,
                al.actor_role,
                al.action,
                al.entity_type,
                al.entity_id,
                al.organization_id,
                o.name AS organization_name,
                al.changes,
                al.created_at

            FROM public.activity_logs al

            INNER JOIN public.users u
                ON u.id = al.actor_user_id

            LEFT JOIN public.organizations o
                ON o.id = al.organization_id

            WHERE al.actor_role = 'SUPER_ADMIN'

            ORDER BY
                al.created_at DESC,
                al.id DESC

            LIMIT %s
            OFFSET %s
            """,
            [page_size, offset],
        )

        rows = cursor.fetchall()

        activities = [
            _row_to_dict(cursor, row)
            for row in rows
        ]

    # 5. Calculate pagination metadata.
    total_pages = (
        (total_count + page_size - 1) // page_size
    )

    return {
        "count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "next_page": (
            page + 1 if page < total_pages else None
        ),
        "previous_page": (
            page - 1 if 1 < page <= total_pages else None
        ),
        "activities": activities,
    }

def get_organization_dashboard_stats(*, organization_id):
    """
    Retrieve dashboard statistics for one organization.
    Uses raw SQL and never includes data from other organizations.
    """

    with connection.cursor() as cursor:
        cursor.execute(
            """
            WITH organization AS (
                SELECT
                    id,
                    name,
                    organization_type,
                    is_active
                FROM public.organizations
                WHERE id = %s
            ),

            student_stats AS (
                SELECT
                    COUNT(*) AS total_registered_students,

                    COUNT(*) FILTER (
                        WHERE sr.verification_status = 'VERIFIED'
                    ) AS verified_students,

                    COUNT(*) FILTER (
                        WHERE sr.verification_status = 'PENDING'
                    ) AS pending_verification_students,

                    COUNT(*) FILTER (
                        WHERE sr.verification_status = 'REVOKED'
                    ) AS revoked_students,

                    COUNT(*) FILTER (
                        WHERE sr.verification_status = 'VERIFIED'
                          AND u.is_active = TRUE
                    ) AS active_students,

                    COUNT(*) FILTER (
                        WHERE sr.verification_status = 'VERIFIED'
                          AND u.is_active = FALSE
                    ) AS blocked_students

                FROM public.student_registry sr

                LEFT JOIN public.users u
                    ON u.id = sr.user_id

                WHERE sr.organization_id = (
                    SELECT id FROM organization
                )
            ),

            block_stats AS (
                SELECT
                    COUNT(*) AS total_blocks,

                    COUNT(*) FILTER (
                        WHERE is_active = TRUE
                    ) AS active_blocks

                FROM public.blocks

                WHERE organization_id = (
                    SELECT id FROM organization
                )
            ),

            room_stats AS (
                SELECT
                    COUNT(*) AS total_rooms,

                    COUNT(*) FILTER (
                        WHERE r.is_active = TRUE
                          AND b.is_active = TRUE
                    ) AS active_rooms

                FROM public.rooms r

                INNER JOIN public.blocks b
                    ON b.id = r.block_id

                WHERE b.organization_id = (
                    SELECT id FROM organization
                )
            ),

            bed_stats AS (
                SELECT
                    COUNT(*) AS total_beds,

                    COUNT(*) FILTER (
                        WHERE bd.is_active = TRUE
                          AND r.is_active = TRUE
                          AND b.is_active = TRUE
                    ) AS active_beds,

                    COUNT(*) FILTER (
                        WHERE bd.is_active = TRUE
                          AND r.is_active = TRUE
                          AND b.is_active = TRUE
                          AND EXISTS (
                              SELECT 1
                              FROM public.bed_reservations br
                              WHERE br.bed_id = bd.id
                                AND br.status = 'APPROVED'
                                AND br.start_date <= CURRENT_DATE
                                AND (
                                    br.end_date IS NULL
                                    OR br.end_date > CURRENT_DATE
                                )
                          )
                    ) AS occupied_beds

                FROM public.beds bd

                INNER JOIN public.rooms r
                    ON r.id = bd.room_id

                INNER JOIN public.blocks b
                    ON b.id = r.block_id

                WHERE b.organization_id = (
                    SELECT id FROM organization
                )
            ),

            reservation_stats AS (
                SELECT
                    COUNT(*) AS total_reservations,

                    COUNT(*) FILTER (
                        WHERE br.status = 'PENDING'
                    ) AS pending_reservations,

                    COUNT(*) FILTER (
                        WHERE br.status = 'APPROVED'
                    ) AS approved_reservations,

                    COUNT(*) FILTER (
                        WHERE br.status = 'REJECTED'
                    ) AS rejected_reservations,

                    COUNT(*) FILTER (
                        WHERE br.status = 'CANCELLED'
                    ) AS cancelled_reservations,

                    COUNT(*) FILTER (
                        WHERE br.status = 'COMPLETED'
                    ) AS completed_reservations

                FROM public.bed_reservations br

                INNER JOIN public.beds bd
                    ON bd.id = br.bed_id

                INNER JOIN public.rooms r
                    ON r.id = bd.room_id

                INNER JOIN public.blocks b
                    ON b.id = r.block_id

                WHERE b.organization_id = (
                    SELECT id FROM organization
                )
            ),

            relocation_stats AS (
                SELECT
                    COUNT(*) AS total_relocation_requests,

                    COUNT(*) FILTER (
                        WHERE lr.status = 'PENDING'
                    ) AS pending_relocation_requests,

                    COUNT(*) FILTER (
                        WHERE lr.status = 'WAITING_STUDENT'
                    ) AS waiting_student_relocation_requests,

                    COUNT(*) FILTER (
                        WHERE lr.status = 'APPROVED'
                    ) AS approved_relocation_requests,

                    COUNT(*) FILTER (
                        WHERE lr.status = 'REJECTED'
                    ) AS rejected_relocation_requests,

                    COUNT(*) FILTER (
                        WHERE lr.status = 'CANCELLED'
                    ) AS cancelled_relocation_requests

                FROM public.relocation_requests lr

                INNER JOIN public.bed_reservations br
                    ON br.id = lr.current_reservation_id

                INNER JOIN public.beds current_bed
                    ON current_bed.id = br.bed_id

                INNER JOIN public.rooms current_room
                    ON current_room.id = current_bed.room_id

                INNER JOIN public.blocks current_block
                    ON current_block.id = current_room.block_id

                INNER JOIN public.beds target_bed
                    ON target_bed.id = lr.requested_bed_id

                INNER JOIN public.rooms target_room
                    ON target_room.id = target_bed.room_id

                INNER JOIN public.blocks target_block
                    ON target_block.id = target_room.block_id

                WHERE current_block.organization_id = (
                    SELECT id FROM organization
                )
                  AND target_block.organization_id = (
                    SELECT id FROM organization
                )
            ),

            review_stats AS (
                SELECT

                    (
                        SELECT COUNT(*)
                        FROM public.room_reviews rr

                        INNER JOIN public.bed_reservations br
                            ON br.id = rr.reservation_id

                        INNER JOIN public.beds bd
                            ON bd.id = br.bed_id

                        INNER JOIN public.rooms r
                            ON r.id = bd.room_id

                        INNER JOIN public.blocks b
                            ON b.id = r.block_id

                        WHERE b.organization_id = (
                            SELECT id FROM organization
                        )
                          AND rr.status = 'PENDING'
                    ) AS pending_room_reviews,

                    (
                        SELECT COUNT(*)
                        FROM public.student_reviews srw

                        INNER JOIN public.bed_reservations reviewer_br
                            ON reviewer_br.id = srw.reviewer_reservation_id

                        INNER JOIN public.beds bd
                            ON bd.id = reviewer_br.bed_id

                        INNER JOIN public.rooms r
                            ON r.id = bd.room_id

                        INNER JOIN public.blocks b
                            ON b.id = r.block_id

                        WHERE b.organization_id = (
                            SELECT id FROM organization
                        )
                          AND srw.status = 'PENDING'
                    ) AS pending_student_reviews,

                    (
                        SELECT COUNT(*)
                        FROM public.room_reviews rr

                        INNER JOIN public.bed_reservations br
                            ON br.id = rr.reservation_id

                        INNER JOIN public.beds bd
                            ON bd.id = br.bed_id

                        INNER JOIN public.rooms r
                            ON r.id = bd.room_id

                        INNER JOIN public.blocks b
                            ON b.id = r.block_id

                        WHERE b.organization_id = (
                            SELECT id FROM organization
                        )
                          AND rr.status = 'PUBLISHED'
                    ) AS published_room_reviews,

                    COALESCE(
                        (
                            SELECT ROUND(AVG(rr.rating)::numeric, 2)
                            FROM public.room_reviews rr

                            INNER JOIN public.bed_reservations br
                                ON br.id = rr.reservation_id

                            INNER JOIN public.beds bd
                                ON bd.id = br.bed_id

                            INNER JOIN public.rooms r
                                ON r.id = bd.room_id

                            INNER JOIN public.blocks b
                                ON b.id = r.block_id

                            WHERE b.organization_id = (
                                SELECT id FROM organization
                            )
                              AND rr.status = 'PUBLISHED'
                        ),
                        0
                    ) AS published_room_average_rating
            ),

            task_stats AS (
                SELECT
                    COUNT(*) AS total_tasks,

                    COUNT(*) FILTER (
                        WHERE rt.status = 'PENDING'
                    ) AS pending_tasks,

                    COUNT(*) FILTER (
                        WHERE rt.status = 'IN_PROGRESS'
                    ) AS in_progress_tasks,

                    COUNT(*) FILTER (
                        WHERE rt.status IN ('PENDING', 'IN_PROGRESS')
                    ) AS open_tasks,

                    COUNT(*) FILTER (
                        WHERE rt.status IN ('PENDING', 'IN_PROGRESS')
                          AND rt.due_at IS NOT NULL
                          AND rt.due_at < CURRENT_TIMESTAMP
                    ) AS overdue_tasks

                FROM public.room_tasks rt

                INNER JOIN public.rooms r
                    ON r.id = rt.room_id

                INNER JOIN public.blocks b
                    ON b.id = r.block_id

                WHERE b.organization_id = (
                    SELECT id FROM organization
                )
            )

            SELECT
                o.id AS organization_id,
                o.name AS organization_name,
                o.organization_type,
                o.is_active AS organization_is_active,

                ss.total_registered_students,
                ss.verified_students,
                ss.pending_verification_students,
                ss.revoked_students,
                ss.active_students,
                ss.blocked_students,

                bs.total_blocks,
                bs.active_blocks,

                rs.total_rooms,
                rs.active_rooms,

                beds.total_beds,
                beds.active_beds,
                beds.occupied_beds,

                reservations.total_reservations,
                reservations.pending_reservations,
                reservations.approved_reservations,
                reservations.rejected_reservations,
                reservations.cancelled_reservations,
                reservations.completed_reservations,

                relocations.total_relocation_requests,
                relocations.pending_relocation_requests,
                relocations.waiting_student_relocation_requests,
                relocations.approved_relocation_requests,
                relocations.rejected_relocation_requests,
                relocations.cancelled_relocation_requests,

                reviews.pending_room_reviews,
                reviews.pending_student_reviews,
                reviews.published_room_reviews,
                reviews.published_room_average_rating,

                tasks.total_tasks,
                tasks.pending_tasks,
                tasks.in_progress_tasks,
                tasks.open_tasks,
                tasks.overdue_tasks

            FROM organization o

            CROSS JOIN student_stats ss
            CROSS JOIN block_stats bs
            CROSS JOIN room_stats rs
            CROSS JOIN bed_stats beds
            CROSS JOIN reservation_stats reservations
            CROSS JOIN relocation_stats relocations
            CROSS JOIN review_stats reviews
            CROSS JOIN task_stats tasks
            """,
            [organization_id],
        )

        row = cursor.fetchone()

        if row is None:
            raise NotFound("مجموعه موردنظر پیدا نشد.")

        data = _row_to_dict(cursor, row)

    def number(field):
        return int(data[field] or 0)

    # Bed occupancy calculations.
    active_beds = number("active_beds")
    occupied_beds = number("occupied_beds")

    available_beds = max(
        active_beds - occupied_beds,
        0,
    )

    occupancy_rate = (
        round(
            occupied_beds * 100 / active_beds,
            2,
        )
        if active_beds > 0
        else 0
    )

    # Pending review calculations.
    pending_reviews = (
        number("pending_room_reviews")
        + number("pending_student_reviews")
    )

    return {
        "organization": {
            "id": number("organization_id"),
            "name": data["organization_name"],
            "type": data["organization_type"],
            "is_active": data["organization_is_active"],
        },

        "students": {
            "total_registered": number(
                "total_registered_students"
            ),
            "verified": number("verified_students"),
            "active": number("active_students"),
            "blocked": number("blocked_students"),
            "pending_verification": number(
                "pending_verification_students"
            ),
            "revoked": number("revoked_students"),
        },

        "infrastructure": {
            "blocks": {
                "total": number("total_blocks"),
                "active": number("active_blocks"),
            },

            "rooms": {
                "total": number("total_rooms"),
                "active": number("active_rooms"),
            },

            "beds": {
                "total": number("total_beds"),
                "active": active_beds,
                "occupied": occupied_beds,
                "available": available_beds,
                "occupancy_rate_percent": occupancy_rate,
            },
        },

        "reservations": {
            "total": number("total_reservations"),
            "pending": number("pending_reservations"),
            "approved": number("approved_reservations"),
            "rejected": number("rejected_reservations"),
            "cancelled": number("cancelled_reservations"),
            "completed": number("completed_reservations"),
        },

        "relocation_requests": {
            "total": number("total_relocation_requests"),
            "pending": number("pending_relocation_requests"),
            "waiting_for_student": number(
                "waiting_student_relocation_requests"
            ),
            "approved": number("approved_relocation_requests"),
            "rejected": number("rejected_relocation_requests"),
            "cancelled": number("cancelled_relocation_requests"),
        },

        "reviews": {
            "pending_room": number("pending_room_reviews"),
            "pending_student": number("pending_student_reviews"),
            "pending_total": pending_reviews,
            "published_room_count": number(
                "published_room_reviews"
            ),
            "published_room_average_rating": float(
                data["published_room_average_rating"] or 0
            ),
        },

        "tasks": {
            "total": number("total_tasks"),
            "pending": number("pending_tasks"),
            "in_progress": number("in_progress_tasks"),
            "open": number("open_tasks"),
            "overdue": number("overdue_tasks"),
        },
    }
           
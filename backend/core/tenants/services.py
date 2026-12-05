from django.db import connection, transaction
from django.contrib.auth.hashers import make_password

from rest_framework.exceptions import NotFound, ValidationError

def _row_to_dict(cursor, row):
    """
    Convert a database row into a dictionary.
    """
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def create_organization(*, data, created_by):
    """
    Create a new organization using raw SQL.
    """

    with transaction.atomic():
        with connection.cursor() as cursor:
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

            return _row_to_dict(cursor, row)


def get_organizations():
    """
    Retrieve all organizations using raw SQL.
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
            ORDER BY created_at DESC, id DESC
            """
        )

        rows = cursor.fetchall()

        return [
            _row_to_dict(cursor, row)
            for row in rows
        ]

def create_organization_admin(
    *,
    organization_id,
    data,
    assigned_by,
):
    """
    Create an organization administrator and assign them
    to the requested organization using raw SQL.
    """

    national_id = data["national_id"]

    # Hash the national ID as the temporary password.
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
                raise NotFound(
                    "مجموعه موردنظر پیدا نشد."
                )

            if not organization[1]:
                raise ValidationError(
                    "امکان ایجاد مدیر برای مجموعه غیرفعال وجود ندارد."
                )

            # 2. Check username and email uniqueness.
            cursor.execute(
                """
                SELECT
                    EXISTS (
                        SELECT 1
                        FROM public.users
                        WHERE LOWER(TRIM(username)) =
                              LOWER(TRIM(%s))
                    ),
                    EXISTS (
                        SELECT 1
                        FROM public.users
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

            # 3. Create user account.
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

            # 4. Assign user to organization.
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

            # 5. Prepare response data.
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


def update_organization(*, organization_id, data):
    """
    Partially update an organization using raw SQL.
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
            "حداقل یک فیلد برای ویرایش باید ارسال شود."
        )

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Check organization existence and lock its row.
            cursor.execute(
                """
                SELECT id
                FROM public.organizations
                WHERE id = %s
                FOR UPDATE
                """,
                [organization_id],
            )

            if cursor.fetchone() is None:
                raise NotFound(
                    "مجموعه موردنظر پیدا نشد."
                )

            # 2. Build update query using allowed fields only.
            set_clause = ", ".join(
                f"{field} = %s"
                for field in updates
            )

            query = f"""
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
            """

            cursor.execute(
                query,
                [*updates.values(), organization_id],
            )

            row = cursor.fetchone()

            return _row_to_dict(cursor, row)


def update_organization_status(*, organization_id, is_active):
    """
    Activate or deactivate an organization using raw SQL.
    """

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Check organization existence and lock its record.
            cursor.execute(
                """
                SELECT id
                FROM public.organizations
                WHERE id = %s
                FOR UPDATE
                """,
                [organization_id],
            )

            if cursor.fetchone() is None:
                raise NotFound(
                    "مجموعه موردنظر پیدا نشد."
                )

            # 2. Update organization status.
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
                    updated_at
                """,
                [is_active, organization_id],
            )

            row = cursor.fetchone()

            return _row_to_dict(cursor, row)


def update_organization_admin(
    *,
    organization_id,
    admin_id,
    data,
):
    """
    Update an organization administrator's account information.
    Only an administrator assigned to the specified organization
    can be updated through this operation.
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

            # 1. Verify membership and lock the records.
            cursor.execute(
                """
                SELECT
                    u.id,
                    u.username,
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

            existing_user = cursor.fetchone()

            if existing_user is None:
                raise NotFound(
                    "مدیر موردنظر در این مجموعه پیدا نشد."
                )

            # 2. Check username uniqueness.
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
                        "username": (
                            "این نام کاربری قبلاً ثبت شده است."
                        )
                    })

            # 3. Check email uniqueness.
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
                        "email": (
                            "این ایمیل قبلاً ثبت شده است."
                        )
                    })

            # 4. Update allowed user fields.
            set_clause = ", ".join(
                f"{field} = %s"
                for field in updates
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
                [*updates.values(), admin_id],
            )

            updated_user = cursor.fetchone()

            return _row_to_dict(cursor, updated_user)


def update_organization_admin_status(
    *,
    organization_id,
    admin_id,
    is_active,
):
    """
    Activate or deactivate an administrator's membership
    in a specific organization using raw SQL.
    """

    with transaction.atomic():
        with connection.cursor() as cursor:

            # 1. Find and lock the administrator membership.
            cursor.execute(
                """
                SELECT
                    om.id,
                    om.organization_id,
                    om.user_id
                FROM public.organization_memberships om
                INNER JOIN public.users u
                    ON u.id = om.user_id
                WHERE om.organization_id = %s
                  AND u.id = %s
                  AND u.role = 'ORGANIZATION_ADMIN'
                FOR UPDATE OF om
                """,
                [organization_id, admin_id],
            )

            membership = cursor.fetchone()

            if membership is None:
                raise NotFound(
                    "مدیر موردنظر در این مجموعه پیدا نشد."
                )

            # 2. Update membership status only.
            cursor.execute(
                """
                UPDATE public.organization_memberships
                SET
                    is_active = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING
                    id AS membership_id,
                    organization_id,
                    user_id,
                    membership_role,
                    is_active,
                    assigned_by,
                    created_at,
                    updated_at
                """,
                [is_active, membership[0]],
            )

            row = cursor.fetchone()

            return _row_to_dict(cursor, row)

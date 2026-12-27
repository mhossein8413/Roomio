import hmac

from django.contrib.auth.hashers import check_password, make_password
from django.db import connection, transaction

from rest_framework.exceptions import AuthenticationFailed, ValidationError

from accounts.authentication import (
    SQLUser,
    get_must_complete_profile,
)
from accounts.security import (
    hash_national_id,
    normalize_national_id,
)

def invalid_credentials():
    return AuthenticationFailed(
        "نام کاربری یا رمز عبور اشتباه است.",
        code="invalid_credentials",
    )


def authenticate_user(
    *,
    password: str,
    username: str | None = None,
    email: str | None = None,
) -> SQLUser:
    """
    Authenticate SUPER_ADMIN, ORGANIZATION_ADMIN and STUDENT
    using raw SQL without Django ORM.
    """

    # 1. Exactly one identifier must be provided.
    if bool(username) == bool(email):
        raise ValueError(
            "Exactly one of username or email must be provided."
        )

    student_username = None

    # 2. Prepare student username using HMAC national ID.
    if username is not None:
        username = username.strip()

        try:
            student_username = (
                "STU:" + hash_national_id(username)
            )
        except ValueError:
            # Identifier may belong to a manager.
            pass

    if email is not None:
        email = email.strip().lower()

    # 3. Lock and retrieve account.
    with transaction.atomic():

        with connection.cursor() as cursor:

            if username is not None:

                if student_username is not None:
                    cursor.execute(
                        """
                        SELECT
                            u.id,
                            u.username,
                            u.first_name,
                            u.last_name,
                            u.email,
                            u.password_hash,
                            u.role,
                            u.is_active,
                            u.must_change_password,

                            EXISTS (
                                SELECT 1
                                FROM public.organization_memberships om
                                WHERE om.user_id = u.id
                                  AND om.is_active = TRUE
                            ) AS has_active_membership

                        FROM public.users u

                        WHERE (
                            u.role IN (
                                'SUPER_ADMIN',
                                'ORGANIZATION_ADMIN'
                            )
                            AND LOWER(TRIM(u.username))
                                = LOWER(TRIM(%s))
                        )
                        OR (
                            u.role = 'STUDENT'
                            AND u.username = %s
                        )

                        FOR UPDATE OF u
                        """,
                        [username, student_username],
                    )

                else:
                    cursor.execute(
                        """
                        SELECT
                            u.id,
                            u.username,
                            u.first_name,
                            u.last_name,
                            u.email,
                            u.password_hash,
                            u.role,
                            u.is_active,
                            u.must_change_password,

                            EXISTS (
                                SELECT 1
                                FROM public.organization_memberships om
                                WHERE om.user_id = u.id
                                  AND om.is_active = TRUE
                            ) AS has_active_membership

                        FROM public.users u

                        WHERE u.role IN (
                            'SUPER_ADMIN',
                            'ORGANIZATION_ADMIN'
                        )
                        AND LOWER(TRIM(u.username))
                            = LOWER(TRIM(%s))

                        FOR UPDATE OF u
                        """,
                        [username],
                    )

            else:
                cursor.execute(
                    """
                    SELECT
                        u.id,
                        u.username,
                        u.first_name,
                        u.last_name,
                        u.email,
                        u.password_hash,
                        u.role,
                        u.is_active,
                        u.must_change_password,

                        EXISTS (
                            SELECT 1
                            FROM public.organization_memberships om
                            WHERE om.user_id = u.id
                              AND om.is_active = TRUE
                        ) AS has_active_membership

                    FROM public.users u

                    WHERE LOWER(TRIM(u.email)) = %s

                    FOR UPDATE OF u
                    """,
                    [email],
                )

            users = cursor.fetchall()

        # 4. Reject missing or ambiguous accounts.
        if len(users) != 1:
            raise invalid_credentials()

        (
            user_id,
            db_username,
            first_name,
            last_name,
            db_email,
            password_hash,
            role,
            is_active,
            must_change_password,
            has_active_membership,
        ) = users[0]

        # 5. Validate role.
        if role not in (
            "SUPER_ADMIN",
            "ORGANIZATION_ADMIN",
            "STUDENT",
        ):
            raise AuthenticationFailed(
                "نقش حساب کاربری معتبر نیست.",
                code="invalid_user_role",
            )

        # 6. Handle administrator accounts.
        if role in ("SUPER_ADMIN", "ORGANIZATION_ADMIN"):

            if not is_active:
                raise AuthenticationFailed(
                    "حساب کاربری غیرفعال است.",
                    code="user_inactive",
                )

            if (
                role == "ORGANIZATION_ADMIN"
                and not has_active_membership
            ):
                raise AuthenticationFailed(
                    "مدیر به هیچ مجموعه فعالی دسترسی ندارد.",
                    code="no_active_membership",
                )

            if not check_password(password, password_hash):
                raise invalid_credentials()

        # 7. Handle student accounts.
        elif role == "STUDENT":

            # Retrieve all registry records linked to this student.
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        national_id_hash,
                        verification_status

                    FROM public.student_registry

                    WHERE user_id = %s

                    ORDER BY id

                    FOR UPDATE
                    """,
                    [user_id],
                )

                registry_records = cursor.fetchall()

            # A student must have at least one valid registry record.
            if not registry_records:
                raise invalid_credentials()

            valid_records = [
                record
                for record in registry_records
                if record[2] == "VERIFIED"
            ]

            # FIRST LOGIN
            if not is_active:

                if not must_change_password:
                    raise AuthenticationFailed(
                        "حساب کاربری غیرفعال است.",
                        code="user_inactive",
                    )

                pending_records = [
                    record
                    for record in registry_records
                    if record[2] == "PENDING"
                ]

                if not pending_records:
                    raise invalid_credentials()

                # National ID is the temporary password.
                try:
                    initial_national_id = normalize_national_id(
                        password
                    )

                    expected_hash = hash_national_id(
                        initial_national_id
                    )

                except ValueError:
                    raise invalid_credentials()

                # Verify the temporary password.
                if not check_password(
                    initial_national_id,
                    password_hash,
                ):
                    raise invalid_credentials()

                # Verify the stored national ID hash.
                if not hmac.compare_digest(
                    db_username,
                    "STU:" + expected_hash,
                ):
                    raise invalid_credentials()

                matching_pending_records = [
                    record
                    for record in pending_records
                    if hmac.compare_digest(
                        record[1].strip(),
                        expected_hash,
                    )
                ]

                if not matching_pending_records:
                    raise invalid_credentials()

                # Activate matching registry records.
                with connection.cursor() as cursor:

                    cursor.execute(
                        """
                        UPDATE public.student_registry

                        SET
                            verification_status = 'VERIFIED',
                            claimed_at = CURRENT_TIMESTAMP,
                            updated_at = CURRENT_TIMESTAMP

                        WHERE user_id = %s
                          AND verification_status = 'PENDING'
                          AND national_id_hash = %s
                        """,
                        [user_id, expected_hash],
                    )

                    if cursor.rowcount == 0:
                        raise invalid_credentials()

                    # Activate student account.
                    cursor.execute(
                        """
                        UPDATE public.users

                        SET
                            is_active = TRUE,
                            last_login_at = CURRENT_TIMESTAMP,
                            updated_at = CURRENT_TIMESTAMP

                        WHERE id = %s
                        """,
                        [user_id],
                    )

                is_active = True

            # NORMAL LOGIN OR FIRST LOGIN AFTER ACTIVATION
            else:

                if not valid_records:
                    raise AuthenticationFailed(
                        "مجوز دانشجویی فعالی برای این حساب وجود ندارد.",
                        code="student_access_revoked",
                    )

                if not check_password(password, password_hash):
                    raise invalid_credentials()

            # must_change_password remains TRUE until password changes.

        # 8. Update last login for administrators.
        if role != "STUDENT" or is_active:
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    UPDATE public.users
                    SET
                        last_login_at = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = %s
                    """,
                    [user_id],
                )

        # 9. Return lightweight SQL user.
        return SQLUser(
                user_id=user_id,
                username=db_username,
                first_name=first_name,
                last_name=last_name,
                email=db_email,
                role=role,
                is_active=is_active,
                must_change_password=must_change_password,
                must_complete_profile=get_must_complete_profile(
                    user_id=user_id,
                    role=role,),)

def change_user_password(*, user_id, current_password, new_password):
    with transaction.atomic():
        with connection.cursor() as cursor:
            # دریافت رمز فعلی و قفل‌کردن رکورد تا پایان تراکنش
            cursor.execute(
                """
                SELECT password_hash, is_active
                FROM public.users
                WHERE id = %s
                FOR UPDATE
                """,
                [user_id],
            )

            user = cursor.fetchone()

            if user is None:
                raise AuthenticationFailed(
                    "حساب کاربری پیدا نشد.",
                    code="user_not_found",
                )

            password_hash, is_active = user

            if not is_active:
                raise AuthenticationFailed(
                    "حساب کاربری غیرفعال است.",
                    code="user_inactive",
                )

            # بررسی رمز عبور فعلی
            if not check_password(current_password, password_hash):
                raise ValidationError({
                    "current_password": {
                        "message": "رمز عبور فعلی اشتباه است.",
                        "code": "current_password_invalid",
                    }
                })

            # هش‌کردن رمز جدید
            new_password_hash = make_password(new_password)

            # ثبت رمز جدید و برداشتن الزام تغییر رمز
            cursor.execute(
                """
                UPDATE public.users
                SET
                    password_hash = %s,
                    must_change_password = FALSE,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                [new_password_hash, user_id],
            )

    return True

def get_user_me_details(*, user_id):
    """
    Retrieve authenticated user information and role-specific context.
    Uses raw SQL without Django ORM.
    """

    with connection.cursor() as cursor:

        # 1. Retrieve common user information.
        cursor.execute(
            """
            SELECT
                id,
                username,
                first_name,
                last_name,
                email,
                role,
                is_active,
                must_change_password,
                email_verified_at,
                last_login_at,
                created_at

            FROM public.users

            WHERE id = %s
            """,
            [user_id],
        )

        user_row = cursor.fetchone()

        if user_row is None:
            raise AuthenticationFailed(
                "حساب کاربری پیدا نشد.",
                code="user_not_found",
            )

        (
            db_user_id,
            username,
            first_name,
            last_name,
            email,
            role,
            is_active,
            must_change_password,
            email_verified_at,
            last_login_at,
            created_at,
        ) = user_row

        # Do not expose the internal HMAC-based student username.
        public_username = (
            None if role == "STUDENT" else username
        )

        user_data = {
            "id": db_user_id,
            "username": public_username,
            "first_name": first_name,
            "last_name": last_name,
            "full_name": f"{first_name} {last_name}".strip(),
            "email": email,
            "role": role,
            "is_active": is_active,
            "must_change_password": must_change_password,
            "must_complete_profile": False,
            "avatar_url": None,
            "email_verified_at": email_verified_at,
            "last_login_at": last_login_at,
            "created_at": created_at,
        }

        # Stable role-specific response structure.
        context = {
            "student": None,
            "organization_admin": None,
            "super_admin": None,
        }

        capabilities = {
            "can_access_student_panel": False,
            "can_access_organization_panel": False,
            "can_access_super_admin_panel": False,
        }

        # 2. STUDENT context.
        if role == "STUDENT":

            cursor.execute(
                """
                SELECT
                    sr.id AS registry_id,
                    sr.organization_id,
                    sr.student_number,
                    sr.phone_number,
                    sr.verification_status,
                    sr.claimed_at,

                    o.name AS organization_name,
                    o.organization_type,
                    o.is_active AS organization_is_active,

                    sp.id AS student_profile_id,
                    sp.major,
                    sp.degree,
                    sp.entry_year,
                    sp.gender,
                    sp.father_name,
                    sp.birth_date,
                    sp.sibling_count,
                    sp.description,
                    sp.profile_image,

                    lp.sleep_schedule,
                    lp.cleanliness_sensitivity,
                    lp.noise_tolerance,
                    lp.study_habits,
                    lp.social_level,
                    lp.smoking_habit,
                    lp.is_completed AS lifestyle_is_completed,
                    lp.completed_at AS lifestyle_completed_at

                FROM public.student_registry sr

                INNER JOIN public.organizations o
                    ON o.id = sr.organization_id

                LEFT JOIN public.student_profiles sp
                    ON sp.user_id = sr.user_id

                LEFT JOIN public.lifestyle_profiles lp
                    ON lp.student_profile_id = sp.id

                WHERE sr.user_id = %s
                  AND sr.verification_status = 'VERIFIED'

                ORDER BY sr.created_at DESC, sr.id DESC
                """,
                [user_id],
            )

            columns = [
                column[0]
                for column in cursor.description
            ]

            rows = [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

            profile = None
            profile_completion = {
                "is_completed": False,
                "missing_fields": [
                    "profile.major",
                    "profile.degree",
                    "profile.entry_year",
                    "lifestyle.sleep_schedule",
                    "lifestyle.cleanliness_sensitivity",
                    "lifestyle.noise_tolerance",
                    "lifestyle.study_habits",
                    "lifestyle.social_level",
                    "lifestyle.smoking_habit",
                    "lifestyle.is_completed",
                ],
            }

            organizations = []
            registrations = []

            if rows:

                first = rows[0]

                # 3. Student academic and profile information.
                # Expose the student's profile image at the common /me user level
                # so the application shell can render the avatar without reading
                # role-specific nested context.
                user_data["avatar_url"] = first["profile_image"]

                profile = {
                    "id": first["student_profile_id"],
                    "major": first["major"],
                    "degree": first["degree"],
                    "entry_year": first["entry_year"],
                    "gender": first["gender"],
                    "father_name": first["father_name"],
                    "birth_date": first["birth_date"],
                    "sibling_count": first["sibling_count"],
                    "description": first["description"],
                    "profile_image": first["profile_image"],
                }

                # 4. Calculate profile completion.
                required_profile_fields = {
                    "profile.major": first["major"],
                    "profile.degree": first["degree"],
                    "profile.entry_year": first["entry_year"],
                    "lifestyle.sleep_schedule": first["sleep_schedule"],
                    "lifestyle.cleanliness_sensitivity": (
                        first["cleanliness_sensitivity"]
                    ),
                    "lifestyle.noise_tolerance": first["noise_tolerance"],
                    "lifestyle.study_habits": first["study_habits"],
                    "lifestyle.social_level": first["social_level"],
                    "lifestyle.smoking_habit": first["smoking_habit"],
                }

                missing_fields = [
                    field
                    for field, value in required_profile_fields.items()
                    if (
                        value is None
                        or (
                            isinstance(value, str)
                            and not value.strip()
                        )
                    )
                ]

                lifestyle_completed = (
                    first["lifestyle_is_completed"] is True
                    and first["lifestyle_completed_at"] is not None
                )

                if not lifestyle_completed:
                    missing_fields.append(
                        "lifestyle.is_completed"
                    )

                profile_completion = {
                    "is_completed": (
                        len(missing_fields) == 0
                    ),
                    "missing_fields": missing_fields,
                }

                # 5. All verified organization registrations.
                for row in rows:

                    registrations.append({
                        "registry_id": row["registry_id"],
                        "student_number": row["student_number"],
                        "phone_number": row["phone_number"],
                        "verification_status": (
                            row["verification_status"]
                        ),
                        "claimed_at": row["claimed_at"],
                    })

                    organizations.append({
                        "id": row["organization_id"],
                        "name": row["organization_name"],
                        "type": row["organization_type"],
                        "is_active": row["organization_is_active"],
                    })

            # This value must reflect the final database-backed completion
            # result, not the initial empty/default profile state above.
            user_data["must_complete_profile"] = not profile_completion[
                "is_completed"
            ]

            context["student"] = {
                "student_profile": profile,
                "profile_completion": profile_completion,
                "registrations": registrations,
                "organizations": organizations,
            }

            capabilities["can_access_student_panel"] = True

        # 6. ORGANIZATION_ADMIN context.
        elif role == "ORGANIZATION_ADMIN":

            cursor.execute(
                """
                SELECT
                    om.id AS membership_id,
                    om.membership_role,
                    om.is_active AS membership_is_active,
                    om.created_at AS membership_created_at,

                    o.id AS organization_id,
                    o.name AS organization_name,
                    o.organization_type,
                    o.description,
                    o.contact_phone,
                    o.contact_email,
                    o.address,
                    o.is_active AS organization_is_active

                FROM public.organization_memberships om

                INNER JOIN public.organizations o
                    ON o.id = om.organization_id

                WHERE om.user_id = %s

                ORDER BY om.created_at DESC, om.id DESC
                """,
                [user_id],
            )

            columns = [
                column[0]
                for column in cursor.description
            ]

            rows = [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

            organizations = []

            for row in rows:

                membership_is_active = (
                    row["membership_is_active"]
                )

                organization_is_active = (
                    row["organization_is_active"]
                )

                organizations.append({
                    "membership": {
                        "id": row["membership_id"],
                        "role": row["membership_role"],
                        "is_active": membership_is_active,
                        "created_at": row["membership_created_at"],
                    },

                    "organization": {
                        "id": row["organization_id"],
                        "name": row["organization_name"],
                        "type": row["organization_type"],
                        "description": row["description"],
                        "contact_phone": row["contact_phone"],
                        "contact_email": row["contact_email"],
                        "address": row["address"],
                        "is_active": organization_is_active,
                    },

                    "can_access": (
                        membership_is_active
                        and organization_is_active
                    ),
                })

            active_organizations = [
                item
                for item in organizations
                if item["can_access"]
            ]

            # Only define a primary organization when there is
            # exactly one active organization.
            primary_organization = (
                active_organizations[0]["organization"]
                if len(active_organizations) == 1
                else None
            )

            context["organization_admin"] = {
                "organizations": organizations,
                "active_organizations_count": len(
                    active_organizations
                ),
                "primary_organization": primary_organization,
            }

            capabilities["can_access_organization_panel"] = (
                len(active_organizations) > 0
            )

        # 7. SUPER_ADMIN context.
        elif role == "SUPER_ADMIN":

            context["super_admin"] = {
                "access_scope": "GLOBAL",
            }

            capabilities["can_access_super_admin_panel"] = True

        # 8. Return complete user context.
        return {
            "user": user_data,
            "context": context,
            "capabilities": capabilities,
        }
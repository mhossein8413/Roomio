import json

from django.db import connection
from rest_framework.exceptions import NotFound, PermissionDenied


def _row_to_dict(cursor, row):
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def _jsonb_array(value):
    if value is None:
        return []
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, list):
        return []
    return value


def get_student_current_room(*, user_id):
    """Return the authenticated student's current approved room stay.

    This service uses raw SQL only. The client cannot provide a student,
    reservation, room, or bed identifier; all records are resolved from the
    authenticated user's active account and current approved reservation.
    """

    with connection.cursor() as cursor:
        # 1. Resolve the student's current approved reservation and location.
        cursor.execute(
            """
            SELECT
                u.id AS user_id,
                sp.id AS student_profile_id,
                br.id AS reservation_id,
                br.start_date,
                br.end_date,
                br.status AS reservation_status,
                GREATEST(CURRENT_DATE - br.start_date, 0) AS stay_days,
                bd.id AS bed_id,
                bd.bed_number,
                r.id AS room_id,
                r.room_number,
                r.floor_number,
                b.id AS block_id,
                b.name AS block_name,
                b.organization_id,
                o.name AS organization_name
            FROM public.users u
            JOIN public.student_profiles sp
                ON sp.user_id = u.id
            JOIN LATERAL (
                SELECT
                    sr.organization_id,
                    sr.claimed_at,
                    sr.id
                FROM public.student_registry sr
                WHERE sr.user_id = u.id
                  AND sr.verification_status = 'VERIFIED'
                  AND sr.claimed_at IS NOT NULL
                ORDER BY sr.claimed_at DESC, sr.id DESC
                LIMIT 1
            ) registry ON TRUE
            JOIN public.organizations o
                ON o.id = registry.organization_id
            JOIN public.bed_reservations br
                ON br.student_profile_id = sp.id
            JOIN public.beds bd
                ON bd.id = br.bed_id
            JOIN public.rooms r
                ON r.id = bd.room_id
            JOIN public.blocks b
                ON b.id = r.block_id
               AND b.organization_id = registry.organization_id
            WHERE u.id = %s
              AND u.role = 'STUDENT'
              AND u.is_active = TRUE
              AND br.status = 'APPROVED'
              AND br.start_date <= CURRENT_DATE
              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
            ORDER BY br.start_date DESC, br.id DESC
            LIMIT 1
            """,
            [user_id],
        )
        current_row = cursor.fetchone()
        if current_row is None:
            # Distinguish invalid/unverified accounts from students who simply
            # do not have a currently active approved reservation.
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.users u
                    JOIN public.student_profiles sp ON sp.user_id = u.id
                    JOIN public.student_registry sr
                      ON sr.user_id = u.id
                     AND sr.verification_status = 'VERIFIED'
                     AND sr.claimed_at IS NOT NULL
                    WHERE u.id = %s
                      AND u.role = 'STUDENT'
                      AND u.is_active = TRUE
                )
                """,
                [user_id],
            )
            if not cursor.fetchone()[0]:
                raise PermissionDenied(
                    "حساب دانشجویی فعال و تأییدشده‌ای برای شما پیدا نشد."
                )
            raise NotFound("در حال حاضر اقامت فعال و تأییدشده‌ای برای شما ثبت نشده است.")

        current = _row_to_dict(cursor, current_row)
        room_id = current["room_id"]
        organization_id = current["organization_id"]

        # 2. Retrieve other students who currently have an approved stay
        #    in the same room. Historical and future reservations are excluded.
        cursor.execute(
            """
            SELECT
                u.id AS user_id,
                sp.id AS student_profile_id,
                u.first_name,
                u.last_name,
                sr.student_number,
                sp.major,
                sp.degree,
                sp.entry_year,
                sp.description,
                sp.profile_image,
                bd.id AS bed_id,
                bd.bed_number,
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
            JOIN public.student_profiles sp
                ON sp.id = br.student_profile_id
            JOIN public.users u
                ON u.id = sp.user_id
            JOIN public.beds bd
                ON bd.id = br.bed_id
            JOIN public.student_registry sr
                ON sr.user_id = u.id
               AND sr.organization_id = %s
               AND sr.verification_status = 'VERIFIED'
               AND sr.claimed_at IS NOT NULL
            LEFT JOIN public.lifestyle_profiles lp
                ON lp.student_profile_id = sp.id
            WHERE bd.room_id = %s
              AND sp.user_id <> %s
              AND u.role = 'STUDENT'
              AND u.is_active = TRUE
              AND br.status = 'APPROVED'
              AND br.start_date <= CURRENT_DATE
              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
            ORDER BY bd.bed_number, u.id
            """,
            [organization_id, room_id, user_id],
        )
        roommates = []
        for row in cursor.fetchall():
            roommate = _row_to_dict(cursor, row)
            roommates.append(
                {
                    "user_id": roommate["user_id"],
                    "student_profile_id": roommate["student_profile_id"],
                    "first_name": roommate["first_name"],
                    "last_name": roommate["last_name"],
                    "student_number": roommate["student_number"],
                    "major": roommate["major"],
                    "degree": roommate["degree"],
                    "entry_year": roommate["entry_year"],
                    "description": roommate["description"],
                    "profile_image": roommate["profile_image"],
                    "bed": {
                        "id": roommate["bed_id"],
                        "bed_number": roommate["bed_number"],
                    },
                    "lifestyle": {
                        "sleep_schedule": roommate["sleep_schedule"],
                        "cleanliness_sensitivity": roommate["cleanliness_sensitivity"],
                        "noise_tolerance": roommate["noise_tolerance"],
                        "study_habits": roommate["study_habits"],
                        "social_level": roommate["social_level"],
                        "guest_policy": roommate["guest_policy"],
                        "smoking_habit": roommate["smoking_habit"],
                        "sensitivities": _jsonb_array(roommate["sensitivities"]),
                        "interests": _jsonb_array(roommate["interests"]),
                    },
                }
            )

        # 3. Calculate room capacity and current occupancy.
        cursor.execute(
            """
            SELECT
                COUNT(DISTINCT bd.id) FILTER (WHERE bd.is_active = TRUE) AS capacity,
                COUNT(DISTINCT br.id) FILTER (
                    WHERE bd.is_active = TRUE
                      AND br.status = 'APPROVED'
                      AND br.start_date <= CURRENT_DATE
                      AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                ) AS occupied_beds
            FROM public.beds bd
            LEFT JOIN public.bed_reservations br
                ON br.bed_id = bd.id
            WHERE bd.room_id = %s
            """,
            [room_id],
        )
        capacity_row = cursor.fetchone()
        capacity = capacity_row[0] or 0
        occupied_beds = capacity_row[1] or 0

        # 4. Read only published room reviews for the room's rating summary.
        cursor.execute(
            """
            SELECT
                COUNT(rr.id) AS review_count,
                AVG(rr.rating)::numeric(4, 2) AS average_rating
            FROM public.room_reviews rr
            JOIN public.bed_reservations reviewed_reservation
                ON reviewed_reservation.id = rr.reservation_id
            JOIN public.beds reviewed_bed
                ON reviewed_bed.id = reviewed_reservation.bed_id
            WHERE reviewed_bed.room_id = %s
              AND rr.status = 'PUBLISHED'
            """,
            [room_id],
        )
        rating_row = cursor.fetchone()
        review_count, average_rating = rating_row

    start_date = current["start_date"]
    stay_days = current["stay_days"]

    return {
        "reservation": {
            "id": current["reservation_id"],
            "status": current["reservation_status"],
            "start_date": start_date,
            "end_date": current["end_date"],
        },
        "room": {
            "id": current["room_id"],
            "room_number": current["room_number"],
            "floor_number": current["floor_number"],
            "building": {
                "id": current["block_id"],
                "name": current["block_name"],
            },
            "organization": {
                "id": current["organization_id"],
                "name": current["organization_name"],
            },
            "capacity": capacity,
            "occupied_beds": occupied_beds,
        },
        "bed": {
            "id": current["bed_id"],
            "bed_number": current["bed_number"],
        },
        "stay": {
            "started_on": start_date,
            "days": stay_days,
        },
        "room_rating": {
            "count": review_count,
            "average": float(average_rating) if average_rating is not None else None,
        },
        "roommates": roommates,
    }

"""Student dashboard read model built with raw SQL."""

import json

from django.db import connection
from rest_framework.exceptions import PermissionDenied


def _normalize_json_array(value):
    """Normalize PostgreSQL JSON/JSONB values to a Python list for API output."""
    if value is None:
        return []

    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return []

    return value if isinstance(value, list) else []


def get_student_dashboard(*, user_id):
    """Return the student home-screen summary shown in the Roomio dashboard."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                u.id,
                u.first_name,
                u.last_name,
                sp.profile_image,
                sr.organization_id,
                o.name AS organization_name
            FROM public.users u
            JOIN public.student_profiles sp ON sp.user_id = u.id
            JOIN LATERAL (
                SELECT organization_id
                FROM public.student_registry
                WHERE user_id = u.id
                  AND verification_status = 'VERIFIED'
                  AND claimed_at IS NOT NULL
                ORDER BY claimed_at DESC, id DESC
                LIMIT 1
            ) sr ON TRUE
            JOIN public.organizations o
              ON o.id = sr.organization_id
             AND o.is_active = TRUE
            WHERE u.id = %s
              AND u.role = 'STUDENT'
              AND u.is_active = TRUE
            LIMIT 1
            """,
            [user_id],
        )
        user_row = cursor.fetchone()
        if user_row is None:
            raise PermissionDenied("حساب دانشجویی فعال و تأییدشده‌ای برای شما پیدا نشد.")

        (
            db_user_id,
            first_name,
            last_name,
            profile_image,
            organization_id,
            organization_name,
        ) = user_row

        cursor.execute(
            """
            SELECT
                br.id AS reservation_id,
                br.status AS reservation_status,
                br.start_date,
                br.end_date,
                bd.id AS bed_id,
                bd.bed_number,
                r.id AS room_id,
                r.room_number,
                r.floor_number,
                r.area_sqm,
                b.id AS block_id,
                b.name AS building_name,
                (
                    SELECT COUNT(*)
                    FROM public.beds room_bed
                    WHERE room_bed.room_id = r.id
                      AND room_bed.is_active = TRUE
                ) AS capacity
            FROM public.bed_reservations br
            JOIN public.beds bd ON bd.id = br.bed_id
            JOIN public.rooms r ON r.id = bd.room_id
            JOIN public.blocks b ON b.id = r.block_id
            WHERE br.student_profile_id = (
                SELECT id FROM public.student_profiles WHERE user_id = %s
            )
              AND b.organization_id = %s
              AND br.status = 'APPROVED'
              AND br.start_date <= CURRENT_DATE
              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
            ORDER BY br.start_date DESC, br.id DESC
            LIMIT 1
            """,
            [user_id, organization_id],
        )
        stay_row = cursor.fetchone()

        if stay_row is None:
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM public.bed_reservations br
                    JOIN public.student_profiles sp
                      ON sp.id = br.student_profile_id
                    JOIN public.beds bd ON bd.id = br.bed_id
                    JOIN public.rooms r ON r.id = bd.room_id
                    JOIN public.blocks b ON b.id = r.block_id
                    WHERE sp.user_id = %s
                      AND b.organization_id = %s
                      AND br.status = 'PENDING'
                      AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                )
                """,
                [user_id, organization_id],
            )
            has_pending_reservation = bool(cursor.fetchone()[0])
            return {
                "user": {
                    "id": int(db_user_id),
                    "firstName": first_name,
                    "lastName": last_name,
                    "fullName": f"{first_name} {last_name}".strip(),
                    "avatarUrl": profile_image,
                },
                "organization": {
                    "id": int(organization_id),
                    "name": organization_name,
                },
                "accommodationStatus": "pending" if has_pending_reservation else "not_accommodated",
                "stats": {
                    "roommatesCount": 0,
                    "roomRating": {"average": None, "count": 0},
                },
                "currentRoom": None,
                "quickAccess": {
                    "chatEnabled": False,
                    "relocationEnabled": False,
                    "profileEnabled": True,
                },
            }

        (
            reservation_id,
            reservation_status,
            start_date,
            end_date,
            bed_id,
            bed_number,
            room_id,
            room_number,
            floor_number,
            area_sqm,
            block_id,
            building_name,
            capacity,
        ) = stay_row

        cursor.execute(
            """
            SELECT
                COUNT(DISTINCT bd.id) FILTER (
                    WHERE bd.is_active = TRUE
                      AND br.status = 'APPROVED'
                      AND br.start_date <= CURRENT_DATE
                      AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                ) AS occupied_beds,
                COUNT(DISTINCT sp.user_id) FILTER (
                    WHERE sp.user_id <> %s
                      AND br.status = 'APPROVED'
                      AND br.start_date <= CURRENT_DATE
                      AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                      AND u.is_active = TRUE
                ) AS roommates_count
            FROM public.beds bd
            LEFT JOIN public.bed_reservations br ON br.bed_id = bd.id
            LEFT JOIN public.student_profiles sp ON sp.id = br.student_profile_id
            LEFT JOIN public.users u ON u.id = sp.user_id
            WHERE bd.room_id = %s
              AND bd.is_active = TRUE
            """,
            [user_id, room_id],
        )
        occupancy_row = cursor.fetchone()
        occupied_beds = int(occupancy_row[0] or 0)
        roommates_count = int(occupancy_row[1] or 0)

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
        review_count = int(rating_row[0] or 0)
        average_rating = float(rating_row[1]) if rating_row[1] is not None else None

        cursor.execute(
            """
            SELECT
                COALESCE(
                    jsonb_agg(
                        jsonb_build_object(
                            'id', a.id,
                            'code', a.code,
                            'name', a.name
                        ) ORDER BY a.name
                    ),
                    '[]'::jsonb
                )
            FROM public.room_amenities ra
            JOIN public.amenities a ON a.id = ra.amenity_id
            WHERE ra.room_id = %s
              AND a.is_active = TRUE
            """,
            [room_id],
        )
        amenities = _normalize_json_array(cursor.fetchone()[0])

    return {
        "user": {
            "id": int(db_user_id),
            "firstName": first_name,
            "lastName": last_name,
            "fullName": f"{first_name} {last_name}".strip(),
            "avatarUrl": profile_image,
        },
        "organization": {
            "id": int(organization_id),
            "name": organization_name,
        },
        "accommodationStatus": "active",
        "stats": {
            "roommatesCount": roommates_count,
            "roomRating": {
                "average": average_rating,
                "count": review_count,
            },
        },
        "currentRoom": {
            "reservationId": int(reservation_id),
            "roomId": int(room_id),
            "roomNumber": str(room_number),
            "buildingId": int(block_id),
            "buildingName": building_name,
            "floor": int(floor_number),
            "bedId": int(bed_id),
            "bedNumber": str(bed_number),
            "area": float(area_sqm) if area_sqm is not None else None,
            "capacity": int(capacity or 0),
            "occupiedBeds": occupied_beds,
            "availableBeds": max(int(capacity or 0) - occupied_beds, 0),
            "amenities": amenities,
            "startDate": start_date,
            "endDate": end_date,
        },
        "quickAccess": {
            "chatEnabled": True,
            "relocationEnabled": True,
            "profileEnabled": True,
        },
    }

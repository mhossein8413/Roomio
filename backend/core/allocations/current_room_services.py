"""Read model for the authenticated student's current-room page.

This service deliberately uses raw SQL.  All room/reservation/profile ids are
resolved from the authenticated user; callers cannot select another student,
room or reservation.
"""

import json

from django.db import connection
from rest_framework.exceptions import NotFound, PermissionDenied


def _row_to_dict(cursor, row):
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def _json_array(value):
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
    return value if isinstance(value, list) else []


def _iso_value(value):
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def _build_ai_matching_index(room_results, student_results):
    """Index cached scores by room and private student-profile ID.

    studentProfileId is present only in persisted Django-side results.  It is
    never returned to the frontend or passed to the AI provider.
    """
    room_results = _json_array(room_results)
    student_results = _json_array(student_results)
    result = {"rooms": {}, "students": {}}

    for item in room_results:
        if not isinstance(item, dict):
            continue
        try:
            room_id = int(item.get("id"))
            percent = int(item.get("compatibilityPercent"))
        except (TypeError, ValueError):
            continue
        if 0 <= percent <= 100:
            result["rooms"][room_id] = {
                "percent": percent,
                "reason": item.get("reason"),
            }

    for item in student_results:
        if not isinstance(item, dict):
            continue
        try:
            room_id = int(item.get("roomId"))
            profile_id = int(item.get("studentProfileId"))
            percent = int(item.get("compatibilityPercent"))
        except (TypeError, ValueError):
            continue
        if 0 <= percent <= 100:
            result["students"][(room_id, profile_id)] = {
                "percent": percent,
                "reason": item.get("reason"),
            }
    return result


def _load_ai_matching_index(cursor, *, user_id, organization_id):
    cursor.execute(
        """
        SELECT room_results, student_results
        FROM public.student_ai_matching_results
        WHERE student_user_id = %s
          AND organization_id = %s
        ORDER BY generated_at DESC, id DESC
        LIMIT 1
        """,
        [user_id, organization_id],
    )
    row = cursor.fetchone()
    if row is None:
        return {"rooms": {}, "students": {}}
    return _build_ai_matching_index(row[0], row[1])


def _sleep_label(value):
    value = str(value or "").strip().upper()
    labels = {
        "NORMAL": "برنامه خواب معمولی",
        "EARLY_BIRD": "سحرخیز",
        "EARLY": "سحرخیز",
        "NIGHT_OWL": "شب‌زنده‌دار",
        "LATE": "شب‌زنده‌دار",
        "VARIABLE": "برنامه خواب متغیر",
    }
    return labels.get(value, value or None)


def _scale_label(value, *, title):
    if value is None:
        return None
    try:
        numeric = int(value)
    except (TypeError, ValueError):
        return f"{title}: {value}"
    return f"{title}: {numeric}/5"


def _social_label(value):
    if value is None:
        return None
    try:
        numeric = int(value)
    except (TypeError, ValueError):
        return f"تعامل اجتماعی: {value}"
    labels = {
        1: "خلوت‌پسند",
        2: "کم‌تعامل",
        3: "تعامل اجتماعی متعادل",
        4: "اجتماعی",
        5: "بسیار اجتماعی",
    }
    return labels.get(numeric, f"تعامل اجتماعی: {numeric}/5")


def _smoking_label(value):
    value = str(value or "").strip().upper()
    labels = {
        "NONE": "بدون مصرف دخانیات",
        "NO": "بدون مصرف دخانیات",
        "OCCASIONAL": "مصرف گهگاهی دخانیات",
        "REGULAR": "مصرف دخانیات",
    }
    return labels.get(value, None)


def _build_lifestyle_view(lifestyle):
    sleep = _sleep_label(lifestyle.get("sleep_schedule"))
    cleanliness = _scale_label(
        lifestyle.get("cleanliness_sensitivity"), title="حساسیت نظافت"
    )
    noise = _scale_label(lifestyle.get("noise_tolerance"), title="تحمل صدا")
    study = lifestyle.get("study_habits")
    social = _social_label(lifestyle.get("social_level"))
    smoking = _smoking_label(lifestyle.get("smoking_habit"))

    traits = [item for item in (sleep, cleanliness, study, social, smoking) if item]
    return {
        # Keys consumed by the current-room frontend's existing Roommate type.
        "sleep": sleep,
        "cleanliness": cleanliness,
        "study": study,
        "social": social,
        # Complete, structured source values for the profile drawer.
        "sleepSchedule": lifestyle.get("sleep_schedule"),
        "cleanlinessSensitivity": lifestyle.get("cleanliness_sensitivity"),
        "noiseTolerance": lifestyle.get("noise_tolerance"),
        "studyHabits": study,
        "socialLevel": lifestyle.get("social_level"),
        "guestPolicy": lifestyle.get("guest_policy"),
        "smokingHabit": lifestyle.get("smoking_habit"),
        "sensitivities": lifestyle.get("sensitivities") or [],
        "interests": lifestyle.get("interests") or [],
        "traits": traits,
        "noiseLabel": noise,
    }


def _room_review_data(cursor, *, room_id):
    """Return published room-review statistics and the five latest reviews."""
    cursor.execute(
        """
        SELECT
            COUNT(*)::INTEGER,
            COALESCE(ROUND(AVG(review.rating)::NUMERIC, 1), 0)::FLOAT8,
            COUNT(*) FILTER (WHERE review.rating = 1)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 2)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 3)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 4)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 5)::INTEGER
        FROM public.room_reviews review
        JOIN public.bed_reservations reservation
            ON reservation.id = review.reservation_id
        JOIN public.beds bed
            ON bed.id = reservation.bed_id
        WHERE bed.room_id = %s
          AND review.status = 'PUBLISHED'
        """,
        [room_id],
    )
    total, average, one, two, three, four, five = cursor.fetchone()

    cursor.execute(
        """
        SELECT
            review.id,
            review.rating,
            review.comment,
            review.created_at,
            author.id AS author_id,
            author.first_name,
            author.last_name,
            author_profile.profile_image
        FROM public.room_reviews review
        JOIN public.bed_reservations reservation
            ON reservation.id = review.reservation_id
        JOIN public.student_profiles author_profile
            ON author_profile.id = reservation.student_profile_id
        JOIN public.users author
            ON author.id = author_profile.user_id
        JOIN public.beds bed
            ON bed.id = reservation.bed_id
        WHERE bed.room_id = %s
          AND review.status = 'PUBLISHED'
        ORDER BY review.created_at DESC, review.id DESC
        LIMIT 5
        """,
        [room_id],
    )
    reviews = []
    for row in cursor.fetchall():
        reviews.append({
            "id": int(row[0]),
            "rating": float(row[1] or 0),
            "comment": row[2] or "",
            "createdAt": _iso_value(row[3]),
            "author": {
                "id": int(row[4]),
                "fullName": " ".join(part for part in (row[5], row[6]) if part),
                "avatarUrl": row[7],
            },
        })

    stats = {
        "totalReviews": int(total or 0),
        "averageRating": float(average or 0),
        "ratingDistribution": {
            "1": int(one or 0),
            "2": int(two or 0),
            "3": int(three or 0),
            "4": int(four or 0),
            "5": int(five or 0),
        },
    }
    return stats, reviews


def _roommate_review_data(cursor, *, profile_ids, organization_id, gender):
    """Fetch published reviews and rating summaries for one or more students."""
    stats_by_profile = {
        int(profile_id): {
            "averageRating": 0.0,
            "totalReviews": 0,
            "ratingDistribution": {str(i): 0 for i in range(1, 6)},
        }
        for profile_id in profile_ids
    }
    reviews_by_profile = {int(profile_id): [] for profile_id in profile_ids}
    if not profile_ids:
        return stats_by_profile, reviews_by_profile

    base_from = """
        FROM public.student_reviews review
        JOIN public.bed_reservations target_reservation
            ON target_reservation.id = review.reviewed_reservation_id
        JOIN public.student_profiles target_profile
            ON target_profile.id = target_reservation.student_profile_id
        JOIN public.beds target_bed
            ON target_bed.id = target_reservation.bed_id
        JOIN public.rooms target_room
            ON target_room.id = target_bed.room_id
        JOIN public.blocks target_block
            ON target_block.id = target_room.block_id
        JOIN public.bed_reservations author_reservation
            ON author_reservation.id = review.reviewer_reservation_id
        JOIN public.student_profiles author_profile
            ON author_profile.id = author_reservation.student_profile_id
        JOIN public.users author
            ON author.id = author_profile.user_id
        JOIN public.beds author_bed
            ON author_bed.id = author_reservation.bed_id
        JOIN public.rooms author_room
            ON author_room.id = author_bed.room_id
        JOIN public.blocks author_block
            ON author_block.id = author_room.block_id
        WHERE review.status = 'PUBLISHED'
          AND target_profile.id = ANY(%s::BIGINT[])
          AND target_block.organization_id = %s
          AND author_block.organization_id = %s
          AND target_block.gender = %s
          AND author_block.gender = %s
          AND UPPER(target_profile.gender) = %s
          AND UPPER(author_profile.gender) = %s
    """
    params = [
        profile_ids,
        organization_id,
        organization_id,
        gender,
        gender,
        gender,
        gender,
    ]

    cursor.execute(
        """
        SELECT
            target_profile.id,
            COUNT(review.id)::INTEGER,
            COALESCE(ROUND(AVG(review.rating)::NUMERIC, 1), 0)::FLOAT8,
            COUNT(*) FILTER (WHERE review.rating = 1)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 2)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 3)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 4)::INTEGER,
            COUNT(*) FILTER (WHERE review.rating = 5)::INTEGER
        """ + base_from + " GROUP BY target_profile.id",
        params,
    )
    for row in cursor.fetchall():
        profile_id = int(row[0])
        stats_by_profile[profile_id] = {
            "totalReviews": int(row[1] or 0),
            "averageRating": float(row[2] or 0),
            "ratingDistribution": {
                str(i): int(row[i + 2] or 0) for i in range(1, 6)
            },
        }

    cursor.execute(
        """
        WITH ranked_reviews AS (
            SELECT
                target_profile.id AS target_profile_id,
                review.id,
                review.rating,
                review.comment,
                review.created_at,
                author.id AS author_id,
                author.first_name AS author_first_name,
                author.last_name AS author_last_name,
                author_profile.profile_image AS author_avatar,
                author_room.room_number AS author_room_number,
                author_room.floor_number AS author_floor,
                author_block.name AS author_building,
                target_room.id AS target_room_id,
                author_room.id AS author_room_id,
                target_room.floor_number AS target_floor,
                author_room.floor_number AS author_floor_number,
                target_block.id AS target_block_id,
                author_block.id AS author_block_id,
                author_reservation.end_date AS author_end_date,
                target_reservation.end_date AS target_end_date,
                ROW_NUMBER() OVER (
                    PARTITION BY target_profile.id
                    ORDER BY review.created_at DESC, review.id DESC
                ) AS review_rank
        """ + base_from + """
        )
        SELECT
            target_profile_id, id, rating, comment, created_at,
            author_id, author_first_name, author_last_name, author_avatar,
            author_room_number, author_floor, author_building,
            CASE
                WHEN author_room_id = target_room_id AND (
                    (author_end_date IS NOT NULL AND author_end_date <= CURRENT_DATE)
                    OR (target_end_date IS NOT NULL AND target_end_date <= CURRENT_DATE)
                ) THEN 'FORMER_ROOMMATE'
                WHEN author_room_id = target_room_id THEN 'ROOMMATE'
                WHEN author_block_id = target_block_id
                     AND author_floor_number IS NOT DISTINCT FROM target_floor
                    THEN 'FLOOR_MATE'
                ELSE 'OTHER_RESIDENT'
            END AS relationship_type
        FROM ranked_reviews
        WHERE review_rank <= 3
        ORDER BY target_profile_id, created_at DESC, id DESC
        """,
        params,
    )
    for row in cursor.fetchall():
        profile_id = int(row[0])
        relation = row[12]
        if relation == "FLOOR_MATE":
            title = "هم‌طبقه‌ای"
        elif relation == "FORMER_ROOMMATE":
            title = "هم‌اتاقی سابق"
        elif relation == "OTHER_RESIDENT":
            title = "ساکن دیگر خوابگاه"
        else:
            title = "هم‌اتاقی"
        reviews_by_profile.setdefault(profile_id, []).append({
            "id": int(row[1]),
            "rating": int(row[2] or 0),
            "comment": row[3] or "",
            "createdAt": _iso_value(row[4]),
            "author": {
                "id": int(row[5]),
                "fullName": " ".join(
                    part for part in (row[6], row[7]) if part
                ),
                "avatarUrl": row[8],
            },
            "context": {
                "type": relation.lower().replace("_", "-"),
                "title": title,
                "description": " · ".join(
                    part for part in (
                        f"اتاق {row[9]}" if row[9] else None,
                        f"طبقه {row[10]}" if row[10] is not None else None,
                        row[11],
                    ) if part
                ),
            },
        })

    return stats_by_profile, reviews_by_profile


def _roommate_review_cards(*, roommate_id, reviews):
    return [
        {
            "id": review["id"],
            "roommateId": roommate_id,
            "author": (review.get("author") or {}).get("fullName") or "دانشجو",
            "authorPhoto": (review.get("author") or {}).get("avatarUrl"),
            "rating": review.get("rating", 0),
            "text": review.get("comment", ""),
            "date": review.get("createdAt"),
            "context": review.get("context"),
        }
        for review in reviews
    ]


def _received_review_cards(*, personal_reviews, room_reviews, room_number):
    cards = []
    for review in personal_reviews:
        author = review.get("author") or {}
        context = review.get("context") or {}
        cards.append({
            "id": f"student-{review['id']}",
            "type": "about-me",
            "title": "نظری که درباره شما ثبت شده",
            "subtitle": context.get("title") or "بازخورد درباره شما",
            "rating": review.get("rating", 0),
            "text": review.get("comment", ""),
            "author": author.get("fullName") or "دانشجو",
            "authorPhoto": author.get("avatarUrl"),
            "authorNote": context.get("description") or "بازخورد منتشرشده",
            "createdAt": review.get("createdAt"),
        })

    for review in room_reviews:
        author = review.get("author") or {}
        cards.append({
            "id": f"room-{review['id']}",
            "type": "about-room",
            "title": f"نظر درباره اتاق {room_number}",
            "subtitle": "بازخورد درباره فضای اتاق",
            "rating": review.get("rating", 0),
            "text": review.get("comment", ""),
            "author": author.get("fullName") or "دانشجو",
            "authorPhoto": author.get("avatarUrl"),
            "authorNote": "نظر منتشرشده درباره اتاق",
            "createdAt": review.get("createdAt"),
        })

    # Keep a deterministic recent-first order.  ISO strings are comparable.
    cards.sort(key=lambda item: item.get("createdAt") or "", reverse=True)
    return cards


def get_student_current_room(*, user_id):
    """Return room, bed, roommate, review and AI data for the current student."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                u.id AS user_id,
                sp.id AS student_profile_id,
                sp.gender AS student_gender,
                br.id AS reservation_id,
                br.start_date,
                br.end_date,
                br.status AS reservation_status,
                GREATEST(CURRENT_DATE - br.start_date, 0)::INTEGER AS stay_days,
                bd.id AS bed_id,
                bd.bed_number,
                bd.description AS bed_description,
                r.id AS room_id,
                r.room_number,
                r.floor_number,
                r.description AS room_description,
                r.area_sqm,
                r.location_label,
                COALESCE(r.facilities, '[]'::jsonb) AS facilities,
                r.updated_at AS room_updated_at,
                b.id AS block_id,
                b.name AS block_name,
                b.gender AS block_gender,
                b.organization_id,
                COALESCE(b.accommodation_rules, '[]'::jsonb) AS accommodation_rules,
                o.name AS organization_name,
                o.address AS organization_address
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
               AND o.is_active = TRUE
            JOIN public.bed_reservations br
                ON br.student_profile_id = sp.id
            JOIN public.beds bd
                ON bd.id = br.bed_id
               AND bd.is_active = TRUE
            JOIN public.rooms r
                ON r.id = bd.room_id
            JOIN public.blocks b
                ON b.id = r.block_id
               AND b.organization_id = registry.organization_id
               AND b.is_active = TRUE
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
        room_id = int(current["room_id"])
        organization_id = int(current["organization_id"])
        student_profile_id = int(current["student_profile_id"])
        block_gender = str(current.get("block_gender") or "").upper()

        # All current residents other than the authenticated student.
        cursor.execute(
            """
            SELECT DISTINCT ON (sp.id)
                u.id AS user_id,
                sp.id AS student_profile_id,
                u.first_name,
                u.last_name,
                sp.major,
                sp.degree,
                sp.entry_year,
                sp.description,
                sp.profile_image,
                bd.id AS bed_id,
                bd.bed_number,
                br.id AS reservation_id,
                br.start_date,
                br.end_date,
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
            JOIN public.beds bd
                ON bd.id = br.bed_id
               AND bd.is_active = TRUE
            JOIN public.student_profiles sp
                ON sp.id = br.student_profile_id
            JOIN public.users u
                ON u.id = sp.user_id
               AND u.role = 'STUDENT'
               AND u.is_active = TRUE
            JOIN public.student_registry sr
                ON sr.user_id = u.id
               AND sr.organization_id = %s
               AND sr.verification_status = 'VERIFIED'
               AND sr.claimed_at IS NOT NULL
            LEFT JOIN public.lifestyle_profiles lp
                ON lp.student_profile_id = sp.id
            WHERE bd.room_id = %s
              AND sp.id <> %s
              AND br.status = 'APPROVED'
              AND br.start_date <= CURRENT_DATE
              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
              AND UPPER(sp.gender) = %s
            ORDER BY sp.id, bd.bed_number, br.id DESC
            """,
            [organization_id, room_id, student_profile_id, block_gender],
        )
        roommate_rows = [
            _row_to_dict(cursor, row) for row in cursor.fetchall()
        ]

        # Current bed occupancy and pending reservations (without exposing a
        # pending student's profile to other residents).
        cursor.execute(
            """
            SELECT
                bd.id,
                bd.bed_number,
                bd.description,
                CASE
                    WHEN active_reservation.status = 'APPROVED' THEN 'occupied'
                    WHEN active_reservation.status = 'PENDING' THEN 'pending'
                    ELSE 'available'
                END AS status
            FROM public.beds bd
            LEFT JOIN LATERAL (
                SELECT br.status
                FROM public.bed_reservations br
                WHERE br.bed_id = bd.id
                  AND br.status IN ('APPROVED', 'PENDING')
                  AND br.start_date <= CURRENT_DATE
                  AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                ORDER BY CASE br.status WHEN 'APPROVED' THEN 1 ELSE 2 END
                LIMIT 1
            ) active_reservation ON TRUE
            WHERE bd.room_id = %s
              AND bd.is_active = TRUE
            ORDER BY
                CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN 0 ELSE 1 END,
                CASE WHEN bd.bed_number ~ '^[0-9]+$' THEN bd.bed_number::BIGINT END,
                bd.bed_number,
                bd.id
            """,
            [room_id],
        )
        bed_rows = [_row_to_dict(cursor, row) for row in cursor.fetchall()]

        cursor.execute(
            """
            SELECT
                COUNT(*)::INTEGER AS capacity,
                COUNT(*) FILTER (
                    WHERE EXISTS (
                        SELECT 1
                        FROM public.bed_reservations br
                        WHERE br.bed_id = bd.id
                          AND br.status = 'APPROVED'
                          AND br.start_date <= CURRENT_DATE
                          AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                    )
                )::INTEGER AS occupied,
                COUNT(*) FILTER (
                    WHERE EXISTS (
                        SELECT 1
                        FROM public.bed_reservations br
                        WHERE br.bed_id = bd.id
                          AND br.status = 'PENDING'
                          AND br.start_date <= CURRENT_DATE
                          AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                    )
                )::INTEGER AS pending
            FROM public.beds bd
            WHERE bd.room_id = %s
              AND bd.is_active = TRUE
            """,
            [room_id],
        )
        capacity, occupied_beds, pending_beds = cursor.fetchone()
        capacity = int(capacity or 0)
        occupied_beds = int(occupied_beds or 0)
        pending_beds = int(pending_beds or 0)

        cursor.execute(
            """
            SELECT COALESCE(
                JSONB_AGG(
                    JSONB_BUILD_OBJECT(
                        'id', amenity.id,
                        'code', amenity.code,
                        'name', amenity.name,
                        'description', amenity.description
                    ) ORDER BY amenity.name
                ),
                '[]'::jsonb
            )
            FROM public.room_amenities room_amenity
            JOIN public.amenities amenity
                ON amenity.id = room_amenity.amenity_id
               AND amenity.is_active = TRUE
            WHERE room_amenity.room_id = %s
            """,
            [room_id],
        )
        amenities = _json_array(cursor.fetchone()[0])
        facilities = _json_array(current.get("facilities"))
        accommodation_rules = _json_array(current.get("accommodation_rules"))

        # Reviews about the current student and the other current residents.
        profile_ids = [student_profile_id] + [
            int(item["student_profile_id"]) for item in roommate_rows
        ]
        roommate_review_stats, roommate_reviews = _roommate_review_data(
            cursor,
            profile_ids=profile_ids,
            organization_id=organization_id,
            gender=block_gender,
        )
        room_review_stats, room_reviews = _room_review_data(
            cursor,
            room_id=room_id,
        )
        cursor.execute(
            """
            SELECT id, status, rating, comment, created_at
            FROM public.room_reviews
            WHERE reservation_id = %s
            ORDER BY id DESC
            LIMIT 1
            """,
            [current["reservation_id"]],
        )
        own_room_review_row = cursor.fetchone()
        own_room_review = None
        if own_room_review_row is not None:
            own_room_review = {
                "id": int(own_room_review_row[0]),
                "status": own_room_review_row[1],
                "rating": int(own_room_review_row[2]),
                "comment": own_room_review_row[3] or "",
                "createdAt": _iso_value(own_room_review_row[4]),
            }

        # The AI result contains private studentProfileId keys only when it was
        # generated by the identity-safe AI matching version. Older snapshots
        # intentionally return no per-person score instead of guessing by order.
        ai_index = _load_ai_matching_index(
            cursor,
            user_id=user_id,
            organization_id=organization_id,
        )
        room_match = ai_index["rooms"].get(room_id)

    own_bed = {
        "id": int(current["bed_id"]),
        "number": str(current["bed_number"]),
        "bedNumber": str(current["bed_number"]),
        "description": current.get("bed_description"),
        "status": "occupied",
        "label": f"تخت {current['bed_number']}",
    }

    roommates = []
    roommate_by_bed = {}
    for item in roommate_rows:
        profile_id = int(item["student_profile_id"])
        user_id_value = int(item["user_id"])
        bed_number = str(item.get("bed_number") or "")
        lifestyle = {
            "sleep_schedule": item.get("sleep_schedule"),
            "cleanliness_sensitivity": item.get("cleanliness_sensitivity"),
            "noise_tolerance": item.get("noise_tolerance"),
            "study_habits": item.get("study_habits"),
            "social_level": item.get("social_level"),
            "guest_policy": item.get("guest_policy"),
            "smoking_habit": item.get("smoking_habit"),
            "sensitivities": _json_array(item.get("sensitivities")),
            "interests": _json_array(item.get("interests")),
        }
        lifestyle_view = _build_lifestyle_view(lifestyle)
        review_stats = roommate_review_stats.get(profile_id) or {
            "averageRating": 0.0,
            "totalReviews": 0,
            "ratingDistribution": {str(i): 0 for i in range(1, 6)},
        }
        review_items = roommate_reviews.get(profile_id, [])
        match = ai_index["students"].get((room_id, profile_id))
        full_name = " ".join(
            part for part in (item.get("first_name"), item.get("last_name")) if part
        )
        roommate = {
            "id": user_id_value,
            "userId": user_id_value,
            "firstName": item.get("first_name"),
            "lastName": item.get("last_name"),
            "fullName": full_name,
            "name": full_name,
            "major": item.get("major"),
            "degree": item.get("degree"),
            "entryYear": item.get("entry_year"),
            "year": f"ورودی {item['entry_year']}" if item.get("entry_year") is not None else None,
            "description": item.get("description"),
            "bio": item.get("description"),
            "profileImage": item.get("profile_image"),
            "photo": item.get("profile_image"),
            "bedInfo": {
                "id": int(item["bed_id"]),
                "number": bed_number,
                "label": f"تخت {bed_number}".strip(),
            },
            "bed": f"تخت {bed_number}".strip(),
            "lifestyle": lifestyle_view,
            "traits": lifestyle_view["traits"],
            "compatibilityPercent": match["percent"] if match else None,
            "compatibility": match["percent"] if match else None,
            "compatibilityReason": match.get("reason") if match else None,
            "reviewStats": review_stats,
            "reviewScore": review_stats["averageRating"],
            "reviewCount": review_stats["totalReviews"],
            "reviews": _roommate_review_cards(
                roommate_id=user_id_value,
                reviews=review_items,
            ),
            # Online/last-seen data is not persisted by the current chat service.
            # None explicitly means unknown; it is not a fabricated offline state.
            "online": None,
            "presence": {"status": "UNKNOWN", "lastSeenAt": None},
        }
        roommates.append(roommate)
        roommate_by_bed[int(item["bed_id"])] = roommate

    beds = []
    for item in bed_rows:
        bed_id = int(item["id"])
        resident = roommate_by_bed.get(bed_id)
        status = item["status"]
        beds.append({
            "id": bed_id,
            "roomId": room_id,
            "bedNumber": str(item["bed_number"]),
            "description": item.get("description"),
            "status": status,
            "label": (
                "اشغال‌شده" if status == "occupied"
                else "در حال بررسی" if status == "pending"
                else "آزاد"
            ),
            "student": (
                {
                    "id": resident["id"],
                    "fullName": resident["fullName"],
                    "major": resident["major"],
                    "degree": resident["degree"],
                    "profileImage": resident["profileImage"],
                    "compatibilityPercent": resident["compatibilityPercent"],
                }
                if status == "occupied" and resident else None
            ),
        })

    start_date = current["start_date"]
    stay_days = int(current["stay_days"] or 0)
    average_rating = room_review_stats["averageRating"]
    review_count = room_review_stats["totalReviews"]
    floor_number = int(current["floor_number"] or 0)
    location_label = current.get("location_label")
    organization_name = current.get("organization_name")
    building_name = current.get("block_name")
    room_number = str(current["room_number"])
    area = float(current["area_sqm"]) if current.get("area_sqm") is not None else None
    side_label = location_label or None
    floor_label = f"طبقه {floor_number}" if floor_number else None
    gender_label = (
        "ویژه دانشجویان پسر" if block_gender == "MALE"
        else "ویژه دانشجویان دختر" if block_gender == "FEMALE"
        else None
    )

    received_reviews = _received_review_cards(
        personal_reviews=roommate_reviews.get(student_profile_id, []),
        room_reviews=room_reviews,
        room_number=room_number,
    )
    roommates_count = len(roommates)
    available_beds = max(capacity - occupied_beds - pending_beds, 0)
    room_match_percent = room_match.get("percent") if room_match else None

    # Preserve the original snake_case fields for older consumers and expose
    # a frontend-oriented camelCase read model alongside them.
    return {
        "reservation": {
            "id": int(current["reservation_id"]),
            "status": current["reservation_status"],
            "start_date": start_date,
            "end_date": current["end_date"],
        },
        "room": {
            "id": room_id,
            "room_number": room_number,
            "floor_number": floor_number,
            "building": {
                "id": int(current["block_id"]),
                "name": building_name,
            },
            "organization": {
                "id": organization_id,
                "name": organization_name,
                "address": current.get("organization_address"),
            },
            "location_label": location_label,
            "area_sqm": area,
            "description": current.get("room_description"),
            "capacity": capacity,
            "occupied_beds": occupied_beds,
            "pending_beds": pending_beds,
            "available_beds": available_beds,
            "facilities": facilities,
            "amenities": amenities,
            "accommodation_rules": accommodation_rules,
            "gender": block_gender.lower() if block_gender else None,
            "updated_at": _iso_value(current.get("room_updated_at")),
        },
        "bed": {
            "id": own_bed["id"],
            "bed_number": own_bed["number"],
            "description": own_bed["description"],
            "status": "occupied",
        },
        "stay": {
            "started_on": start_date,
            "days": stay_days,
        },
        "room_rating": {
            "count": review_count,
            "average": average_rating,
            "rating_distribution": room_review_stats["ratingDistribution"],
        },
        "roommates": roommates,
        "beds": beds,
        "reviewStats": room_review_stats,
        "reviews": room_reviews,
        "myRoomReview": own_room_review,
        # Current-room page read model.
        "currentRoom": {
            "roomId": room_id,
            "roomNumber": room_number,
            "buildingId": int(current["block_id"]),
            "buildingName": building_name,
            "floor": floor_number,
            "floorLabel": floor_label,
            "side": side_label,
            "campus": organization_name,
            "organizationAddress": current.get("organization_address"),
            "genderLabel": gender_label,
            "description": current.get("room_description"),
            "area": area,
            "capacity": capacity,
            "occupiedBeds": occupied_beds,
            "pendingBeds": pending_beds,
            "availableBeds": available_beds,
            "facilities": facilities,
            "amenities": amenities,
            "accommodationRules": accommodation_rules,
            "rating": average_rating,
            "ratingCount": review_count,
            "updatedAt": _iso_value(current.get("room_updated_at")),
            "compatibilityPercent": room_match_percent,
            "compatibilityReason": room_match.get("reason") if room_match else None,
        },
        "myBed": {
            **own_bed,
            "positionLabel": None,
            "reservationId": int(current["reservation_id"]),
            "startDate": start_date,
            "endDate": current["end_date"],
        },
        "roomMeta": {
            "number": room_number,
            "building": building_name,
            "floor": floor_label,
            "side": side_label,
            "genderLabel": gender_label,
            "campus": organization_name,
            "rating": average_rating,
            "ratingCount": review_count,
            "updatedAt": _iso_value(current.get("room_updated_at")),
        },
        "configuration": {
            "capacity": capacity,
            "area": area,
            "label": f"{capacity} نفره" if capacity else None,
            # The database stores capacity, not bed-frame geometry.
            "bunk": None,
        },
        "roomAbout": {
            "description": current.get("room_description"),
            "facilities": facilities,
            "amenities": amenities,
            "accommodationRules": accommodation_rules,
            # Pros/cons have no persisted fields; do not generate fake values.
            "pros": None,
            "cons": None,
        },
        "roomRating": {
            "averageRating": average_rating,
            "totalReviews": review_count,
            "ratingDistribution": room_review_stats["ratingDistribution"],
            "canSubmitReview": own_room_review is None,
            "myReview": own_room_review,
        },
        "receivedReviews": received_reviews,
        "quickAccess": {
            "chatEnabled": True,
            "chatMembersCount": roommates_count + 1,
            "unreadMessageCount": None,
            "onlineCount": None,
            "relocationEnabled": True,
            "profileEnabled": True,
        },
        "presenceAvailable": False,
        "accommodationStatus": "active",
    }

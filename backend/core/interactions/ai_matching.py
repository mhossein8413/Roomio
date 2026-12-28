"""AI room and roommate recommendations for Roomio.

The authenticated student sends a short introduction. Django loads that
student's own academic/lifestyle profile, every eligible room in the student's
active organization, and the current occupants' de-identified profiles.
Groq returns two independent ranked result sets:
  * up to five room recommendations
  * compatibility scores/reasons for current occupants of eligible rooms

No student names, emails, phone numbers, national IDs, usernames, or database
user/profile IDs are sent to Groq or returned in roommate matches. Temporary
candidate keys are created per request and mapped back only inside Django.
"""

from __future__ import annotations

import json
import logging
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import connection
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    """Raised when Groq is unavailable or returns an unusable result."""


def _clean_string(value, *, limit=500):
    if value is None:
        return ""
    return str(value).strip()[:limit]


def _json_list(value, *, max_items=30):
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
    if not isinstance(value, list):
        return []
    return value[:max_items]


def _redact_introduction(value):
    """Remove common direct identifiers from the student's free-text prompt."""
    text = _clean_string(value, limit=2000)
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[ایمیل حذف شد]", text)
    text = re.sub(r"(?:\+?98|0)?9\d{9}", "[شماره تماس حذف شد]", text)
    text = re.sub(r"(?<!\d)\d{10}(?!\d)", "[شناسه عددی حذف شد]", text)
    text = re.sub(r"https?://\S+|www\.\S+", "[پیوند حذف شد]", text, flags=re.IGNORECASE)
    return text


def _cursor_records(cursor):
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _save_ai_matching_results(
    *,
    user_id,
    student_profile_id,
    organization_id,
    room_results,
    student_results,
    model,
    generated_at,
):
    """Persist the latest AI scores for one student in one organization."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO public.student_ai_matching_results (
                student_user_id,
                student_profile_id,
                organization_id,
                room_results,
                student_results,
                provider,
                model,
                generated_at,
                created_at,
                updated_at
            )
            VALUES (
                %s, %s, %s, %s::jsonb, %s::jsonb,
                'groq', %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (student_user_id, organization_id)
            DO UPDATE SET
                student_profile_id = EXCLUDED.student_profile_id,
                room_results = EXCLUDED.room_results,
                student_results = EXCLUDED.student_results,
                provider = EXCLUDED.provider,
                model = EXCLUDED.model,
                generated_at = EXCLUDED.generated_at,
                updated_at = CURRENT_TIMESTAMP
            """,
            [
                user_id,
                student_profile_id,
                organization_id,
                json.dumps(room_results, ensure_ascii=False),
                json.dumps(student_results, ensure_ascii=False),
                model,
                generated_at,
            ],
        )


def _decode_json_array(value):
    """Normalize a JSONB/serialized JSON array returned by PostgreSQL."""
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
    return value if isinstance(value, list) else []


def get_saved_ai_recommendations(*, user_id):
    """Load the latest saved AI results for the student's current organization.

    This function never calls the AI provider. Results are scoped to the
    currently active, verified student profile/organization so a cache from an
    old organization or replaced profile cannot leak into the current session.
    """
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                sp.id AS student_profile_id,
                sr.organization_id
            FROM public.student_profiles sp
            JOIN public.users u
              ON u.id = sp.user_id
            JOIN LATERAL (
                SELECT registry.organization_id
                FROM public.student_registry registry
                JOIN public.organizations org
                  ON org.id = registry.organization_id
                 AND org.is_active = TRUE
                WHERE registry.user_id = u.id
                  AND registry.verification_status = 'VERIFIED'
                  AND registry.claimed_at IS NOT NULL
                ORDER BY registry.claimed_at DESC NULLS LAST,
                         registry.id DESC
                LIMIT 1
            ) sr ON TRUE
            WHERE sp.user_id = %s
              AND u.role = 'STUDENT'
              AND u.is_active = TRUE
            LIMIT 1
            """,
            [user_id],
        )
        scope_row = cursor.fetchone()

    if scope_row is None:
        raise PermissionDenied(
            "حساب دانشجویی فعال و تأییدشده‌ای در یک مجموعه فعال پیدا نشد."
        )

    student_profile_id, organization_id = int(scope_row[0]), int(scope_row[1])

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                room_results,
                student_results,
                provider,
                model,
                generated_at
            FROM public.student_ai_matching_results
            WHERE student_user_id = %s
              AND student_profile_id = %s
              AND organization_id = %s
            LIMIT 1
            """,
            [user_id, student_profile_id, organization_id],
        )
        saved_row = cursor.fetchone()

    if saved_row is None:
        raise NotFound(
            "هنوز پیشنهاد هوشمندی برای شما ذخیره نشده است. ابتدا درخواست POST را اجرا کنید."
        )

    all_room_results = _decode_json_array(saved_row[0])
    student_results = _decode_json_array(saved_row[1])
    provider = saved_row[2] or "groq"
    model = saved_row[3] or getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b")
    generated_at = saved_row[4]
    generated_at_value = (
        generated_at.isoformat()
        if hasattr(generated_at, "isoformat")
        else str(generated_at) if generated_at is not None else None
    )

    # The POST response exposes only the five highest-ranked rooms, while the
    # database retains all analyzed rooms for other backend consumers.
    top_rooms = all_room_results[:5]

    return {
        "organizationId": organization_id,
        "rooms": top_rooms,
        "students": student_results,
        "meta": {
            "roomsAnalyzed": len(all_room_results),
            "roomsReturned": len(top_rooms),
            "studentsAnalyzed": len(student_results),
            "provider": provider,
            "model": model,
            "generatedAt": generated_at_value,
            "cached": True,
        },
    }


def _requester_profile_is_complete(requester):
    """Match Roomio profile-completion rules; guest_policy is optional."""
    required_values = (
        requester.get("major"),
        requester.get("degree"),
        requester.get("entry_year"),
        requester.get("sleep_schedule"),
        requester.get("cleanliness_sensitivity"),
        requester.get("noise_tolerance"),
        requester.get("study_habits"),
        requester.get("social_level"),
        requester.get("smoking_habit"),
    )
    return (
        requester.get("is_completed") is True
        and requester.get("completed_at") is not None
        and all(value is not None for value in required_values)
    )


def _get_requester_profile(*, user_id, introduction):
    """Resolve authenticated student + active verified organization + profile."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                sp.id AS student_profile_id,
                sp.gender,
                sp.major,
                sp.degree,
                sp.entry_year,
                sr.organization_id,
                lp.sleep_schedule,
                lp.cleanliness_sensitivity,
                lp.noise_tolerance,
                lp.study_habits,
                lp.social_level,
                lp.guest_policy,
                lp.smoking_habit,
                lp.sensitivities,
                lp.interests,
                lp.is_completed,
                lp.completed_at
            FROM public.student_profiles sp
            JOIN public.users u
              ON u.id = sp.user_id
            JOIN LATERAL (
                SELECT registry.organization_id
                FROM public.student_registry registry
                JOIN public.organizations org
                  ON org.id = registry.organization_id
                 AND org.is_active = TRUE
                WHERE registry.user_id = u.id
                  AND registry.verification_status = 'VERIFIED'
                  AND registry.claimed_at IS NOT NULL
                ORDER BY registry.claimed_at DESC NULLS LAST,
                         registry.id DESC
                LIMIT 1
            ) sr ON TRUE
            LEFT JOIN public.lifestyle_profiles lp
              ON lp.student_profile_id = sp.id
            WHERE sp.user_id = %s
              AND u.role = 'STUDENT'
              AND u.is_active = TRUE
            LIMIT 1
            """,
            [user_id],
        )
        row = cursor.fetchone()
        if row is None:
            raise PermissionDenied(
                "حساب دانشجویی فعال و تأییدشده‌ای در یک مجموعه فعال پیدا نشد."
            )
        requester = dict(zip((column[0] for column in cursor.description), row))

    gender = _clean_string(requester.get("gender")).upper()
    if gender not in {"MALE", "FEMALE"}:
        raise ValidationError({"profile": "جنسیت پروفایل دانشجو برای پیشنهاد اتاق مشخص نیست."})

    # guest_policy is optional in Roomio's profile-completion contract.
    # Keep it in the AI payload when supplied, but do not block matching when NULL.
    if not _requester_profile_is_complete(requester):
        raise ValidationError({
            "profile": "برای استفاده از پیشنهاد هوشمند، ابتدا پروفایل تحصیلی و سبک زندگی خود را کامل کنید."
        })

    requester["student_profile_id"] = int(requester["student_profile_id"])
    requester["organization_id"] = int(requester["organization_id"])
    requester["gender"] = gender
    requester["introduction"] = _redact_introduction(introduction)
    requester["sensitivities"] = _json_list(requester.get("sensitivities"))
    requester["interests"] = _json_list(requester.get("interests"))
    return requester


def _get_candidate_rooms(*, requester):
    """Load every active, same-organization/gender room with a free bed."""
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                r.id AS room_id,
                r.room_number,
                r.floor_number,
                r.description,
                r.area_sqm,
                COALESCE(r.facilities, '[]'::jsonb) AS facilities,
                b.id AS block_id,
                b.name AS block_name,
                COALESCE(bed_counts.capacity, 0)::INTEGER AS capacity,
                COALESCE(bed_counts.occupied_beds, 0)::INTEGER AS occupied_beds,
                COALESCE(bed_counts.pending_beds, 0)::INTEGER AS pending_beds,
                COALESCE(bed_counts.available_beds, 0)::INTEGER AS available_beds,
                COALESCE(amenity_data.amenities, '[]'::jsonb) AS amenities
            FROM public.rooms r
            JOIN public.blocks b
              ON b.id = r.block_id
             AND b.organization_id = %s
             AND b.is_active = TRUE
             AND UPPER(b.gender) = %s
            JOIN public.organizations org
              ON org.id = b.organization_id
             AND org.is_active = TRUE
            LEFT JOIN LATERAL (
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
                    )::INTEGER AS occupied_beds,
                    COUNT(*) FILTER (
                        WHERE EXISTS (
                            SELECT 1
                            FROM public.bed_reservations br
                            WHERE br.bed_id = bd.id
                              AND br.status = 'PENDING'
                              AND br.start_date <= CURRENT_DATE
                              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                        )
                    )::INTEGER AS pending_beds,
                    COUNT(*) FILTER (
                        WHERE NOT EXISTS (
                            SELECT 1
                            FROM public.bed_reservations br
                            WHERE br.bed_id = bd.id
                              AND br.status IN ('PENDING', 'APPROVED')
                              AND br.start_date <= CURRENT_DATE
                              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
                        )
                    )::INTEGER AS available_beds
                FROM public.beds bd
                WHERE bd.room_id = r.id
                  AND bd.is_active = TRUE
            ) bed_counts ON TRUE
            LEFT JOIN LATERAL (
                SELECT JSONB_AGG(
                    JSONB_BUILD_OBJECT(
                        'code', a.code,
                        'name', a.name,
                        'description', a.description
                    ) ORDER BY a.name
                ) AS amenities
                FROM public.room_amenities ra
                JOIN public.amenities a
                  ON a.id = ra.amenity_id
                 AND a.is_active = TRUE
                WHERE ra.room_id = r.id
            ) amenity_data ON TRUE
            WHERE r.is_active = TRUE
              AND r.is_under_maintenance = FALSE
              AND COALESCE(bed_counts.available_beds, 0) > 0
            ORDER BY b.name, r.floor_number NULLS LAST, r.room_number, r.id
            """,
            [
                requester["organization_id"],
                requester["gender"],
            ],
        )
        rooms = _cursor_records(cursor)

    for index, room in enumerate(rooms, start=1):
        room["room_id"] = int(room["room_id"])
        room["block_id"] = int(room["block_id"])
        room["capacity"] = int(room.get("capacity") or 0)
        room["occupied_beds"] = int(room.get("occupied_beds") or 0)
        room["pending_beds"] = int(room.get("pending_beds") or 0)
        room["available_beds"] = int(room.get("available_beds") or 0)
        room["area_sqm"] = (
            float(room["area_sqm"]) if room.get("area_sqm") is not None else None
        )
        room["facilities"] = _json_list(room.get("facilities"))
        room["amenities"] = _json_list(room.get("amenities"))
        room["candidate_key"] = f"room_candidate_{index}"
    return rooms


def _get_room_occupants(*, room_ids, organization_id, exclude_student_profile_id):
    """Load all current approved occupants of candidate rooms, without PII."""
    if not room_ids:
        return {}

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT DISTINCT ON (r.id, sp.id)
                r.id AS room_id,
                sp.major,
                sp.degree,
                sp.entry_year,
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
            JOIN public.rooms r
              ON r.id = bd.room_id
             AND r.id = ANY(%s::bigint[])
            JOIN public.blocks b
              ON b.id = r.block_id
             AND b.organization_id = %s
            JOIN public.student_profiles sp
              ON sp.id = br.student_profile_id
             AND sp.id <> %s
            JOIN public.users u
              ON u.id = sp.user_id
             AND u.role = 'STUDENT'
             AND u.is_active = TRUE
            LEFT JOIN public.lifestyle_profiles lp
              ON lp.student_profile_id = sp.id
            WHERE br.status = 'APPROVED'
              AND br.start_date <= CURRENT_DATE
              AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
              AND EXISTS (
                  SELECT 1
                  FROM public.student_registry sr
                  WHERE sr.user_id = u.id
                    AND sr.organization_id = b.organization_id
                    AND sr.verification_status = 'VERIFIED'
                    AND sr.claimed_at IS NOT NULL
              )
            ORDER BY r.id, sp.id, br.id DESC
            """,
            [room_ids, organization_id, exclude_student_profile_id],
        )
        rows = _cursor_records(cursor)

    by_room = {}
    for row in rows:
        row["room_id"] = int(row["room_id"])
        row["sensitivities"] = _json_list(row.get("sensitivities"))
        row["interests"] = _json_list(row.get("interests"))
        by_room.setdefault(row["room_id"], []).append(row)
    return by_room


def _requester_ai_payload(requester):
    return {
        "introduction": requester["introduction"],
        "academicProfile": {
            "major": requester.get("major"),
            "degree": requester.get("degree"),
            "entryYear": requester.get("entry_year"),
        },
        "lifestyle": {
            "sleepSchedule": requester.get("sleep_schedule"),
            "cleanlinessSensitivity": requester.get("cleanliness_sensitivity"),
            "noiseTolerance": requester.get("noise_tolerance"),
            "studyHabits": requester.get("study_habits"),
            "socialLevel": requester.get("social_level"),
            "guestPolicy": requester.get("guest_policy"),
            "smokingHabit": requester.get("smoking_habit"),
            "sensitivities": requester.get("sensitivities") or [],
            "interests": requester.get("interests") or [],
        },
    }


def _occupant_ai_payload(occupant, candidate_key):
    """Return lifestyle/academic fields only; no direct or DB identifiers."""
    fields = (
        "sleep_schedule", "cleanliness_sensitivity", "noise_tolerance",
        "study_habits", "social_level", "guest_policy", "smoking_habit",
    )
    lifestyle = {
        "sleepSchedule": occupant.get("sleep_schedule"),
        "cleanlinessSensitivity": occupant.get("cleanliness_sensitivity"),
        "noiseTolerance": occupant.get("noise_tolerance"),
        "studyHabits": occupant.get("study_habits"),
        "socialLevel": occupant.get("social_level"),
        "guestPolicy": occupant.get("guest_policy"),
        "smokingHabit": occupant.get("smoking_habit"),
        "sensitivities": occupant.get("sensitivities") or [],
        "interests": occupant.get("interests") or [],
    }
    completeness = sum(1 for field in fields if occupant.get(field) is not None)
    return {
        "candidateKey": candidate_key,
        "academicProfile": {
            "major": occupant.get("major"),
            "degree": occupant.get("degree"),
            "entryYear": occupant.get("entry_year"),
        },
        "lifestyle": lifestyle,
        "availableLifestyleFieldCount": completeness,
    }


def _room_ai_payload(room, occupants, *, room_key, roommate_key_map):
    roommate_items = []
    for occupant_index, occupant in enumerate(occupants, start=1):
        roommate_key = f"student_candidate_{room_key.rsplit('_', 1)[-1]}_{occupant_index}"
        roommate_key_map[roommate_key] = {
            "room_id": room["room_id"],
            "roommate": occupant,
        }
        roommate_items.append(_occupant_ai_payload(occupant, roommate_key))

    amenities = []
    for amenity in room.get("amenities") or []:
        if isinstance(amenity, dict):
            amenities.append({
                "code": amenity.get("code"),
                "name": amenity.get("name"),
                "description": _clean_string(amenity.get("description"), limit=250),
            })

    return {
        "candidateKey": room_key,
        "roomFeatures": {
            "floor": room.get("floor_number"),
            "areaSquareMeters": room.get("area_sqm"),
            "capacity": room.get("capacity"),
            "occupiedBeds": room.get("occupied_beds"),
            "pendingBeds": room.get("pending_beds"),
            "availableBeds": room.get("available_beds"),
            "facilities": room.get("facilities") or [],
            "amenities": amenities,
            "description": _clean_string(room.get("description"), limit=400),
        },
        "currentStudents": roommate_items,
    }


def _groq_response_schema():
    return {
        "type": "object",
        "properties": {
            "rooms": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "candidateKey": {"type": "string"},
                        "compatibilityPercent": {
                            "type": "integer", "minimum": 0, "maximum": 100
                        },
                        "reason": {"type": "string"},
                    },
                    "required": ["candidateKey", "compatibilityPercent", "reason"],
                    "additionalProperties": False,
                },
            },
            "students": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "candidateKey": {"type": "string"},
                        "roomCandidateKey": {"type": "string"},
                        "compatibilityPercent": {
                            "type": "integer", "minimum": 0, "maximum": 100
                        },
                        "reason": {"type": "string"},
                    },
                    "required": [
                        "candidateKey", "roomCandidateKey",
                        "compatibilityPercent", "reason",
                    ],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["rooms", "students"],
        "additionalProperties": False,
    }


def _call_groq(*, requester_payload, rooms_payload):
    api_key = _clean_string(getattr(settings, "GROQ_API_KEY", ""), limit=500)
    if not api_key:
        raise AIProviderError("کلید Groq در تنظیمات بک‌اند تعریف نشده است.")

    base_url = _clean_string(
        getattr(settings, "GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
        limit=500,
    ).rstrip("/")
    model = _clean_string(
        getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b"), limit=100
    )
    timeout = int(getattr(settings, "GROQ_TIMEOUT", 45))
    max_tokens = int(getattr(settings, "GROQ_MAX_COMPLETION_TOKENS", 8192))

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "شما موتور پیشنهاد هوشمند خوابگاه Roomio هستید. "
                    "دو خروجی مستقل تولید کنید: بهترین اتاق‌ها و سازگاری با تک‌تک دانشجویان فعلی آن اتاق‌ها. "
                    "پروفایل دانشجوی درخواست‌دهنده شامل متن معرفی، تحصیلات و lifestyle است. "
                    "برای امتیاز اتاق، امکانات، مساحت، ظرفیت، تعداد تخت آزاد، مشخصات اتاق و سازگاری کلی "
                    "با ساکنان فعلی را در نظر بگیرید. برای هر دانشجوی فعلی، سازگاری سبک زندگی و تحصیلات "
                    "او را جداگانه با دانشجوی درخواست‌دهنده بسنجید. همه candidateKeyها باید دقیقاً یک‌بار "
                    "در خروجی بیایند و هیچ candidateKey جدیدی نسازید. "
                    "مقادیر null یا داده‌های ناقص را نامشخص تلقی کنید و هرگز حدس نزنید. "
                    "عدد cleanlinessSensitivity بالاتر به معنی حساسیت بیشتر به نظافت است؛ "
                    "noiseTolerance بالاتر یعنی تحمل بیشتر صدا؛ socialLevel بالاتر یعنی اجتماعی‌تر بودن. "
                    "در smokingHabit تفاوت فرد غیرسیگاری با فرد سیگاری را ناسازگاری مهم بدانید. "
                    "در sensitivities و interests فقط اشتراک یا تعارض کلی را بررسی کنید. "
                    "درصدها تخمین سازگاری برای کمک به انتخاب هستند، نه تضمین قطعی. "
                    "reason را فارسی، کوتاه، محترمانه و مستند به داده‌های ورودی بنویسید. "
                    "در توضیح سازگاری دانشجویان، مقدار دقیق حساسیت‌ها، عادت‌ها یا جزئیات خصوصی فرد مقابل را افشا نکنید؛ "
                    "فقط دلیل کلی سازگاری مانند هماهنگی در سبک مطالعه یا برنامه روزانه را بیان کنید. "
                    "نام، ایمیل، شماره تلفن، کد ملی، نام کاربری یا شناسه واقعی تولید نکنید. "
                    "در آرایه rooms همه اتاق‌های ورودی را امتیازدهی کنید؛ در آرایه students همه ساکنان ورودی را. "
                    "فقط JSON مطابق schema برگردانید."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {"requester": requester_payload, "rooms": rooms_payload},
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
            },
        ],
        "max_completion_tokens": max_tokens,
        "temperature": 0.2,
        "reasoning_effort": "low",
        "include_reasoning": False,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "roomio_room_and_student_matching",
                "strict": True,
                "schema": _groq_response_schema(),
            },
        },
    }
    request = Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "RoomioBackend/1.0",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            response_data = json.loads(response.read().decode("utf-8"))
        content = response_data["choices"][0]["message"].get("content")
        if not content:
            finish_reason = response_data.get("choices", [{}])[0].get("finish_reason")
            logger.warning("Groq returned empty matching output (finish_reason=%s).", finish_reason)
            raise AIProviderError("پاسخ مدل هوش مصنوعی خالی بود؛ دوباره تلاش کنید.")
        parsed = json.loads(content)
    except HTTPError as exc:
        headers = exc.headers or {}

        request_id = (
            headers.get("x-request-id")
            or headers.get("x-groq-id")
        )

        cf_ray = headers.get("cf-ray")
        server = headers.get("server")

        try:
            error_body = exc.read().decode(
                "utf-8",
                errors="replace"
            )
        except Exception:
            error_body = "Could not read error response"

        logger.error(
            "Groq API Error | status=%s | request_id=%s "
            "| cf_ray=%s | server=%s | body=%s",
            exc.code,
            request_id,
            cf_ray,
            server,
            error_body[:1500],
        )

        if exc.code == 429:
            raise AIProviderError(
                "سهمیه درخواست هوش مصنوعی موقتاً تمام شده است."
            ) from exc

        raise AIProviderError(
            "سرویس هوش مصنوعی موقتاً پاسخ‌گو نیست."
        ) from exc
    except (URLError, TimeoutError) as exc:
        logger.warning("Groq connection failed (%s).", type(exc).__name__)
        raise AIProviderError("ارتباط با سرویس هوش مصنوعی برقرار نشد.") from exc
    except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
        logger.warning("Groq returned an invalid AI matching response.")
        raise AIProviderError("ساختار پاسخ سرویس هوش مصنوعی معتبر نبود.") from exc

    if not isinstance(parsed, dict):
        raise AIProviderError("ساختار پاسخ سرویس هوش مصنوعی معتبر نیست.")
    if not isinstance(parsed.get("rooms"), list) or not isinstance(parsed.get("students"), list):
        raise AIProviderError("دو فهرست پیشنهاد اتاق و دانشجو در پاسخ AI وجود ندارند.")
    return parsed


def _validate_batch_result(result, *, room_keys, student_keys, room_key_by_student_key):
    """Reject omitted, duplicated, invented, or out-of-range model results."""
    validated_rooms = {}
    for item in result["rooms"]:
        if not isinstance(item, dict):
            raise AIProviderError("یکی از پیشنهادهای اتاق ساختار نامعتبر دارد.")
        key = item.get("candidateKey")
        score = item.get("compatibilityPercent")
        reason = item.get("reason")
        if key not in room_keys or key in validated_rooms:
            raise AIProviderError("شناسه اتاق در پاسخ هوش مصنوعی نامعتبر یا تکراری است.")
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
            raise AIProviderError("درصد سازگاری اتاق باید عددی بین صفر تا صد باشد.")
        if not isinstance(reason, str) or not reason.strip():
            raise AIProviderError("دلیل پیشنهاد اتاق خالی است.")
        validated_rooms[key] = {"percent": score, "reason": reason.strip()[:500]}

    validated_students = {}
    for item in result["students"]:
        if not isinstance(item, dict):
            raise AIProviderError("یکی از نتایج سازگاری دانشجویان ساختار نامعتبر دارد.")
        key = item.get("candidateKey")
        room_key = item.get("roomCandidateKey")
        score = item.get("compatibilityPercent")
        reason = item.get("reason")
        if key not in student_keys or key in validated_students:
            raise AIProviderError("شناسه دانشجو در پاسخ هوش مصنوعی نامعتبر یا تکراری است.")
        if room_key != room_key_by_student_key.get(key):
            raise AIProviderError("ارتباط دانشجو با اتاق در پاسخ هوش مصنوعی معتبر نیست.")
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
            raise AIProviderError("درصد سازگاری دانشجو باید عددی بین صفر تا صد باشد.")
        if not isinstance(reason, str) or not reason.strip():
            raise AIProviderError("دلیل سازگاری دانشجو خالی است.")
        validated_students[key] = {
            "percent": score,
            "reason": reason.strip()[:500],
            "room_key": room_key,
        }

    if set(validated_rooms) != set(room_keys):
        raise AIProviderError("پاسخ هوش مصنوعی برای همه اتاق‌های این بخش تولید نشد.")
    if set(validated_students) != set(student_keys):
        raise AIProviderError("پاسخ هوش مصنوعی برای همه دانشجویان این بخش تولید نشد.")
    return validated_rooms, validated_students


def _build_groq_batches(*, rooms, occupants_by_room, batch_size):
    """Build de-identified room batches and request-local maps to DB rows."""
    room_batches = []
    room_index = 0
    student_index = 0
    for offset in range(0, len(rooms), batch_size):
        batch_rooms = rooms[offset:offset + batch_size]
        payload_rooms = []
        rooms_by_key = {}
        students_by_key = {}
        room_key_by_student_key = {}

        for room in batch_rooms:
            room_index += 1
            room_key = f"room_candidate_{room_index}"
            room["candidate_key"] = room_key
            occupants = occupants_by_room.get(room["room_id"], [])
            # Assign temporary keys. No real student ID is sent to Groq.
            payload_room = {**room, "candidate_key": room_key}
            roommate_key_map = {}
            room_payload = _room_ai_payload(
                payload_room,
                occupants,
                room_key=room_key,
                roommate_key_map=roommate_key_map,
            )
            payload_rooms.append(room_payload)
            rooms_by_key[room_key] = room
            for key, details in roommate_key_map.items():
                student_index += 1
                details["match_number"] = student_index
                students_by_key[key] = details
                room_key_by_student_key[key] = room_key

        room_batches.append({
            "rooms_payload": payload_rooms,
            "rooms_by_key": rooms_by_key,
            "students_by_key": students_by_key,
            "room_key_by_student_key": room_key_by_student_key,
        })
    return room_batches


def generate_ai_recommendations(*, user_id, introduction):
    """Return top-five room matches and all anonymous current-student matches."""
    requester = _get_requester_profile(user_id=user_id, introduction=introduction)
    rooms = _get_candidate_rooms(requester=requester)
    if not rooms:
        generated_at = timezone.now()
        model = getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b")
        _save_ai_matching_results(
            user_id=user_id,
            student_profile_id=requester["student_profile_id"],
            organization_id=requester["organization_id"],
            room_results=[],
            student_results=[],
            model=model,
            generated_at=generated_at,
        )
        return {
            "organizationId": requester["organization_id"],
            "rooms": [],
            "students": [],
            "meta": {
                "roomsAnalyzed": 0,
                "roomsReturned": 0,
                "studentsAnalyzed": 0,
                "provider": "groq",
                "model": model,
                "generatedAt": generated_at.isoformat(),
            },
        }

    room_ids = [room["room_id"] for room in rooms]
    occupants_by_room = _get_room_occupants(
        room_ids=room_ids,
        organization_id=requester["organization_id"],
        exclude_student_profile_id=requester["student_profile_id"],
    )

    batch_size = max(1, min(10, int(getattr(settings, "AI_MATCHING_GROQ_BATCH_SIZE", 5))))
    batches = _build_groq_batches(
        rooms=rooms,
        occupants_by_room=occupants_by_room,
        batch_size=batch_size,
    )
    requester_payload = _requester_ai_payload(requester)
    room_scores = {}
    student_scores = {}

    for batch in batches:
        expected_room_keys = set(batch["rooms_by_key"])
        expected_student_keys = set(batch["students_by_key"])
        result = _call_groq(
            requester_payload=requester_payload,
            rooms_payload=batch["rooms_payload"],
        )
        parsed_rooms, parsed_students = _validate_batch_result(
            result,
            room_keys=expected_room_keys,
            student_keys=expected_student_keys,
            room_key_by_student_key=batch["room_key_by_student_key"],
        )
        for room_key, score_data in parsed_rooms.items():
            room_scores[batch["rooms_by_key"][room_key]["room_id"]] = score_data
        for student_key, score_data in parsed_students.items():
            source = batch["students_by_key"][student_key]
            room = next(
                room for room in batch["rooms_by_key"].values()
                if room["candidate_key"] == score_data["room_key"]
            )
            student_scores[student_key] = {
                **score_data,
                "match_number": source["match_number"],
                "room_id": source["room_id"],
                "room_number": room["room_number"],
                "block_name": room["block_name"],
            }

    room_results = []
    for room in rooms:
        score = room_scores.get(room["room_id"])
        if score is None:
            raise AIProviderError("امتیاز یکی از اتاق‌ها در پاسخ AI وجود ندارد.")
        room_results.append({
            "id": room["room_id"],
            "roomNumber": str(room["room_number"]),
            "buildingName": room["block_name"],
            "floor": room["floor_number"],
            "area": room["area_sqm"],
            "capacity": room["capacity"],
            "occupiedBeds": room["occupied_beds"],
            "pendingBeds": room["pending_beds"],
            "availableBeds": room["available_beds"],
            "facilities": room["facilities"],
            "amenities": room["amenities"],
            "compatibilityPercent": score["percent"],
            "reason": score["reason"],
        })

    room_results.sort(key=lambda item: item["compatibilityPercent"], reverse=True)
    top_rooms = room_results[:5]

    student_results = []
    for item in student_scores.values():
        student_results.append({
            "roomId": item["room_id"],
            "roomNumber": str(item["room_number"]),
            "buildingName": item["block_name"],
            "compatibilityPercent": item["percent"],
            "reason": item["reason"],
        })
    student_results.sort(key=lambda item: item["compatibilityPercent"], reverse=True)
    for rank, item in enumerate(student_results, start=1):
        item["matchLabel"] = f"هم‌اتاقی {rank}"

    # Persist all analyzed rooms (not only the top five) so the reservation
    # room-list API can show the last generated score for every analyzed room.
    generated_at = timezone.now()
    model = getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b")
    _save_ai_matching_results(
        user_id=user_id,
        student_profile_id=requester["student_profile_id"],
        organization_id=requester["organization_id"],
        room_results=room_results,
        student_results=student_results,
        model=model,
        generated_at=generated_at,
    )

    return {
        "organizationId": requester["organization_id"],
        "rooms": top_rooms,
        "students": student_results,
        "meta": {
            "roomsAnalyzed": len(rooms),
            "roomsReturned": len(top_rooms),
            "studentsAnalyzed": len(student_results),
            "provider": "groq",
            "model": model,
            "generatedAt": generated_at.isoformat(),
        },
    }

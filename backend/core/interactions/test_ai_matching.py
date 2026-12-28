import unittest

from dormitories.services import (
    _build_ai_room_matching_index,
    _serialize_ai_matching_for_room,
)

from interactions.ai_matching import (
    _build_groq_batches,
    _redact_introduction,
    _save_ai_matching_results,
    get_saved_ai_recommendations,
    _validate_batch_result,
    _requester_profile_is_complete,
    AIProviderError,
)




class AIRequesterProfileCompletenessTests(unittest.TestCase):
    def test_guest_policy_is_optional_for_completed_profile(self):
        requester = {
            "major": "Computer Science",
            "degree": "BACHELOR",
            "entry_year": 1403,
            "sleep_schedule": "NORMAL",
            "cleanliness_sensitivity": 3,
            "noise_tolerance": 2,
            "study_habits": "سکوت کامل",
            "social_level": 3,
            "guest_policy": None,
            "smoking_habit": "NONE",
            "is_completed": True,
            "completed_at": "2026-12-16T09:38:35Z",
        }
        self.assertTrue(_requester_profile_is_complete(requester))

    def test_missing_required_lifestyle_value_still_blocks(self):
        requester = {
            "major": "Computer Science",
            "degree": "BACHELOR",
            "entry_year": 1403,
            "sleep_schedule": "NORMAL",
            "cleanliness_sensitivity": 3,
            "noise_tolerance": 2,
            "study_habits": "سکوت کامل",
            "social_level": 3,
            "guest_policy": None,
            "smoking_habit": None,
            "is_completed": True,
            "completed_at": "2026-12-16T09:38:35Z",
        }
        self.assertFalse(_requester_profile_is_complete(requester))


class AIIntroductionRedactionTests(unittest.TestCase):
    def test_removes_email_phone_national_id_and_url(self):
        value = (
            "ایمیل test@example.com، تلفن 09123456789، "
            "کد 0012345678 و سایت https://example.com"
        )
        result = _redact_introduction(value)
        self.assertNotIn("test@example.com", result)
        self.assertNotIn("09123456789", result)
        self.assertNotIn("0012345678", result)
        self.assertNotIn("https://example.com", result)


class AIBatchValidationTests(unittest.TestCase):
    def setUp(self):
        self.result = {
            "rooms": [
                {
                    "candidateKey": "room_candidate_1",
                    "compatibilityPercent": 91,
                    "reason": "امکانات اتاق با ترجیحات شما تناسب دارد.",
                }
            ],
            "students": [
                {
                    "candidateKey": "student_candidate_1_1",
                    "roomCandidateKey": "room_candidate_1",
                    "compatibilityPercent": 88,
                    "reason": "هماهنگی مناسبی در سبک زندگی دیده می‌شود.",
                }
            ],
        }

    def test_accepts_complete_result(self):
        rooms, students = _validate_batch_result(
            self.result,
            room_keys={"room_candidate_1"},
            student_keys={"student_candidate_1_1"},
            room_key_by_student_key={"student_candidate_1_1": "room_candidate_1"},
        )
        self.assertEqual(rooms["room_candidate_1"]["percent"], 91)
        self.assertEqual(students["student_candidate_1_1"]["percent"], 88)

    def test_rejects_missing_room_result(self):
        result = {"rooms": [], "students": self.result["students"]}
        with self.assertRaises(AIProviderError):
            _validate_batch_result(
                result,
                room_keys={"room_candidate_1"},
                student_keys={"student_candidate_1_1"},
                room_key_by_student_key={"student_candidate_1_1": "room_candidate_1"},
            )

    def test_rejects_unknown_student_key(self):
        result = {
            "rooms": self.result["rooms"],
            "students": [dict(self.result["students"][0], candidateKey="forged_key")],
        }
        with self.assertRaises(AIProviderError):
            _validate_batch_result(
                result,
                room_keys={"room_candidate_1"},
                student_keys={"student_candidate_1_1"},
                room_key_by_student_key={"student_candidate_1_1": "room_candidate_1"},
            )

    def test_rejects_mismatched_room_link(self):
        result = {
            "rooms": self.result["rooms"],
            "students": [dict(self.result["students"][0], roomCandidateKey="room_candidate_2")],
        }
        with self.assertRaises(AIProviderError):
            _validate_batch_result(
                result,
                room_keys={"room_candidate_1"},
                student_keys={"student_candidate_1_1"},
                room_key_by_student_key={"student_candidate_1_1": "room_candidate_1"},
            )

    def test_provider_payload_has_no_direct_student_identity(self):
        rooms = [{
            "room_id": 10,
            "room_number": "AI-901",
            "block_name": "AI QA",
            "floor_number": 1,
            "area_sqm": 26.5,
            "capacity": 3,
            "occupied_beds": 2,
            "pending_beds": 0,
            "available_beds": 1,
            "facilities": [],
            "amenities": [],
            "description": None,
        }]
        occupants = {
            10: [{
                "room_id": 10,
                "user_id": 999,
                "student_profile_id": 888,
                "email": "private@example.invalid",
                "student_number": "SECRET-123",
                "major": "Computer Science",
                "degree": "BACHELOR",
                "entry_year": 1403,
                "sleep_schedule": "NORMAL",
                "cleanliness_sensitivity": 3,
                "noise_tolerance": 3,
                "study_habits": "مطالعه در سکوت",
                "social_level": 3,
                "guest_policy": "مهمان محدود",
                "smoking_habit": "NONE",
                "sensitivities": [],
                "interests": ["مطالعه"],
            }]
        }
        batch = _build_groq_batches(rooms=rooms, occupants_by_room=occupants, batch_size=5)[0]
        serialized = str(batch["rooms_payload"])
        self.assertNotIn("999", serialized)
        self.assertNotIn("888", serialized)
        self.assertNotIn("private@example.invalid", serialized)
        self.assertNotIn("SECRET-123", serialized)
        self.assertIn("مطالعه در سکوت", serialized)

    def test_batching_keeps_every_room_and_current_student(self):
        rooms = [
            {
                "room_id": 10, "room_number": "AI-901", "block_name": "AI QA",
                "floor_number": 1, "area_sqm": 26.5, "capacity": 3,
                "occupied_beds": 2, "pending_beds": 0, "available_beds": 1,
                "facilities": [], "amenities": [], "description": None,
            },
            {
                "room_id": 11, "room_number": "AI-902", "block_name": "AI QA",
                "floor_number": 1, "area_sqm": 18.0, "capacity": 2,
                "occupied_beds": 1, "pending_beds": 0, "available_beds": 1,
                "facilities": [], "amenities": [], "description": None,
            },
        ]
        base_profile = {
            "major": "Computer Science", "degree": "BACHELOR", "entry_year": 1403,
            "sleep_schedule": "NORMAL", "cleanliness_sensitivity": 3,
            "noise_tolerance": 3, "study_habits": "مطالعه در سکوت",
            "social_level": 3, "guest_policy": "مهمان محدود",
            "smoking_habit": "NONE", "sensitivities": [], "interests": ["مطالعه"],
        }
        occupants = {
            10: [dict(base_profile), dict(base_profile)],
            11: [dict(base_profile)],
        }
        batches = _build_groq_batches(
            rooms=rooms, occupants_by_room=occupants, batch_size=1
        )
        self.assertEqual(len(batches), 2)
        sent_rooms = [room for batch in batches for room in batch["rooms_payload"]]
        sent_students = [
            occupant
            for room in sent_rooms
            for occupant in room["currentStudents"]
        ]
        self.assertEqual(len(sent_rooms), 2)
        self.assertEqual(len(sent_students), 3)
        self.assertEqual(
            len({item["candidateKey"] for item in sent_students}), 3
        )


class AIRoomMatchingPersistenceShapeTests(unittest.TestCase):
    def setUp(self):
        self.index = _build_ai_room_matching_index(
            room_results=[
                {"id": 8, "compatibilityPercent": 55, "reason": "private reason"},
                {"id": 10, "compatibilityPercent": 60, "reason": "private reason"},
            ],
            student_results=[
                {"roomId": 8, "compatibilityPercent": 95, "matchLabel": "هم‌اتاقی 1"},
                {"roomId": 8, "compatibilityPercent": 30, "matchLabel": "هم‌اتاقی 2"},
                {"roomId": 10, "compatibilityPercent": 45, "matchLabel": "هم‌اتاقی 3"},
            ],
        )

    def test_room_list_shape_contains_only_percentages(self):
        result = _serialize_ai_matching_for_room(8, self.index)
        self.assertEqual(result, {
            "roomCompatibilityPercent": 55,
            "roommateCompatibilityPercents": [95, 30],
        })
        self.assertNotIn("reason", result)
        self.assertNotIn("studentId", result)

    def test_room_without_cached_analysis_returns_null(self):
        self.assertIsNone(_serialize_ai_matching_for_room(999, self.index))
        self.assertIsNone(_serialize_ai_matching_for_room(8, {}))

    def test_empty_room_has_empty_roommate_percent_list(self):
        index = _build_ai_room_matching_index(
            room_results=[{"id": 20, "compatibilityPercent": 77}],
            student_results=[],
        )
        self.assertEqual(
            _serialize_ai_matching_for_room(20, index),
            {"roomCompatibilityPercent": 77, "roommateCompatibilityPercents": []},
        )


class AIResultPersistenceTests(unittest.TestCase):
    def test_upserts_room_and_student_results_as_json(self):
        from unittest.mock import patch, MagicMock
        import json

        cursor = MagicMock()
        context = MagicMock()
        context.__enter__.return_value = cursor
        context.__exit__.return_value = False

        with patch("interactions.ai_matching.connection.cursor", return_value=context):
            _save_ai_matching_results(
                user_id=8,
                student_profile_id=1,
                organization_id=4,
                room_results=[{"id": 10, "compatibilityPercent": 92}],
                student_results=[{"roomId": 10, "compatibilityPercent": 88}],
                model="openai/gpt-oss-120b",
                generated_at="2026-12-27T12:00:00+00:00",
            )

        self.assertEqual(cursor.execute.call_count, 1)
        query, params = cursor.execute.call_args.args
        self.assertIn("ON CONFLICT (student_user_id, organization_id)", query)
        self.assertEqual(params[0:3], [8, 1, 4])
        self.assertEqual(json.loads(params[3]), [{"id": 10, "compatibilityPercent": 92}])
        self.assertEqual(json.loads(params[4]), [{"roomId": 10, "compatibilityPercent": 88}])

class AISavedRecommendationsTests(unittest.TestCase):
    def _mock_cursor_context(self, cursor):
        from unittest.mock import MagicMock
        context = MagicMock()
        context.__enter__.return_value = cursor
        context.__exit__.return_value = False
        return context

    def test_returns_cached_results_without_calling_provider(self):
        from datetime import datetime, timezone
        from unittest.mock import MagicMock, patch

        cursor = MagicMock()
        cursor.fetchone.side_effect = [
            (1, 4),
            (
                [
                    {"id": 10, "compatibilityPercent": 92},
                    {"id": 8, "compatibilityPercent": 85},
                ],
                [
                    {"roomId": 10, "compatibilityPercent": 88, "matchLabel": "هم‌اتاقی 1"}
                ],
                "groq",
                "openai/gpt-oss-120b",
                datetime(2026, 12, 28, 19, 59, tzinfo=timezone.utc),
            ),
        ]
        with patch(
            "interactions.ai_matching.connection.cursor",
            side_effect=[self._mock_cursor_context(cursor), self._mock_cursor_context(cursor)],
        ):
            result = get_saved_ai_recommendations(user_id=9)

        self.assertEqual(result["organizationId"], 4)
        self.assertEqual(len(result["rooms"]), 2)
        self.assertEqual(result["students"][0]["compatibilityPercent"], 88)
        self.assertEqual(result["meta"]["provider"], "groq")
        self.assertTrue(result["meta"]["cached"])
        self.assertEqual(result["meta"]["generatedAt"], "2026-12-28T19:59:00+00:00")

    def test_raises_not_found_when_no_cached_result_exists(self):
        from unittest.mock import MagicMock, patch
        from rest_framework.exceptions import NotFound

        cursor = MagicMock()
        cursor.fetchone.side_effect = [(1, 4), None]
        contexts = [self._mock_cursor_context(cursor), self._mock_cursor_context(cursor)]
        with patch("interactions.ai_matching.connection.cursor", side_effect=contexts):
            with self.assertRaises(NotFound):
                get_saved_ai_recommendations(user_id=9)

    def test_denies_users_without_active_verified_organization(self):
        from unittest.mock import MagicMock, patch
        from rest_framework.exceptions import PermissionDenied

        cursor = MagicMock()
        cursor.fetchone.return_value = None
        with patch(
            "interactions.ai_matching.connection.cursor",
            return_value=self._mock_cursor_context(cursor),
        ):
            with self.assertRaises(PermissionDenied):
                get_saved_ai_recommendations(user_id=999)

if __name__ == "__main__":
    unittest.main()


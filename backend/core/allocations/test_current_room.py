from django.test import SimpleTestCase

from allocations.current_room_services import (
    _build_ai_matching_index,
    _build_lifestyle_view,
    _json_array,
    _roommate_review_cards,
)


class CurrentRoomSerializationTests(SimpleTestCase):
    def test_ai_scores_are_joined_by_profile_id_not_list_order(self):
        index = _build_ai_matching_index(
            [
                {"id": 8, "compatibilityPercent": 60, "reason": "تناسب اتاق"},
            ],
            [
                {
                    "roomId": 8,
                    "studentProfileId": 902,
                    "compatibilityPercent": 40,
                    "reason": "سازگاری کمتر",
                },
                {
                    "roomId": 8,
                    "studentProfileId": 901,
                    "compatibilityPercent": 90,
                    "reason": "سازگاری بیشتر",
                },
            ],
        )

        self.assertEqual(index["rooms"][8]["percent"], 60)
        self.assertEqual(index["students"][(8, 901)]["percent"], 90)
        self.assertEqual(index["students"][(8, 902)]["percent"], 40)

    def test_legacy_ai_result_without_profile_id_does_not_guess(self):
        index = _build_ai_matching_index(
            [{"id": 8, "compatibilityPercent": 60}],
            [{"roomId": 8, "compatibilityPercent": 95}],
        )
        self.assertEqual(index["rooms"][8]["percent"], 60)
        self.assertEqual(index["students"], {})

    def test_lifestyle_view_contains_real_source_values(self):
        view = _build_lifestyle_view(
            {
                "sleep_schedule": "NORMAL",
                "cleanliness_sensitivity": 4,
                "noise_tolerance": 2,
                "study_habits": "سکوت کامل",
                "social_level": 3,
                "guest_policy": None,
                "smoking_habit": "NONE",
                "sensitivities": [],
                "interests": ["مطالعه"],
            }
        )
        self.assertEqual(view["sleep"], "برنامه خواب معمولی")
        self.assertEqual(view["cleanliness"], "حساسیت نظافت: 4/5")
        self.assertEqual(view["study"], "سکوت کامل")
        self.assertEqual(view["social"], "تعامل اجتماعی متعادل")
        self.assertIn("بدون مصرف دخانیات", view["traits"])
        self.assertEqual(view["interests"], ["مطالعه"])

    def test_json_array_handles_jsonb_strings_and_invalid_values(self):
        self.assertEqual(_json_array('["کولر", "یخچال"]'), ["کولر", "یخچال"])
        self.assertEqual(_json_array(None), [])
        self.assertEqual(_json_array("not-json"), [])
        self.assertEqual(_json_array({"unexpected": True}), [])

    def test_roommate_review_cards_are_compatible_with_frontend(self):
        cards = _roommate_review_cards(
            roommate_id=23,
            reviews=[
                {
                    "id": 7,
                    "rating": 5,
                    "comment": "هم‌اتاقی منظمی است.",
                    "createdAt": "2026-12-20T10:00:00+00:00",
                    "author": {
                        "fullName": "دانشجوی نمونه",
                        "avatarUrl": "/media/profile_images/sample.png",
                    },
                }
            ],
        )
        self.assertEqual(cards[0]["roommateId"], 23)
        self.assertEqual(cards[0]["author"], "دانشجوی نمونه")
        self.assertEqual(cards[0]["authorPhoto"], "/media/profile_images/sample.png")
        self.assertEqual(cards[0]["text"], "هم‌اتاقی منظمی است.")

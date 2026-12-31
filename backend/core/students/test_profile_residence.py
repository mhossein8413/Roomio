from django.test import SimpleTestCase

from students.services import _build_room_assignment


class StudentProfileResidenceTests(SimpleTestCase):
    def test_builds_active_room_assignment_using_string_fields(self):
        result = _build_room_assignment(
            {
                "residence_building": "بلوک آزمایشی A",
                "residence_floor": 1,
                "residence_room": "101",
                "residence_bed": "3",
                "residence_status": "active",
            }
        )

        self.assertEqual(
            result,
            {
                "building": "بلوک آزمایشی A",
                "floor": "1",
                "room": "101",
                "bed": "3",
                "status": "active",
            },
        )

    def test_builds_inactive_room_assignment(self):
        result = _build_room_assignment(
            {
                "residence_building": "بلوک قدیمی",
                "residence_floor": 2,
                "residence_room": "205",
                "residence_bed": "1",
                "residence_status": "inactive",
            }
        )

        self.assertEqual(result["status"], "inactive")

    def test_returns_none_when_student_has_no_reservation_history(self):
        self.assertIsNone(_build_room_assignment({"residence_status": None}))

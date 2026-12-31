from django.test import SimpleTestCase

from interactions.api.v1.serializers import RelocationRequestCreateSerializer


class RelocationRequestRoomIdSerializerTests(SimpleTestCase):
    def test_accepts_frontend_camel_case_room_and_bed_ids(self):
        serializer = RelocationRequestCreateSerializer(
            data={
                "roomId": 12,
                "requestedBedId": 34,
                "description": "درخواست جابه‌جایی به اتاق دیگر",
                "requestedMoveDate": "2027-01-10",
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["room_id"], 12)
        self.assertEqual(serializer.validated_data["requested_bed_id"], 34)
        self.assertEqual(serializer.validated_data["reason"], "درخواست جابه‌جایی به اتاق دیگر")

    def test_room_id_is_required(self):
        serializer = RelocationRequestCreateSerializer(
            data={
                "requestedBedId": 34,
                "description": "درخواست جابه‌جایی به اتاق دیگر",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("room_id", serializer.errors)

    def test_accepts_snake_case_room_and_bed_ids(self):
        serializer = RelocationRequestCreateSerializer(
            data={
                "room_id": 12,
                "requested_bed_id": 34,
                "reason": "درخواست جابه‌جایی",
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["room_id"], 12)

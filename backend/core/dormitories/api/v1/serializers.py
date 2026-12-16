
from rest_framework import serializers


class BlockCreateSerializer(serializers.Serializer):
    """
    Validate data for creating a dormitory block.
    """

    name = serializers.CharField(
        max_length=100,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )

    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        trim_whitespace=True,
    )

    def validate_name(self, value):
        return value.strip()

    def validate_description(self, value):
        if value is not None:
            value = value.strip()

        return value or None


class RoomCreateSerializer(serializers.Serializer):
    """
    Validate data for creating a room.
    """

    room_number = serializers.CharField(
        max_length=20,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )

    floor_number = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=-32768,
        max_value=32767,
    )

    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        trim_whitespace=True,
    )

    def validate_room_number(self, value):
        return value.strip()

    def validate_description(self, value):
        if value is not None:
            value = value.strip()

        return value or None
class BedCreateSerializer(serializers.Serializer):
    """
    Validate data for creating a bed.
    """

    bed_number = serializers.CharField(
        max_length=20,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )

    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        trim_whitespace=True,
    )

    def validate_bed_number(self, value):
        return value.strip()

    def validate_description(self, value):
        if value is not None:
            value = value.strip()

        return value or None


class StudentRoomListQuerySerializer(serializers.Serializer):
    """
    Validate student room search and filtering parameters.
    """

    search = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        trim_whitespace=True,
    )

    building = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        trim_whitespace=True,
    )

    floor = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    capacity = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=100,
    )

    status = serializers.ChoiceField(
        choices=[
            "all",
            "available",
            "partial",
            "full",
        ],
        required=False,
        default="all",
    )

    balcony = serializers.BooleanField(
        required=False,
        allow_null=True,
    )

    private_bath = serializers.BooleanField(
        required=False,
        allow_null=True,
    )

    sort_by = serializers.ChoiceField(
        choices=[
            "newest",
            "floor",
            "capacity",
        ],
        required=False,
        default="newest",
    )

    page = serializers.IntegerField(
        required=False,
        min_value=1,
        default=1,
    )

    page_size = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=50,
        default=12,
    )

    def validate_floor(self, value):
        value = value.strip()

        if not value or value.lower() == "all":
            return None

        try:
            floor = int(value)
        except ValueError:
            raise serializers.ValidationError(
                "شماره طبقه باید عدد صحیح باشد."
            )

        if not -32768 <= floor <= 32767:
            raise serializers.ValidationError(
                "شماره طبقه خارج از محدوده مجاز است."
            )

        return floor

    def validate_building(self, value):
        value = value.strip()

        if not value or value.lower() == "all":
            return None

        return value

    def validate_search(self, value):
        return value.strip() or None

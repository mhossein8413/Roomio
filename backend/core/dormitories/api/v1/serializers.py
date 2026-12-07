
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
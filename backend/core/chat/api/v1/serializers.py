from rest_framework import serializers

from chat.services import MAX_MESSAGE_LENGTH


class StudentChatMessagesQuerySerializer(serializers.Serializer):
    """Validate message pagination parameters."""

    page = serializers.IntegerField(required=False, min_value=1, default=1)
    page_size = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=100,
        default=30,
    )


class StudentChatMessageCreateSerializer(serializers.Serializer):
    """Validate a message sent to the student's current room conversation."""

    content = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=MAX_MESSAGE_LENGTH,
    )

    def validate_content(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("متن پیام الزامی است.")
        return value

from rest_framework import serializers


class RelocationRequestCreateSerializer(serializers.Serializer):
    """Validate the payload for a student's bed relocation request."""

    requested_bed_id = serializers.IntegerField(min_value=1)
    requested_move_date = serializers.DateField(
        required=False,
        allow_null=True,
    )
    reason = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=500,
    )

    def validate_reason(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("دلیل درخواست الزامی است.")
        return value


class RelocationRequestListQuerySerializer(serializers.Serializer):
    direction = serializers.ChoiceField(
        choices=("ALL", "SENT", "RECEIVED"),
        default="ALL",
    )
    status = serializers.ChoiceField(
        choices=("ALL", "WAITING_STUDENT", "PENDING", "APPROVED", "REJECTED", "CANCELLED"),
        default="ALL",
    )
    page = serializers.IntegerField(min_value=1, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=100, default=20)

    def to_internal_value(self, data):
        normalized = data.copy()
        for key in ("direction", "status"):
            value = normalized.get(key)
            if isinstance(value, str):
                normalized[key] = value.upper()
        return super().to_internal_value(normalized)


class RelocationRequestRespondSerializer(serializers.Serializer):
    response = serializers.ChoiceField(choices=("ACCEPT", "REJECT"))
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        max_length=500,
    )

    def validate_response(self, value):
        return value.upper()


# Backward-compatible name used by the create view from the previous step.
RelocationRequestCreateSerializerV1 = RelocationRequestCreateSerializer


class OrganizationRelocationRequestListQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=("ALL", "WAITING_STUDENT", "PENDING", "APPROVED", "REJECTED", "CANCELLED"),
        default="ALL",
    )
    page = serializers.IntegerField(min_value=1, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=100, default=20)

    def to_internal_value(self, data):
        normalized = data.copy()
        value = normalized.get("status")
        if isinstance(value, str):
            normalized["status"] = value.upper()
        return super().to_internal_value(normalized)


class OrganizationRelocationRequestReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=("APPROVE", "REJECT"))
    decision_note = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        max_length=500,
    )

    def validate(self, attrs):
        if attrs["action"] == "REJECT" and not attrs.get("decision_note", "").strip():
            raise serializers.ValidationError({
                "decision_note": "برای رد درخواست، ثبت دلیل تصمیم الزامی است."
            })
        return attrs

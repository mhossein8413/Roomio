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


class RoomReviewCreateSerializer(serializers.Serializer):
    """Validate a student's rating and comment for their current room."""

    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=2000,
    )

    def validate_comment(self, value):
        comment = value.strip()
        if not comment:
            raise serializers.ValidationError("متن نظر اتاق الزامی است.")
        return comment


class StudentReviewCreateSerializer(serializers.Serializer):
    """Validate a student's review for a current or former roommate."""

    target_student_id = serializers.IntegerField(min_value=1)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=2000,
    )

    def validate_comment(self, value):
        comment = value.strip()
        if not comment:
            raise serializers.ValidationError("متن نظر برای دانشجو الزامی است.")
        return comment


class OrganizationReviewListQuerySerializer(serializers.Serializer):
    """Validate filters for an organization's room and student reviews."""

    type = serializers.ChoiceField(
        choices=("ALL", "ROOM", "STUDENT"),
        required=False,
        default="ALL",
    )
    status = serializers.ChoiceField(
        choices=("ALL", "PENDING", "PUBLISHED", "HIDDEN"),
        required=False,
        default="ALL",
    )
    rating = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=5,
    )
    search = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=150,
        trim_whitespace=True,
    )
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    page_size = serializers.IntegerField(
        required=False, min_value=1, max_value=100, default=20
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        for key in ("type", "status"):
            value = normalized.get(key)
            if isinstance(value, str):
                normalized[key] = value.upper()
        return super().to_internal_value(normalized)


class OrganizationReviewModerationSerializer(serializers.Serializer):
    """Validate moderation status changes by an organization admin."""

    status = serializers.ChoiceField(choices=("PENDING", "PUBLISHED", "HIDDEN"))
    moderation_note = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=2000,
        trim_whitespace=True,
    )

    def validate_status(self, value):
        return value.upper()

    def validate(self, attrs):
        note = (attrs.get("moderation_note") or "").strip()
        attrs["moderation_note"] = note or None
        return attrs


class PublishedReviewsQuerySerializer(serializers.Serializer):
    """Validate pagination parameters for student-visible published reviews."""

    page = serializers.IntegerField(required=False, min_value=1, default=1)
    page_size = serializers.IntegerField(
        required=False, min_value=1, max_value=100, default=20
    )

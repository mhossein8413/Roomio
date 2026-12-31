from rest_framework import serializers


class RelocationRequestCreateSerializer(serializers.Serializer):
    """Accept the frontend camelCase transfer payload and legacy snake_case."""

    room_id = serializers.IntegerField(min_value=1)
    requested_bed_id = serializers.IntegerField(min_value=1)
    requested_move_date = serializers.DateField(required=False, allow_null=True)
    reason = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=500,
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        aliases = {
            "roomId": "room_id",
            "requestedBedId": "requested_bed_id",
            "requestedMoveDate": "requested_move_date",
            "description": "reason",
        }
        for public_name, internal_name in aliases.items():
            if public_name in normalized and internal_name not in normalized:
                normalized[internal_name] = normalized[public_name]
        return super().to_internal_value(normalized)

    def validate_reason(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("دلیل درخواست الزامی است.")
        return value


class RelocationRequestListQuerySerializer(serializers.Serializer):
    direction = serializers.ChoiceField(
        choices=("ALL", "SENT", "RECEIVED"), default="ALL"
    )
    status = serializers.ChoiceField(
        choices=(
            "ALL", "WAITING_STUDENT", "PENDING", "PENDING_ADMIN",
            "APPROVED", "REJECTED", "CANCELLED",
        ),
        default="ALL",
    )
    page = serializers.IntegerField(min_value=1, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=100, default=20)

    def to_internal_value(self, data):
        normalized = data.copy()
        if "pageSize" in normalized and "page_size" not in normalized:
            normalized["page_size"] = normalized["pageSize"]
        for key in ("direction", "status"):
            value = normalized.get(key)
            if isinstance(value, str):
                normalized[key] = value.upper()
        return super().to_internal_value(normalized)


class RelocationRequestRespondSerializer(serializers.Serializer):
    response = serializers.ChoiceField(
        choices=("ACCEPT", "REJECT"), required=False
    )
    accepted = serializers.BooleanField(required=False)
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        max_length=500,
    )
    response_note = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        max_length=500,
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        if "responseNote" in normalized and "response_note" not in normalized:
            normalized["response_note"] = normalized["responseNote"]
        if "note" not in normalized and "response_note" in normalized:
            normalized["note"] = normalized["response_note"]
        if "response" not in normalized and "accepted" in normalized:
            accepted = normalized.get("accepted")
            normalized["response"] = "ACCEPT" if accepted in (True, "true", "True", 1, "1") else "REJECT"
        return super().to_internal_value(normalized)

    def validate(self, attrs):
        if not attrs.get("response"):
            raise serializers.ValidationError({
                "response": "پاسخ درخواست را مشخص کنید."
            })
        attrs["response"] = attrs["response"].upper()
        attrs["note"] = (attrs.get("note") or "").strip() or None
        return attrs


# Backward-compatible name used by older integrations.
RelocationRequestCreateSerializerV1 = RelocationRequestCreateSerializer


class OrganizationRelocationRequestListQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=("ALL", "PENDING", "APPROVED", "REJECTED"),
        default="ALL",
    )
    page = serializers.IntegerField(min_value=1, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=100, default=20)
    search = serializers.CharField(required=False, allow_blank=True, max_length=150)

    def to_internal_value(self, data):
        normalized = data.copy()
        if "pageSize" in normalized and "page_size" not in normalized:
            normalized["page_size"] = normalized["pageSize"]
        value = normalized.get("status")
        if isinstance(value, str):
            normalized["status"] = value.upper()
        return super().to_internal_value(normalized)


class OrganizationRelocationRequestReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=("APPROVE", "REJECT"), required=False
    )
    status = serializers.ChoiceField(
        choices=("approved", "rejected", "APPROVED", "REJECTED"),
        required=False,
    )
    decision_note = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        max_length=500,
    )
    admin_note = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        max_length=500,
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        if "adminNote" in normalized and "admin_note" not in normalized:
            normalized["admin_note"] = normalized["adminNote"]
        if "decisionNote" in normalized and "decision_note" not in normalized:
            normalized["decision_note"] = normalized["decisionNote"]
        if "decision_note" not in normalized and "admin_note" in normalized:
            normalized["decision_note"] = normalized["admin_note"]
        if "action" not in normalized and "status" in normalized:
            status_value = str(normalized["status"]).upper()
            if status_value in {"APPROVED", "REJECTED"}:
                normalized["action"] = "APPROVE" if status_value == "APPROVED" else "REJECT"
        return super().to_internal_value(normalized)

    def validate(self, attrs):
        if not attrs.get("action"):
            raise serializers.ValidationError({
                "status": "وضعیت باید approved یا rejected باشد."
            })
        attrs["action"] = attrs["action"].upper()
        attrs["decision_note"] = (attrs.get("decision_note") or "").strip() or None
        if attrs["action"] == "REJECT" and not attrs["decision_note"]:
            raise serializers.ValidationError({
                "adminNote": "برای رد درخواست، دلیل تصمیم را وارد کنید."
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
    """Validate a review about a verified former/current roommate or floor-mate."""

    target_student_id = serializers.IntegerField(min_value=1)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        max_length=2000,
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        if "targetStudentId" in normalized and "target_student_id" not in normalized:
            normalized["target_student_id"] = normalized["targetStudentId"]
        return super().to_internal_value(normalized)

    def validate_comment(self, value):
        comment = value.strip()
        if not comment:
            raise serializers.ValidationError("متن نظر برای دانشجو الزامی است.")
        return comment


class OrganizationReviewListQuerySerializer(serializers.Serializer):
    """Validate frontend and legacy filters for an organization's reviews."""

    type = serializers.ChoiceField(
        choices=("ALL", "ROOM", "STUDENT"), required=False, default="ALL"
    )
    status = serializers.ChoiceField(
        choices=("ALL", "PENDING", "PUBLISHED", "HIDDEN"),
        required=False,
        default="ALL",
    )
    rating = serializers.IntegerField(required=False, min_value=1, max_value=5)
    search = serializers.CharField(
        required=False, allow_blank=True, max_length=150, trim_whitespace=True
    )
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    page_size = serializers.IntegerField(
        required=False, min_value=1, max_value=100, default=20
    )
    sort_by = serializers.ChoiceField(
        choices=("newest", "oldest", "highest", "lowest"),
        required=False,
        default="newest",
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        aliases = {
            "pageSize": "page_size",
            "sortBy": "sort_by",
        }
        for public_name, internal_name in aliases.items():
            if public_name in normalized and internal_name not in normalized:
                normalized[internal_name] = normalized[public_name]

        review_type = normalized.get("type")
        if isinstance(review_type, str):
            value = review_type.strip().lower()
            normalized["type"] = {
                "all": "ALL",
                "room": "ROOM",
                "person": "STUDENT",
                "student": "STUDENT",
            }.get(value, review_type.upper())

        review_status = normalized.get("status")
        if isinstance(review_status, str):
            normalized["status"] = review_status.strip().upper()

        if isinstance(normalized.get("sort_by"), str):
            normalized["sort_by"] = normalized["sort_by"].strip().lower()

        return super().to_internal_value(normalized)


class OrganizationReviewModerationSerializer(serializers.Serializer):
    """Accept lowercase frontend statuses and legacy uppercase statuses."""

    status = serializers.ChoiceField(choices=("PENDING", "PUBLISHED", "HIDDEN"))
    moderation_note = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=2000,
        trim_whitespace=True,
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        if "moderationNote" in normalized and "moderation_note" not in normalized:
            normalized["moderation_note"] = normalized["moderationNote"]
        value = normalized.get("status")
        if isinstance(value, str):
            normalized["status"] = value.strip().upper()
        return super().to_internal_value(normalized)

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

    def to_internal_value(self, data):
        normalized = data.copy()
        if "pageSize" in normalized and "page_size" not in normalized:
            normalized["page_size"] = normalized["pageSize"]
        return super().to_internal_value(normalized)


class AIRecommendationsRequestSerializer(serializers.Serializer):
    """Accept the student's free-text introduction for room/student matching."""

    introduction = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        min_length=5,
        max_length=2000,
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        # `description` remains an accepted alias for an early frontend form.
        if "introduction" not in normalized and "description" in normalized:
            normalized["introduction"] = normalized["description"]
        return super().to_internal_value(normalized)

    def validate_introduction(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("متن معرفی و ترجیحات خود را وارد کنید.")
        return value

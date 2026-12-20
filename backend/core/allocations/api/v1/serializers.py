from django.utils import timezone
from rest_framework import serializers


class BedReservationCreateSerializer(serializers.Serializer):
    """Accept the frontend camelCase payload (and legacy snake_case aliases)."""

    bedId = serializers.IntegerField(source="bed_id", min_value=1, required=True)
    startDate = serializers.DateField(source="start_date", required=False)
    endDate = serializers.DateField(source="end_date", required=False, allow_null=True)

    def to_internal_value(self, data):
        normalized = data.copy()
        for old_name, new_name in (
            ("bed_id", "bedId"),
            ("start_date", "startDate"),
            ("end_date", "endDate"),
        ):
            if old_name in normalized:
                if new_name in normalized:
                    raise serializers.ValidationError({new_name: "این فیلد را فقط یک بار ارسال کنید."})
                normalized[new_name] = normalized.pop(old_name)
        return super().to_internal_value(normalized)

    def validate(self, attrs):
        today = timezone.localdate()
        start_date = attrs.get("start_date") or today
        end_date = attrs.get("end_date")
        if start_date < today:
            raise serializers.ValidationError({"startDate": "تاریخ شروع رزرو نمی‌تواند در گذشته باشد."})
        if end_date is not None and end_date <= start_date:
            raise serializers.ValidationError({"endDate": "تاریخ پایان باید بعد از تاریخ شروع باشد."})
        return attrs


class _ReservationListQueryBase(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=["all", "pending", "approved", "rejected", "cancelled", "completed"],
        required=False,
    )
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    pageSize = serializers.IntegerField(source="page_size", required=False, min_value=1, max_value=100, default=20)

    def to_internal_value(self, data):
        normalized = data.copy()
        if "page_size" in normalized:
            if "pageSize" in normalized:
                raise serializers.ValidationError({"pageSize": "این فیلد را فقط یک بار ارسال کنید."})
            normalized["pageSize"] = normalized.pop("page_size")
        if "status" in normalized:
            normalized["status"] = str(normalized["status"]).lower()
        return super().to_internal_value(normalized)


class OrganizationBedReservationListQuerySerializer(_ReservationListQueryBase):
    status = serializers.ChoiceField(
        choices=["all", "pending", "approved", "rejected", "cancelled", "completed"],
        required=False,
        default="pending",
    )
    search = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True, max_length=150)
    compatibility = serializers.ChoiceField(
        choices=["all", "excellent", "good", "moderate", "low"],
        required=False,
        default="all",
    )

    def validate_compatibility(self, value):
        if value != "all":
            raise serializers.ValidationError(
                "فیلتر سازگاری تا زمان فعال شدن قابلیت AI در دسترس نیست."
            )
        return value


class StudentBedReservationListQuerySerializer(_ReservationListQueryBase):
    status = serializers.ChoiceField(
        choices=["all", "pending", "approved", "rejected", "cancelled", "completed"],
        required=False,
        default="all",
    )


class BedReservationReviewSerializer(serializers.Serializer):
    # Preferred frontend contract: {status: "approved"|"rejected", rejectionReason?: "..."}
    status = serializers.ChoiceField(choices=["approved", "rejected"], required=False)
    rejectionReason = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=2000, trim_whitespace=True)

    # Backward-compatible aliases for the previous backend contract.
    action = serializers.ChoiceField(choices=["APPROVE", "REJECT"], required=False)
    decision_note = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=2000, trim_whitespace=True)

    def to_internal_value(self, data):
        normalized = data.copy()
        if "rejection_reason" in normalized and "rejectionReason" not in normalized:
            normalized["rejectionReason"] = normalized.pop("rejection_reason")
        if "decision_note" in normalized and "rejectionReason" not in normalized:
            normalized["rejectionReason"] = normalized.pop("decision_note")
        return super().to_internal_value(normalized)

    def validate(self, attrs):
        status_value = attrs.get("status")
        action = attrs.get("action")

        if status_value:
            mapped_action = "APPROVE" if status_value == "approved" else "REJECT"
            if action and action != mapped_action:
                raise serializers.ValidationError({"status": "status و action با یکدیگر مغایرت دارند."})
            action = mapped_action
        if not action:
            raise serializers.ValidationError({"status": "وضعیت approved یا rejected الزامی است."})

        note = (attrs.get("rejectionReason") or attrs.get("decision_note") or "").strip() or None
        if action == "REJECT" and not note:
            raise serializers.ValidationError({"rejectionReason": "برای رد درخواست، ثبت دلیل تصمیم الزامی است."})

        return {"action": action, "decision_note": note}


class OrganizationBedReservationCancelSerializer(serializers.Serializer):
    cancellationReason = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=2000,
        trim_whitespace=True,
    )

    def to_internal_value(self, data):
        normalized = data.copy()
        if "cancellation_reason" in normalized and "cancellationReason" not in normalized:
            normalized["cancellationReason"] = normalized.pop("cancellation_reason")
        return super().to_internal_value(normalized)

    def validate_cancellationReason(self, value):
        return (value or "").strip() or None

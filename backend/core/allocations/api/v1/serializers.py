from django.utils import timezone
from rest_framework import serializers


class BedReservationCreateSerializer(serializers.Serializer):
    """Validate a student's request to reserve an available bed."""

    bed_id = serializers.IntegerField(min_value=1, required=True)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False, allow_null=True)

    def validate(self, attrs):
        today = timezone.localdate()
        start_date = attrs.get("start_date") or today
        end_date = attrs.get("end_date")
        if start_date < today:
            raise serializers.ValidationError({
                "start_date": "تاریخ شروع رزرو نمی‌تواند در گذشته باشد."
            })
        if end_date is not None and end_date <= start_date:
            raise serializers.ValidationError({
                "end_date": "تاریخ پایان باید بعد از تاریخ شروع باشد."
            })
        return attrs


class OrganizationBedReservationListQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=["ALL", "PENDING", "APPROVED", "REJECTED", "CANCELLED", "COMPLETED"],
        required=False,
        default="PENDING",
    )
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    page_size = serializers.IntegerField(required=False, min_value=1, max_value=100, default=20)


class BedReservationReviewSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["APPROVE", "REJECT"], required=True)
    decision_note = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=2000,
        trim_whitespace=True,
    )

    def validate(self, attrs):
        note = (attrs.get("decision_note") or "").strip()
        if attrs["action"] == "REJECT" and not note:
            raise serializers.ValidationError({
                "decision_note": "برای رد درخواست، ثبت دلیل تصمیم الزامی است."
            })
        attrs["decision_note"] = note or None
        return attrs



class StudentBedReservationListQuerySerializer(serializers.Serializer):
    """Validate filters and pagination for the student's reservation history."""

    status = serializers.ChoiceField(
        choices=["ALL", "PENDING", "APPROVED", "REJECTED", "CANCELLED", "COMPLETED"],
        required=False,
        default="ALL",
    )
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    page_size = serializers.IntegerField(required=False, min_value=1, max_value=100, default=20)

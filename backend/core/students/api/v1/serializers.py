from rest_framework import serializers

from accounts.security import normalize_national_id


class StudentCreateSerializer(serializers.Serializer):

    first_name = serializers.CharField(
        max_length=100,
        trim_whitespace=True,
    )

    last_name = serializers.CharField(
        max_length=100,
        trim_whitespace=True,
    )

    student_number = serializers.CharField(
        max_length=50,
        trim_whitespace=True,
    )

    national_id = serializers.CharField(
        max_length=10,
        write_only=True,
        trim_whitespace=True,
    )

    phone_number = serializers.CharField(
        max_length=20,
        trim_whitespace=True,
    )

    student_email = serializers.EmailField(
        max_length=254,
    )

    def validate_national_id(self, value):

        try:
            return normalize_national_id(value)

        except ValueError:
            raise serializers.ValidationError(
                "کد ملی باید دقیقاً ۱۰ رقم باشد."
            )

    def validate_student_email(self, value):

        return value.strip().lower()

class StudentListQuerySerializer(serializers.Serializer):
    page = serializers.IntegerField(
        required=False,
        default=1,
        min_value=1
    )

    page_size = serializers.IntegerField(
        required=False,
        default=10,
        min_value=1,
        max_value=100
    )
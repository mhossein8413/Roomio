from rest_framework import serializers

def normalize_digits(value: str) -> str:
    """
    Convert Persian and Arabic digits to English digits.
    """
    digit_map = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789"
    )
    return value.translate(digit_map)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(
        required=False,
        allow_blank=False,
        trim_whitespace=True,
        max_length=80
    )

    email = serializers.EmailField(
        required=False,
        allow_blank=False,
        max_length=254
    )

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=128
    )

    def validate(self, attrs):
        has_username = "username" in attrs
        has_email = "email" in attrs

        # Exactly one login identifier must be provided.
        if has_username == has_email:
            raise serializers.ValidationError(
                "فقط یکی از فیلدهای username یا email باید ارسال شود."
            )

        if has_username:
            attrs["username"] = normalize_digits(attrs["username"])

        if has_email:
            attrs["email"] = attrs["email"].strip().lower()

        return attrs

class RefreshTokenSerializer(serializers.Serializer):
    """
    Validate refresh token request data.
    """

    refresh = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        allow_blank=False,
        max_length=4096,
    )


class ChangePasswordSerializer(serializers.Serializer):
    """
    Validate password change request.
    """

    current_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=128,
    )

    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        min_length=12,
        max_length=128,
    )

    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        max_length=128,
    )

    def validate(self, attrs):

        current_password = attrs["current_password"]
        new_password = attrs["new_password"]
        confirm_password = attrs["confirm_password"]

        # New password must match confirmation
        if new_password != confirm_password:
            raise serializers.ValidationError({
                "confirm_password": (
                    "تکرار رمز عبور جدید با رمز عبور واردشده مطابقت ندارد."
                )
            })

        # New password must be different
        if current_password == new_password:
            raise serializers.ValidationError({
                "new_password": (
                    "رمز عبور جدید باید با رمز عبور فعلی متفاوت باشد."
                )
            })

        return attrs


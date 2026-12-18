import warnings

from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

from accounts.security import normalize_national_id


MAX_PROFILE_IMAGE_SIZE = 5 * 1024 * 1024
MAX_PROFILE_IMAGE_PIXELS = 25_000_000
MAX_PROFILE_IMAGE_DIMENSION = 8000

ALLOWED_PROFILE_IMAGE_FORMATS = {
    "JPEG",
    "PNG",
    "WEBP",
}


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


class StudentProfileFieldsSerializer(serializers.Serializer):
    """
    Validate student personal and academic profile fields.
    """

    major = serializers.CharField(
        required=False,
        allow_null=True,
        max_length=150,
        trim_whitespace=True,
    )

    degree = serializers.ChoiceField(
        required=False,
        allow_null=True,
        choices=[
            "ASSOCIATE",
            "BACHELOR",
            "MASTER",
            "DOCTORATE",
        ],
    )

    entry_year = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1300,
        max_value=1500,
    )

    gender = serializers.ChoiceField(
        required=False,
        allow_null=True,
        choices=[
            "MALE",
            "FEMALE",
            "OTHER",
            "PREFER_NOT_TO_SAY",
        ],
    )

    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=1000,
    )

    father_name = serializers.CharField(
        required=False,
        allow_null=True,
        max_length=100,
        trim_whitespace=True,
    )

    birth_date = serializers.DateField(
        required=False,
        allow_null=True,
    )

    sibling_count = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=0,
        max_value=32767,
    )

    profile_image = serializers.CharField(
        required=False,
        allow_null=True,
        max_length=500,
    )


class StudentLifestyleFieldsSerializer(serializers.Serializer):
    """
    Validate student lifestyle profile fields.
    """

    sleep_schedule = serializers.ChoiceField(
        required=False,
        allow_null=True,
        choices=[
            "EARLY_SLEEPER",
            "NORMAL",
            "NIGHT_OWL",
            "VARIABLE",
        ],
    )

    cleanliness_sensitivity = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
        max_value=5,
    )

    noise_tolerance = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
        max_value=5,
    )

    study_habits = serializers.CharField(
        required=False,
        allow_null=True,
        max_length=100,
        trim_whitespace=True,
    )

    social_level = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
        max_value=5,
    )

    guest_policy = serializers.CharField(
        required=False,
        allow_null=True,
        max_length=100,
        trim_whitespace=True,
    )

    smoking_habit = serializers.ChoiceField(
        required=False,
        allow_null=True,
        choices=[
            "NONE",
            "CIGARETTE",
            "HOOKAH",
            "BOTH",
            "YES",
            "PREFER_NOT_TO_SAY",
        ],
    )

    sensitivities = serializers.ListField(
        required=False,
        child=serializers.CharField(
            max_length=100,
            trim_whitespace=True,
        ),
        max_length=20,
    )

    interests = serializers.ListField(
        required=False,
        child=serializers.CharField(
            max_length=100,
            trim_whitespace=True,
        ),
        max_length=30,
    )


class StudentProfileUpdateSerializer(serializers.Serializer):
    """
    Validate profile completion, partial updates and profile image upload.
    """

    profile = StudentProfileFieldsSerializer(
        required=False,
    )

    lifestyle = StudentLifestyleFieldsSerializer(
        required=False,
    )

    profile_image = serializers.ImageField(
        required=False,
        write_only=True,
        allow_empty_file=False,
    )

    def validate_profile_image(self, value):
        """
        Validate image size, actual image format and dimensions.
        """

        if value.size > MAX_PROFILE_IMAGE_SIZE:
            raise serializers.ValidationError(
                "حجم عکس پروفایل نباید بیشتر از ۵ مگابایت باشد."
            )

        try:
            value.seek(0)

            with warnings.catch_warnings():
                warnings.simplefilter(
                    "error",
                    Image.DecompressionBombWarning,
                )

                with Image.open(value) as image:
                    image_format = image.format
                    width, height = image.size

                    if image_format not in ALLOWED_PROFILE_IMAGE_FORMATS:
                        raise serializers.ValidationError(
                            "فرمت عکس باید JPEG، PNG یا WebP باشد."
                        )

                    if (
                        width > MAX_PROFILE_IMAGE_DIMENSION
                        or height > MAX_PROFILE_IMAGE_DIMENSION
                        or width * height > MAX_PROFILE_IMAGE_PIXELS
                    ):
                        raise serializers.ValidationError(
                            "ابعاد عکس پروفایل بیش از حد مجاز است."
                        )

                    image.verify()

        except (
            UnidentifiedImageError,
            OSError,
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
        ):
            raise serializers.ValidationError(
                "فایل ارسالی یک تصویر معتبر نیست."
            )

        finally:
            value.seek(0)

        return value

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "حداقل یک بخش یا عکس برای ذخیره ارسال کنید."
            )

        if "profile" in attrs and not attrs["profile"]:
            raise serializers.ValidationError({
                "profile": "حداقل یک فیلد از پروفایل را ارسال کنید."
            })

        if "lifestyle" in attrs and not attrs["lifestyle"]:
            raise serializers.ValidationError({
                "lifestyle": "حداقل یک فیلد از سبک زندگی را ارسال کنید."
            })

        # PUT must contain all mandatory profile fields.
        request = self.context.get("request")

        if request and request.method == "PUT":
            required_profile_fields = {
                "major",
                "degree",
                "entry_year",
            }

            required_lifestyle_fields = {
                "sleep_schedule",
                "cleanliness_sensitivity",
                "noise_tolerance",
                "study_habits",
                "social_level",
                "smoking_habit",
            }

            profile_data = attrs.get("profile", {})
            lifestyle_data = attrs.get("lifestyle", {})

            missing_profile = (
                required_profile_fields - set(profile_data.keys())
            )

            missing_lifestyle = (
                required_lifestyle_fields - set(lifestyle_data.keys())
            )

            errors = {}

            if missing_profile:
                errors["profile"] = {
                    "missing_fields": sorted(missing_profile)
                }

            if missing_lifestyle:
                errors["lifestyle"] = {
                    "missing_fields": sorted(missing_lifestyle)
                }

            invalid_profile = [
                field
                for field in required_profile_fields
                if (
                    profile_data.get(field) is None
                    or (
                        isinstance(profile_data.get(field), str)
                        and not profile_data[field].strip()
                    )
                )
            ]

            invalid_lifestyle = [
                field
                for field in required_lifestyle_fields
                if (
                    lifestyle_data.get(field) is None
                    or (
                        isinstance(lifestyle_data.get(field), str)
                        and not lifestyle_data[field].strip()
                    )
                )
            ]

            if invalid_profile:
                errors["profile"] = {
                    **errors.get("profile", {}),
                    "invalid_fields": invalid_profile,
                }

            if invalid_lifestyle:
                errors["lifestyle"] = {
                    **errors.get("lifestyle", {}),
                    "invalid_fields": invalid_lifestyle,
                }

            if errors:
                raise serializers.ValidationError(errors)

        return attrs
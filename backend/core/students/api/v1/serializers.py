import warnings
import re
import unicodedata

from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

from accounts.security import normalize_national_id


MAX_PROFILE_IMAGE_SIZE = 5 * 1024 * 1024
MAX_PROFILE_IMAGE_PIXELS = 25_000_000
MAX_PROFILE_IMAGE_DIMENSION = 8000
ALLOWED_PROFILE_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}

DEGREE_INPUT_MAP = {
    "کاردانی": "ASSOCIATE",
    "کارشناسی": "BACHELOR",
    "کارشناسی ارشد": "MASTER",
    "دکتری": "DOCTORATE",
    "ASSOCIATE": "ASSOCIATE",
    "BACHELOR": "BACHELOR",
    "MASTER": "MASTER",
    "DOCTORATE": "DOCTORATE",
}


def _normalize_digits(value):
    normalized = []
    for char in str(value):
        try:
            normalized.append(str(unicodedata.decimal(char)))
        except ValueError:
            normalized.append(char)
    return "".join(normalized)


class InputAliasSerializer(serializers.Serializer):
    """Accept current frontend camelCase names and legacy snake_case names."""

    input_aliases = {}

    def to_internal_value(self, data):
        normalized = data.copy()
        errors = {}
        for alias, internal_name in self.input_aliases.items():
            if alias not in normalized:
                continue
            alias_value = normalized.get(alias)
            if internal_name in normalized and normalized.get(internal_name) != alias_value:
                errors[alias] = "مقدار این فیلد با نام معادل آن یکسان نیست."
                continue
            normalized[internal_name] = alias_value
            del normalized[alias]
        if errors:
            raise serializers.ValidationError(errors)
        return super().to_internal_value(normalized)


class StudentCreateSerializer(InputAliasSerializer):
    input_aliases = {
        "firstName": "first_name",
        "lastName": "last_name",
        "studentNumber": "student_number",
        "nationalId": "national_id",
        "phone": "phone_number",
        "email": "student_email",
        "entryYear": "entry_year",
    }

    first_name = serializers.CharField(max_length=100, trim_whitespace=True)
    last_name = serializers.CharField(max_length=100, trim_whitespace=True)
    student_number = serializers.CharField(max_length=50, trim_whitespace=True)
    national_id = serializers.CharField(max_length=10, write_only=True, trim_whitespace=True)
    phone_number = serializers.CharField(max_length=20, trim_whitespace=True)
    student_email = serializers.EmailField(max_length=254)
    gender = serializers.CharField(max_length=10)
    major = serializers.CharField(max_length=150, trim_whitespace=True)
    degree = serializers.CharField(max_length=30)
    entry_year = serializers.IntegerField(min_value=1300, max_value=1500)
    status = serializers.ChoiceField(
        choices=("active", "inactive", "suspended"),
        required=False,
        default="active",
    )

    def validate_student_number(self, value):
        value = _normalize_digits(value.strip())
        if not re.fullmatch(r"\d{8,12}", value):
            raise serializers.ValidationError(
                "شماره دانشجویی باید بین ۸ تا ۱۲ رقم باشد."
            )
        return value

    def validate_national_id(self, value):
        try:
            return normalize_national_id(_normalize_digits(value))
        except ValueError:
            raise serializers.ValidationError(
                "کد ملی باید دقیقاً ۱۰ رقم باشد."
            )

    def validate_phone_number(self, value):
        value = _normalize_digits(value.strip())
        if not re.fullmatch(r"09\d{9}", value):
            raise serializers.ValidationError("شماره تماس معتبر نیست.")
        return value

    def validate_student_email(self, value):
        return value.strip().lower()

    def validate_gender(self, value):
        normalized = value.strip().upper()
        if normalized not in {"MALE", "FEMALE"}:
            raise serializers.ValidationError(
                "جنسیت باید مرد یا زن باشد."
            )
        return normalized

    def validate_degree(self, value):
        normalized = value.strip()
        result = DEGREE_INPUT_MAP.get(normalized)
        if result is None:
            raise serializers.ValidationError("مقطع تحصیلی معتبر نیست.")
        return result

    def validate_major(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("رشته تحصیلی الزامی است.")
        return value


class StudentUpdateSerializer(InputAliasSerializer):
    input_aliases = {
        "firstName": "first_name",
        "lastName": "last_name",
        "studentNumber": "student_number",
        "phone": "phone_number",
        "email": "student_email",
        "entryYear": "entry_year",
    }

    first_name = serializers.CharField(required=False, max_length=100, trim_whitespace=True)
    last_name = serializers.CharField(required=False, max_length=100, trim_whitespace=True)
    student_number = serializers.CharField(required=False, max_length=50, trim_whitespace=True)
    phone_number = serializers.CharField(required=False, max_length=20, trim_whitespace=True)
    student_email = serializers.EmailField(required=False, max_length=254)
    major = serializers.CharField(required=False, max_length=150, trim_whitespace=True)
    degree = serializers.CharField(required=False, max_length=30)
    entry_year = serializers.IntegerField(required=False, min_value=1300, max_value=1500)
    gender = serializers.CharField(required=False, max_length=10)
    status = serializers.ChoiceField(
        required=False,
        choices=("active", "inactive", "suspended"),
    )

    def to_internal_value(self, data):
        if "nationalId" in data or "national_id" in data:
            raise serializers.ValidationError({
                "nationalId": "کد ملی پس از ثبت دانشجو قابل ویرایش نیست."
            })
        return super().to_internal_value(data)

    def validate_gender(self, value):
        normalized = value.strip().upper()
        if normalized not in {"MALE", "FEMALE"}:
            raise serializers.ValidationError("جنسیت باید مرد یا زن باشد.")
        return normalized

    def validate_student_number(self, value):
        value = _normalize_digits(value.strip())
        if not re.fullmatch(r"\d{8,12}", value):
            raise serializers.ValidationError(
                "شماره دانشجویی باید بین ۸ تا ۱۲ رقم باشد."
            )
        return value

    def validate_phone_number(self, value):
        value = _normalize_digits(value.strip())
        if not re.fullmatch(r"09\d{9}", value):
            raise serializers.ValidationError("شماره تماس معتبر نیست.")
        return value

    def validate_student_email(self, value):
        return value.strip().lower()

    def validate_degree(self, value):
        result = DEGREE_INPUT_MAP.get(value.strip())
        if result is None:
            raise serializers.ValidationError("مقطع تحصیلی معتبر نیست.")
        return result

    def validate_major(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("رشته تحصیلی نمی‌تواند خالی باشد.")
        return value

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("حداقل یک فیلد برای ویرایش ارسال کنید.")
        return attrs


class StudentListQuerySerializer(InputAliasSerializer):
    input_aliases = {
        "pageSize": "page_size",
        "accommodationStatus": "accommodation",
    }

    page = serializers.IntegerField(required=False, default=1, min_value=1)
    page_size = serializers.IntegerField(required=False, default=10, min_value=1, max_value=100)
    search = serializers.CharField(required=False, allow_blank=True, max_length=100)
    status = serializers.ChoiceField(
        required=False,
        choices=("active", "inactive", "suspended", "all"),
    )
    accommodation = serializers.ChoiceField(
        required=False,
        choices=("accommodated", "waiting", "not-accommodated", "all"),
    )
    gender = serializers.ChoiceField(
        required=False,
        choices=("male", "female", "all"),
    )

    def validate_search(self, value):
        return value.strip()


class StudentProfileFieldsSerializer(InputAliasSerializer):
    input_aliases = {
        "entryYear": "entry_year",
        "fatherName": "father_name",
        "birthDate": "birth_date",
        "siblingCount": "sibling_count",
    }

    major = serializers.CharField(required=False, allow_null=True, max_length=150, trim_whitespace=True)
    degree = serializers.ChoiceField(
        required=False,
        allow_null=True,
        choices=("ASSOCIATE", "BACHELOR", "MASTER", "DOCTORATE"),
    )
    entry_year = serializers.IntegerField(required=False, allow_null=True, min_value=1300, max_value=1500)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=1000)
    father_name = serializers.CharField(required=False, allow_null=True, max_length=100, trim_whitespace=True)
    birth_date = serializers.DateField(required=False, allow_null=True)
    sibling_count = serializers.IntegerField(required=False, allow_null=True, min_value=0, max_value=32767)


class StudentLifestyleFieldsSerializer(InputAliasSerializer):
    input_aliases = {
        "sleepSchedule": "sleep_schedule",
        "cleanlinessSensitivity": "cleanliness_sensitivity",
        "noiseTolerance": "noise_tolerance",
        "studyHabits": "study_habits",
        "socialLevel": "social_level",
        "guestPolicy": "guest_policy",
        "smokingHabit": "smoking_habit",
    }

    sleep_schedule = serializers.ChoiceField(
        required=False,
        allow_null=True,
        choices=("EARLY_SLEEPER", "NORMAL", "NIGHT_OWL", "VARIABLE"),
    )
    cleanliness_sensitivity = serializers.IntegerField(required=False, allow_null=True, min_value=1, max_value=5)
    noise_tolerance = serializers.IntegerField(required=False, allow_null=True, min_value=1, max_value=5)
    study_habits = serializers.CharField(required=False, allow_null=True, max_length=100, trim_whitespace=True)
    social_level = serializers.IntegerField(required=False, allow_null=True, min_value=1, max_value=5)
    guest_policy = serializers.CharField(required=False, allow_null=True, max_length=100, trim_whitespace=True)
    smoking_habit = serializers.ChoiceField(
        required=False,
        allow_null=True,
        choices=("NONE", "CIGARETTE", "HOOKAH", "BOTH", "YES", "PREFER_NOT_TO_SAY"),
    )
    sensitivities = serializers.ListField(
        required=False,
        child=serializers.CharField(max_length=100, trim_whitespace=True),
        max_length=20,
    )
    interests = serializers.ListField(
        required=False,
        child=serializers.CharField(max_length=100, trim_whitespace=True),
        max_length=30,
    )


class StudentProfileUpdateSerializer(InputAliasSerializer):
    input_aliases = {"profileImage": "profile_image"}

    profile = StudentProfileFieldsSerializer(required=False)
    lifestyle = StudentLifestyleFieldsSerializer(required=False)
    profile_image = serializers.ImageField(
        required=False,
        write_only=True,
        allow_empty_file=False,
    )

    def validate_profile_image(self, value):
        if value.size > MAX_PROFILE_IMAGE_SIZE:
            raise serializers.ValidationError(
                "حجم عکس پروفایل نباید بیشتر از ۵ مگابایت باشد."
            )
        try:
            value.seek(0)
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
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
            raise serializers.ValidationError("فایل ارسالی یک تصویر معتبر نیست.")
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

        request = self.context.get("request")
        if request and request.method == "PUT":
            required_profile_fields = {"major", "degree", "entry_year"}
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
            missing_profile = required_profile_fields - set(profile_data.keys())
            missing_lifestyle = required_lifestyle_fields - set(lifestyle_data.keys())
            errors = {}
            if missing_profile:
                errors["profile"] = {"missing_fields": sorted(missing_profile)}
            if missing_lifestyle:
                errors["lifestyle"] = {"missing_fields": sorted(missing_lifestyle)}

            invalid_profile = [
                field for field in required_profile_fields
                if profile_data.get(field) is None
                or (isinstance(profile_data.get(field), str) and not profile_data[field].strip())
            ]
            invalid_lifestyle = [
                field for field in required_lifestyle_fields
                if lifestyle_data.get(field) is None
                or (isinstance(lifestyle_data.get(field), str) and not lifestyle_data[field].strip())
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

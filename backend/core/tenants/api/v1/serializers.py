from rest_framework import serializers
from accounts.security import normalize_national_id

ORGANIZATION_TYPES = (
    ("UNIVERSITY", "University"),
    ("PRIVATE_OPERATOR", "Private Operator"),
    ("INDIVIDUAL_OWNER", "Individual Owner"),
)


class OrganizationSerializer(serializers.Serializer):
    """
    Validate organization creation data.
    """

    name = serializers.CharField(
        max_length=150,
        trim_whitespace=True,
    )

    organization_type = serializers.ChoiceField(
        choices=ORGANIZATION_TYPES,
    )

    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
    )

    contact_phone = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=20,
    )

    contact_email = serializers.EmailField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=254,
    )

    address = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
    )

    def validate_contact_phone(self, value):
        if value is not None:
            value = value.strip()

        return value or None

    def validate_contact_email(self, value):
        if value is not None:
            value = value.strip().lower()

        return value or None

    def validate_description(self, value):
        if value is not None:
            value = value.strip()

        return value or None

    def validate_address(self, value):
        if value is not None:
            value = value.strip()

        return value or None

class OrganizationAdminCreateSerializer(serializers.Serializer):
    """
    Validate data for creating an organization administrator.
    """

    username = serializers.CharField(
        max_length=80,
        trim_whitespace=True,
        allow_blank=False,
    )

    first_name = serializers.CharField(
        max_length=100,
        trim_whitespace=True,
        allow_blank=False,
    )

    last_name = serializers.CharField(
        max_length=100,
        trim_whitespace=True,
        allow_blank=False,
    )

    email = serializers.EmailField(
        max_length=254,
        allow_blank=False,
    )

    national_id = serializers.CharField(
        write_only=True,
        trim_whitespace=True,
        min_length=10,
        max_length=10,
    )

    def validate_username(self, value):
        return value.strip()

    def validate_first_name(self, value):
        return value.strip()

    def validate_last_name(self, value):
        return value.strip()

    def validate_email(self, value):
        return value.strip().lower()

    def validate_national_id(self, value):
        try:
            return normalize_national_id(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))


class OrganizationAdminUpdateSerializer(serializers.Serializer):
    """
    Validate partial updates for an organization administrator.
    """

    username = serializers.CharField(
        required=False,
        max_length=80,
        trim_whitespace=True,
        allow_blank=False,
    )

    first_name = serializers.CharField(
        required=False,
        max_length=100,
        trim_whitespace=True,
        allow_blank=False,
    )

    last_name = serializers.CharField(
        required=False,
        max_length=100,
        trim_whitespace=True,
        allow_blank=False,
    )

    email = serializers.EmailField(
        required=False,
        max_length=254,
        allow_blank=False,
    )

    def validate_username(self, value):
        return value.strip()

    def validate_first_name(self, value):
        return value.strip()

    def validate_last_name(self, value):
        return value.strip()

    def validate_email(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "حداقل یک فیلد برای ویرایش ارسال کنید."
            )

        return attrs
    
class OrganizationAdminStatusSerializer(serializers.Serializer):
    """
    Validate organization administrator membership status.
    """

    is_active = serializers.BooleanField(required=True)

class OrganizationStatusSerializer(serializers.Serializer):
    """
    Validate organization activation status.
    """

    is_active = serializers.BooleanField(required=True)
    
class OrganizationPaginationSerializer(serializers.Serializer):
    """
    Validate organization pagination parameters.
    """

    page = serializers.IntegerField(
        required=False,
        default=1,
        min_value=1,
    )

    page_size = serializers.IntegerField(
        required=False,
        default=10,
        min_value=1,
        max_value=100,
    )

class SuperAdminActivityLogSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    actor_user_id = serializers.IntegerField()
    actor_username = serializers.CharField()
    actor_first_name = serializers.CharField(
        allow_blank=True,
        allow_null=True
    )
    actor_last_name = serializers.CharField(
        allow_blank=True,
        allow_null=True
    )
    actor_role = serializers.CharField()
    action = serializers.CharField()
    entity_type = serializers.CharField()
    entity_id = serializers.IntegerField(allow_null=True)
    organization_id = serializers.IntegerField(allow_null=True)
    organization_name = serializers.CharField(
        allow_null=True,
        allow_blank=True
    )
    changes = serializers.JSONField()
    created_at = serializers.DateTimeField()


class SuperAdminActivityLogsResponseSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    page_size = serializers.IntegerField()
    total_pages = serializers.IntegerField()
    next_page = serializers.IntegerField(allow_null=True)
    previous_page = serializers.IntegerField(allow_null=True)
    activities = SuperAdminActivityLogSerializer(many=True)
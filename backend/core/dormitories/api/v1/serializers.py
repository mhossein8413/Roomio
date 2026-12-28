
from decimal import Decimal

from rest_framework import serializers


class BlockCreateSerializer(serializers.Serializer):
    """Validate frontend block creation fields."""

    name = serializers.CharField(max_length=100, required=True, allow_blank=False, trim_whitespace=True)
    code = serializers.CharField(max_length=30, required=True, allow_blank=False, trim_whitespace=True)
    floors = serializers.IntegerField(required=True, min_value=1, max_value=30)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True, trim_whitespace=True)
    accommodationRules = serializers.ListField(
        child=serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True),
        required=False, default=list, max_length=30,
    )
    gender = serializers.CharField(required=True, allow_blank=False, max_length=10, trim_whitespace=True)

    def validate_gender(self, value):
        value = value.strip().upper()
        if value not in {"MALE", "FEMALE"}:
            raise serializers.ValidationError("جنسیت بلوک باید male یا female باشد.")
        return value

    def validate_code(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("کد بلوک الزامی است.")
        return value

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("نام بلوک الزامی است.")
        return value

    def validate_description(self, value):
        return value.strip() or None if value is not None else None

    def validate(self, attrs):
        unknown = set(self.initial_data.keys()) - set(self.fields.keys())
        if unknown:
            raise serializers.ValidationError({
                key: "این فیلد برای بلوک پشتیبانی نمی‌شود."
                for key in sorted(unknown)
            })
        rules = []
        seen_rules = set()
        for rule in attrs.get("accommodationRules", []):
            rule = rule.strip()
            if rule and rule.casefold() not in seen_rules:
                rules.append(rule)
                seen_rules.add(rule.casefold())
        attrs["accommodationRules"] = rules
        return attrs


class BlockUpdateSerializer(serializers.Serializer):
    """Validate block edits; gender and active state are immutable here."""

    name = serializers.CharField(required=False, max_length=100, allow_blank=False, trim_whitespace=True)
    code = serializers.CharField(required=False, max_length=30, allow_blank=False, trim_whitespace=True)
    floors = serializers.IntegerField(required=False, min_value=1, max_value=30)
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True, trim_whitespace=True)
    accommodationRules = serializers.ListField(
        child=serializers.CharField(max_length=500, allow_blank=False, trim_whitespace=True),
        required=False, max_length=30,
    )

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("نام بلوک الزامی است.")
        return value

    def validate_code(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("کد بلوک الزامی است.")
        return value

    def validate_description(self, value):
        return value.strip() or None if value is not None else None

    def validate(self, attrs):
        incoming = set(self.initial_data.keys())
        if "gender" in incoming:
            raise serializers.ValidationError({
                "gender": "جنسیت بلوک پس از ایجاد قابل تغییر نیست."
            })
        forbidden = incoming & {"status", "isActive", "is_active", "organizationId", "organization_id"}
        if forbidden:
            raise serializers.ValidationError({
                field: "این فیلد مستقیماً قابل ویرایش نیست."
                for field in sorted(forbidden)
            })
        unknown = incoming - set(self.fields.keys())
        if unknown:
            raise serializers.ValidationError({
                key: "این فیلد برای ویرایش بلوک پشتیبانی نمی‌شود."
                for key in sorted(unknown)
            })
        if "accommodationRules" in attrs:
            rules = []
            seen_rules = set()
            for rule in attrs["accommodationRules"]:
                rule = rule.strip()
                if rule and rule.casefold() not in seen_rules:
                    rules.append(rule)
                    seen_rules.add(rule.casefold())
            attrs["accommodationRules"] = rules
        if not attrs:
            raise serializers.ValidationError("حداقل یک فیلد برای ویرایش بلوک ارسال کنید.")
        return attrs


class RoomCreateSerializer(serializers.Serializer):
    """Validate frontend room data and legacy snake_case aliases."""

    number = serializers.CharField(required=False, max_length=20, allow_blank=False, trim_whitespace=True)
    floor = serializers.IntegerField(required=False, allow_null=True, min_value=1, max_value=32767)

    # Backward-compatible aliases for the old API contract.
    room_number = serializers.CharField(required=False, max_length=20, allow_blank=False, trim_whitespace=True)
    floor_number = serializers.IntegerField(required=False, allow_null=True, min_value=1, max_value=32767)
    locationLabel = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=150, trim_whitespace=True)
    side = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=150, trim_whitespace=True, write_only=True)
    location_label = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=150, trim_whitespace=True, write_only=True)

    capacity = serializers.IntegerField(required=True, min_value=1, max_value=100)
    area = serializers.DecimalField(
        required=False,
        allow_null=True,
        max_digits=7,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    area_sqm = serializers.DecimalField(
        required=False,
        allow_null=True,
        max_digits=7,
        decimal_places=2,
        min_value=Decimal("0.01"),
        write_only=True,
    )
    balcony = serializers.BooleanField(required=False, default=False)
    privateBath = serializers.BooleanField(required=False, default=False)
    private_bath = serializers.BooleanField(required=False, write_only=True)
    facilities = serializers.ListField(
        child=serializers.CharField(max_length=100, allow_blank=False),
        required=False,
        default=list,
        max_length=30,
    )
    status = serializers.ChoiceField(
        choices=("available", "full", "maintenance"),
        required=False,
        default="available",
    )
    description = serializers.CharField(required=False, allow_null=True, allow_blank=True, trim_whitespace=True)

    def validate(self, attrs):
        number = attrs.pop("number", None)
        legacy_number = attrs.pop("room_number", None)
        if number and legacy_number and number.strip() != legacy_number.strip():
            raise serializers.ValidationError({
                "number": "فیلدهای number و room_number نباید مقادیر متفاوت داشته باشند."
            })
        room_number = number or legacy_number
        if not room_number:
            raise serializers.ValidationError({"number": "شماره اتاق الزامی است."})

        floor = attrs.pop("floor", None)
        legacy_floor = attrs.pop("floor_number", None)
        if floor is not None and legacy_floor is not None and floor != legacy_floor:
            raise serializers.ValidationError({
                "floor": "فیلدهای floor و floor_number نباید مقادیر متفاوت داشته باشند."
            })
        floor_number = floor if floor is not None else legacy_floor
        if floor_number is None:
            raise serializers.ValidationError({"floor": "طبقه اتاق الزامی است."})

        location_values = [
            attrs.pop(key, None) for key in ("locationLabel", "side", "location_label")
        ]
        sent_locations = [value.strip() if value is not None else None for value in location_values if value is not None]
        if sent_locations and any(value != sent_locations[0] for value in sent_locations[1:]):
            raise serializers.ValidationError({"locationLabel": "فیلدهای locationLabel، side و location_label نباید متفاوت باشند."})
        location_label = sent_locations[0] if sent_locations else None

        area_was_sent = "area" in self.initial_data
        legacy_area_was_sent = "area_sqm" in self.initial_data
        area = attrs.pop("area", None)
        legacy_area = attrs.pop("area_sqm", None)
        if (
            area_was_sent
            and legacy_area_was_sent
            and area != legacy_area
        ):
            raise serializers.ValidationError({
                "area": "فیلدهای area و area_sqm نباید متفاوت باشند."
            })
        if area_was_sent or legacy_area_was_sent:
            attrs["area_sqm"] = area if area_was_sent else legacy_area

        private_bath = attrs.pop("private_bath", None)
        if private_bath is not None:
            if "privateBath" in attrs and attrs["privateBath"] != private_bath:
                raise serializers.ValidationError({
                    "privateBath": "فیلدهای privateBath و private_bath نباید متفاوت باشند."
                })
            attrs["privateBath"] = private_bath

        cleaned_facilities = []
        seen = set()
        for item in attrs.get("facilities", []):
            label = item.strip()
            normalized = label.casefold()
            if normalized not in seen:
                cleaned_facilities.append(label)
                seen.add(normalized)

        description = attrs.get("description")
        attrs["room_number"] = room_number.strip()
        attrs["floor_number"] = floor_number
        attrs["location_label"] = location_label or None
        attrs["facilities"] = cleaned_facilities
        attrs["status"] = attrs.get("status", "available")
        attrs["description"] = description.strip() if description else None
        return attrs

class BedCreateSerializer(serializers.Serializer):
    """
    Validate data for creating a bed.
    """

    bed_number = serializers.CharField(
        max_length=20,
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )

    description = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        trim_whitespace=True,
    )

    def validate_bed_number(self, value):
        return value.strip()

    def validate_description(self, value):
        if value is not None:
            value = value.strip()

        return value or None


class StudentRoomListQuerySerializer(serializers.Serializer):
    """
    Validate student room search and filtering parameters.
    """

    search = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        trim_whitespace=True,
    )

    building = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        trim_whitespace=True,
    )

    floor = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    capacity = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=100,
    )

    status = serializers.ChoiceField(
        choices=[
            "all",
            "available",
            "partial",
            "full",
        ],
        required=False,
        default="all",
    )

    balcony = serializers.BooleanField(
        required=False,
        allow_null=True,
    )

    private_bath = serializers.BooleanField(
        required=False,
        allow_null=True,
    )

    sort_by = serializers.ChoiceField(
        choices=[
            "newest",
            "floor",
            "capacity",
        ],
        required=False,
        default="newest",
    )

    page = serializers.IntegerField(
        required=False,
        min_value=1,
        default=1,
    )

    page_size = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=50,
        default=12,
    )

    def validate_floor(self, value):
        value = value.strip()

        if not value or value.lower() == "all":
            return None

        try:
            floor = int(value)
        except ValueError:
            raise serializers.ValidationError(
                "شماره طبقه باید عدد صحیح باشد."
            )

        if not -32768 <= floor <= 32767:
            raise serializers.ValidationError(
                "شماره طبقه خارج از محدوده مجاز است."
            )

        return floor

    def validate_building(self, value):
        value = value.strip()

        if not value or value.lower() == "all":
            return None

        return value

    def validate_search(self, value):
        return value.strip() or None


class BlockGenderSetSerializer(serializers.Serializer):
    """Validate the one-time gender assignment of an existing legacy block."""

    gender = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=10,
        trim_whitespace=True,
    )

    def validate_gender(self, value):
        value = value.strip().upper()
        if value not in {"MALE", "FEMALE"}:
            raise serializers.ValidationError(
                "جنسیت بلوک باید male یا female باشد."
            )
        return value


class RoomUpdateSerializer(serializers.Serializer):
    """Validate partial room updates using the frontend's camelCase contract."""

    number = serializers.CharField(
        required=False, max_length=20, allow_blank=False, trim_whitespace=True
    )
    room_number = serializers.CharField(
        required=False, max_length=20, allow_blank=False, trim_whitespace=True
    )
    floor = serializers.IntegerField(
        required=False, allow_null=True, min_value=1, max_value=32767
    )
    floor_number = serializers.IntegerField(
        required=False, allow_null=True, min_value=1, max_value=32767
    )
    locationLabel = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=150, trim_whitespace=True
    )
    side = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=150, trim_whitespace=True, write_only=True
    )
    location_label = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=150, trim_whitespace=True, write_only=True
    )
    capacity = serializers.IntegerField(
        required=False, min_value=1, max_value=100
    )
    area = serializers.DecimalField(
        required=False,
        allow_null=True,
        max_digits=7,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    area_sqm = serializers.DecimalField(
        required=False,
        allow_null=True,
        max_digits=7,
        decimal_places=2,
        min_value=Decimal("0.01"),
        write_only=True,
    )
    balcony = serializers.BooleanField(required=False)
    privateBath = serializers.BooleanField(required=False)
    private_bath = serializers.BooleanField(required=False, write_only=True)
    facilities = serializers.ListField(
        child=serializers.CharField(max_length=100, allow_blank=False),
        required=False,
        max_length=30,
    )
    status = serializers.ChoiceField(
        choices=("available", "full", "maintenance"), required=False
    )
    roomStatus = serializers.ChoiceField(
        choices=("available", "full", "maintenance"), required=False, write_only=True
    )
    description = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, trim_whitespace=True
    )

    def validate(self, attrs):
        forbidden_fields = {"occupied", "buildingId", "beds"} & set(self.initial_data.keys())
        if forbidden_fields:
            raise serializers.ValidationError({
                field: "این فیلد توسط سرور محاسبه می‌شود و قابل ارسال نیست."
                for field in sorted(forbidden_fields)
            })

        number = attrs.pop("number", None)
        legacy_number = attrs.pop("room_number", None)
        if number is not None and legacy_number is not None and number != legacy_number:
            raise serializers.ValidationError({
                "number": "فیلدهای number و room_number نباید متفاوت باشند."
            })
        selected_number = number if number is not None else legacy_number
        if selected_number is not None:
            attrs["room_number"] = selected_number.strip()

        floor = attrs.pop("floor", None)
        legacy_floor = attrs.pop("floor_number", None)
        if floor is not None and legacy_floor is not None and floor != legacy_floor:
            raise serializers.ValidationError({
                "floor": "فیلدهای floor و floor_number نباید متفاوت باشند."
            })
        selected_floor = floor if floor is not None else legacy_floor
        if selected_floor is not None or "floor" in self.initial_data or "floor_number" in self.initial_data:
            attrs["floor_number"] = selected_floor

        location_values = [
            attrs.pop(key, None) for key in ("locationLabel", "side", "location_label")
        ]
        location_was_sent = any(
            key in self.initial_data for key in ("locationLabel", "side", "location_label")
        )
        sent_locations = [value.strip() if value is not None else None for value in location_values if value is not None]
        if sent_locations and any(value != sent_locations[0] for value in sent_locations[1:]):
            raise serializers.ValidationError({"locationLabel": "فیلدهای locationLabel، side و location_label نباید متفاوت باشند."})
        if location_was_sent:
            attrs["location_label"] = (sent_locations[0] or None) if sent_locations else None

        area_was_sent = "area" in self.initial_data
        legacy_area_was_sent = "area_sqm" in self.initial_data
        area = attrs.pop("area", None)
        legacy_area = attrs.pop("area_sqm", None)
        if (
            area_was_sent
            and legacy_area_was_sent
            and area != legacy_area
        ):
            raise serializers.ValidationError({
                "area": "فیلدهای area و area_sqm نباید متفاوت باشند."
            })
        if area_was_sent or legacy_area_was_sent:
            attrs["area_sqm"] = area if area_was_sent else legacy_area

        private_bath = attrs.pop("private_bath", None)
        if private_bath is not None:
            if "privateBath" in attrs and attrs["privateBath"] != private_bath:
                raise serializers.ValidationError({
                    "privateBath": "فیلدهای privateBath و private_bath نباید متفاوت باشند."
                })
            attrs["privateBath"] = private_bath

        room_status = attrs.pop("roomStatus", None)
        if room_status is not None:
            if "status" in attrs and attrs["status"] != room_status:
                raise serializers.ValidationError({
                    "status": "فیلدهای status و roomStatus نباید متفاوت باشند."
                })
            attrs["status"] = room_status

        if "facilities" in attrs:
            cleaned = []
            seen = set()
            for item in attrs["facilities"]:
                item = item.strip()
                key = item.casefold()
                if key not in seen:
                    cleaned.append(item)
                    seen.add(key)
            attrs["facilities"] = cleaned

        if "description" in attrs and attrs["description"] is not None:
            attrs["description"] = attrs["description"].strip() or None

        if not attrs:
            raise serializers.ValidationError(
                "حداقل یک فیلد برای ویرایش اتاق ارسال کنید."
            )
        return attrs

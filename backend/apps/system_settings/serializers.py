import re

from collections.abc import Mapping

from rest_framework import serializers

from apps.system_settings.models import SystemSettings

from apps.system_settings.services import (
    MAX_REVISION,
    EDITABLE_FIELDS,
    TEXT_FIELDS,
)


class SystemSettingsSerializer(serializers.ModelSerializer):

    revision = serializers.CharField(
        read_only=True,
    )

    initialized = serializers.SerializerMethodField()

    default_currency_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    default_currency_code = serializers.CharField(
        source="default_currency.code",
        read_only=True,
        allow_null=True,
    )

    default_currency_is_active = serializers.BooleanField(
        source="default_currency.is_active",
        read_only=True,
        allow_null=True,
    )

    updated_by_id = serializers.IntegerField(
        read_only=True,
        allow_null=True,
    )

    updated_by_username = serializers.CharField(
        source="updated_by.username",
        read_only=True,
        allow_null=True,
    )

    created_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    updated_at = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    class Meta:

        model = SystemSettings

        fields = (
            "initialized",
            "office_name",
            "office_name_fa",
            "address",
            "phone_number",
            "email",
            "receipt_footer",
            "default_currency_id",
            "default_currency_code",
            "default_currency_is_active",
            "revision",
            "updated_by_id",
            "updated_by_username",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


    def get_initialized(self, instance):

        return instance.created_at is not None


class SystemSettingsUpdateSerializer(serializers.Serializer):

    expected_revision = serializers.CharField(
        max_length=19,
        trim_whitespace=False,
        required=True,
    )

    office_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=False,
    )

    office_name_fa = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    address = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
    )

    phone_number = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )

    email = serializers.EmailField(
        max_length=254,
        required=False,
        allow_blank=True,
    )

    receipt_footer = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
    )

    default_currency_id = serializers.IntegerField(
        min_value=1,
        max_value=MAX_REVISION,
        required=False,
        allow_null=True,
    )


    def to_internal_value(self, data):

        if not isinstance(data, Mapping):

            raise serializers.ValidationError({
                "non_field_errors": [
                    "Expected a JSON object.",
                ],
            })

        allowed_fields = EDITABLE_FIELDS | {
            "expected_revision",
        }

        unknown_fields = set(data) - allowed_fields

        if unknown_fields:

            raise serializers.ValidationError({
                "non_field_errors": [
                    "Unsupported settings fields: "
                    + ", ".join(sorted(unknown_fields)),
                ],
            })

        errors = {}

        for field in TEXT_FIELDS | {
            "expected_revision",
        }:

            if (
                field in data
                and not isinstance(data[field], str)
            ):

                errors[field] = "A text value is required."

        if "default_currency_id" in data:

            value = data["default_currency_id"]

            if value is not None and type(value) is not int:

                errors["default_currency_id"] = (
                    "A currency identifier or null is required."
                )

        if errors:

            raise serializers.ValidationError(errors)

        return super().to_internal_value(data)


    def validate_expected_revision(self, value):

        if not re.fullmatch(
            r"(?:0|[1-9][0-9]{0,18})",
            value,
        ):

            raise serializers.ValidationError(
                "A valid decimal revision string is required."
            )

        revision = int(value)

        if revision > MAX_REVISION:

            raise serializers.ValidationError(
                "Settings revision is outside the valid range."
            )

        return revision


    def validate(self, attrs):

        if not any(
            field in attrs
            for field in EDITABLE_FIELDS
        ):

            raise serializers.ValidationError(
                "Provide at least one settings field."
            )

        return attrs

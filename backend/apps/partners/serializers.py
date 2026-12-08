from rest_framework import serializers

from apps.treasury.serializers import (
    StrictSerializer,
    PositiveIDField,
)

from .models import Partner, PartnerAccount


class PartnerUpdateSerializer(StrictSerializer):

    name = serializers.CharField(max_length=150)
    province = serializers.CharField(max_length=100)

    contact_person = serializers.CharField(
        max_length=150, required=False, allow_blank=True
    )
    city = serializers.CharField(
        max_length=100, required=False, allow_blank=True
    )
    phone = serializers.CharField(
        max_length=30, required=False, allow_blank=True
    )
    address = serializers.CharField(
        max_length=1000, required=False, allow_blank=True
    )
    notes = serializers.CharField(
        max_length=2000, required=False, allow_blank=True
    )


class PartnerCreateSerializer(PartnerUpdateSerializer):

    code = serializers.RegexField(
        regex=r"^[A-Za-z0-9]{1,12}$",
        max_length=12,
    )


class PartnerPatchSerializer(PartnerUpdateSerializer):

    name = serializers.CharField(
        max_length=150, required=False
    )
    province = serializers.CharField(
        max_length=100, required=False
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "At least one field is required."
            )
        return attrs


class PartnerAccountCreateSerializer(StrictSerializer):

    partner_id = PositiveIDField()
    currency_id = PositiveIDField()


class PaginationSerializer(StrictSerializer):

    page = PositiveIDField(required=False, default=1)

    page_size = serializers.IntegerField(
        min_value=1,
        max_value=100,
        required=False,
        default=25,
    )


class PartnerFilterSerializer(PaginationSerializer):

    search = serializers.CharField(
        required=False, max_length=150
    )
    province = serializers.CharField(
        required=False, max_length=100
    )
    is_active = serializers.BooleanField(required=False)


class PartnerAccountFilterSerializer(PaginationSerializer):

    partner_id = PositiveIDField(required=False)
    currency_id = PositiveIDField(required=False)
    is_active = serializers.BooleanField(required=False)


class PartnerBalanceFilterSerializer(StrictSerializer):

    as_of = serializers.DateField(required=False)


class PartnerStatementFilterSerializer(PaginationSerializer):

    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    def validate(self, attrs):

        start = attrs.get("date_from")
        end = attrs.get("date_to")

        if start and end and start > end:
            raise serializers.ValidationError(
                "End date cannot precede start date."
            )

        return attrs


class PartnerResponseSerializer(serializers.ModelSerializer):

    created_by = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:

        model = Partner

        fields = (
            "id",
            "code",
            "name",
            "contact_person",
            "province",
            "city",
            "phone",
            "address",
            "notes",
            "is_active",
            "created_by_id",
            "created_by",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


class PartnerAccountResponseSerializer(serializers.ModelSerializer):

    partner_code = serializers.CharField(
        source="partner.code", read_only=True
    )
    partner_name = serializers.CharField(
        source="partner.name", read_only=True
    )
    currency = serializers.CharField(
        source="currency.code", read_only=True
    )
    decimal_places = serializers.IntegerField(
        source="currency.decimal_places", read_only=True
    )
    receivable_account_code = serializers.CharField(
        source="receivable_account.code", read_only=True
    )
    payable_account_code = serializers.CharField(
        source="payable_account.code", read_only=True
    )

    class Meta:

        model = PartnerAccount

        fields = (
            "id",
            "partner_id",
            "partner_code",
            "partner_name",
            "currency_id",
            "currency",
            "decimal_places",
            "receivable_account_id",
            "receivable_account_code",
            "payable_account_id",
            "payable_account_code",
            "is_active",
            "created_by_id",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields

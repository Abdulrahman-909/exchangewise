
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import Currency, ExchangeRate

from .serializers import (
    CurrencySerializer,
    ExchangeRateSerializer,
    ExchangeRateCreateSerializer,
)


User = get_user_model()


class CurrencySerializerTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="افغانی",
            symbol="؋",
        )

    def test_currency_serialization(self):

        data = CurrencySerializer(self.afn).data

        self.assertEqual(data["code"], "AFN")
        self.assertEqual(data["name_en"], "Afghan Afghani")
        self.assertEqual(data["name_fa"], "افغانی")
        self.assertEqual(data["decimal_places"], 2)
        self.assertTrue(data["is_active"])

    def test_currency_fields_are_read_only(self):

        serializer = CurrencySerializer()

        for field in serializer.fields.values():

            self.assertTrue(field.read_only)

    def test_currency_list_serialization(self):

        serializer = CurrencySerializer(
            Currency.objects.all(),
            many=True,
        )

        self.assertEqual(len(serializer.data), 1)


class ExchangeRateSerializerTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            username="serializer_owner",
            password="TestPassword123!",
            role=User.Role.OWNER,
        )

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="افغانی",
        )

        cls.usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="دالر امریکایی",
        )

        cls.eur = Currency.objects.create(
            code="EUR",
            name_en="Euro",
            name_fa="یورو",
            is_active=False,
        )

    def get_valid_data(self, **overrides):

        data = {
            "base_currency": self.usd.id,
            "quote_currency": self.afn.id,
            "unit_quantity": 1,
            "buy_rate": "70.00000000",
            "sell_rate": "70.30000000",
            "effective_at": timezone.now().isoformat(),
            "notes": "Automated test rate",
        }

        data.update(overrides)

        return data

    def create_rate(self):

        return ExchangeRate.objects.create(
            base_currency=self.usd,
            quote_currency=self.afn,
            unit_quantity=1,
            buy_rate=Decimal("70.00000000"),
            sell_rate=Decimal("70.30000000"),
            effective_at=timezone.now(),
            created_by=self.user,
        )

    def assert_invalid(self, field, **overrides):

        serializer = ExchangeRateCreateSerializer(
            data=self.get_valid_data(**overrides),
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(field, serializer.errors)

    def test_valid_rate_data(self):

        serializer = ExchangeRateCreateSerializer(
            data=self.get_valid_data(),
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_valid_rate_can_be_saved(self):

        serializer = ExchangeRateCreateSerializer(
            data=self.get_valid_data(),
        )

        serializer.is_valid(raise_exception=True)

        rate = serializer.save(
            created_by=self.user,
        )

        self.assertEqual(rate.created_by, self.user)

        self.assertEqual(
            rate.buy_rate,
            Decimal("70.00000000"),
        )

    def test_same_currency_rejected(self):

        self.assert_invalid(
            "quote_currency",
            quote_currency=self.usd.id,
        )

    def test_inactive_base_currency_rejected(self):

        self.assert_invalid(
            "base_currency",
            base_currency=self.eur.id,
        )

    def test_inactive_quote_currency_rejected(self):

        self.assert_invalid(
            "quote_currency",
            quote_currency=self.eur.id,
        )

    def test_nonexistent_currency_rejected(self):

        self.assert_invalid(
            "base_currency",
            base_currency=999999,
        )

    def test_zero_units_rejected(self):

        self.assert_invalid(
            "unit_quantity",
            unit_quantity=0,
        )

    def test_negative_units_rejected(self):

        self.assert_invalid(
            "unit_quantity",
            unit_quantity=-1,
        )

    def test_zero_buy_rate_rejected(self):

        self.assert_invalid(
            "buy_rate",
            buy_rate="0",
        )

    def test_negative_buy_rate_rejected(self):

        self.assert_invalid(
            "buy_rate",
            buy_rate="-70",
        )

    def test_zero_sell_rate_rejected(self):

        self.assert_invalid(
            "sell_rate",
            sell_rate="0",
        )

    def test_negative_sell_rate_rejected(self):

        self.assert_invalid(
            "sell_rate",
            sell_rate="-70",
        )

    def test_invalid_spread_rejected(self):

        self.assert_invalid(
            "sell_rate",
            buy_rate="71",
            sell_rate="70",
        )

    def test_equal_rates_allowed(self):

        serializer = ExchangeRateCreateSerializer(
            data=self.get_valid_data(
                buy_rate="70",
                sell_rate="70",
            ),
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_future_effective_date_rejected(self):

        future = timezone.now() + timedelta(days=1)

        self.assert_invalid(
            "effective_at",
            effective_at=future.isoformat(),
        )

    def test_past_effective_date_allowed(self):

        past = timezone.now() - timedelta(days=1)

        serializer = ExchangeRateCreateSerializer(
            data=self.get_valid_data(
                effective_at=past.isoformat(),
            ),
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors,
        )

    def test_excessive_decimal_precision_rejected(self):

        self.assert_invalid(
            "buy_rate",
            buy_rate="70.123456789",
        )

    def test_invalid_rate_format_rejected(self):

        self.assert_invalid(
            "buy_rate",
            buy_rate="invalid",
        )

    def test_default_unit_quantity(self):

        data = self.get_valid_data()

        data.pop("unit_quantity")

        serializer = ExchangeRateCreateSerializer(
            data=data,
        )

        serializer.is_valid(raise_exception=True)

        self.assertEqual(
            serializer.validated_data["unit_quantity"],
            1,
        )

    def test_default_effective_date(self):

        data = self.get_valid_data()

        data.pop("effective_at")

        serializer = ExchangeRateCreateSerializer(
            data=data,
        )

        serializer.is_valid(raise_exception=True)

        self.assertIsNotNone(
            serializer.validated_data["effective_at"],
        )

    def test_existing_rate_update_rejected(self):

        rate = self.create_rate()

        serializer = ExchangeRateCreateSerializer(
            instance=rate,
            data=self.get_valid_data(),
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            "non_field_errors",
            serializer.errors,
        )

    def test_rate_read_serialization(self):

        rate = self.create_rate()

        data = ExchangeRateSerializer(rate).data

        self.assertEqual(
            data["base_currency_code"],
            "USD",
        )

        self.assertEqual(
            data["quote_currency_code"],
            "AFN",
        )

        self.assertEqual(
            data["created_by_username"],
            "serializer_owner",
        )

        self.assertEqual(
            data["buy_rate"],
            "70.00000000",
        )

    def test_rate_read_fields_are_read_only(self):

        serializer = ExchangeRateSerializer()

        for field in serializer.fields.values():

            self.assertTrue(field.read_only)

    def test_creator_not_writable(self):

        serializer = ExchangeRateCreateSerializer()

        self.assertNotIn(
            "created_by",
            serializer.fields,
        )


from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from .models import Currency, ExchangeRate


User = get_user_model()


class CurrencyModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="افغانی",
            symbol="؋",
        )

    def test_currency_creation(self):

        self.assertEqual(self.afn.code, "AFN")
        self.assertEqual(self.afn.name_en, "Afghan Afghani")

    def test_currency_string_representation(self):

        self.assertEqual(
            str(self.afn),
            "AFN - Afghan Afghani",
        )

    def test_currency_active_by_default(self):

        self.assertTrue(self.afn.is_active)

    def test_default_decimal_places(self):

        self.assertEqual(self.afn.decimal_places, 2)

    def test_duplicate_currency_code_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                Currency.objects.create(
                    code="AFN",
                    name_en="Duplicate",
                    name_fa="تکراری",
                )

    def test_lowercase_currency_code_rejected(self):

        currency = Currency(
            code="usd",
            name_en="US Dollar",
            name_fa="دالر",
        )

        with self.assertRaises(ValidationError):

            currency.full_clean()

    def test_invalid_code_length_rejected(self):

        currency = Currency(
            code="US",
            name_en="Invalid Currency",
            name_fa="نامعتبر",
        )

        with self.assertRaises(ValidationError):

            currency.full_clean()

    def test_invalid_code_database_constraint(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                Currency.objects.create(
                    code="usd",
                    name_en="US Dollar",
                    name_fa="دالر",
                )

    def test_invalid_decimal_places_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                Currency.objects.create(
                    code="USD",
                    name_en="US Dollar",
                    name_fa="دالر",
                    decimal_places=7,
                )

    def test_currency_can_be_deactivated(self):

        self.afn.is_active = False
        self.afn.save()

        self.afn.refresh_from_db()

        self.assertFalse(self.afn.is_active)


class ExchangeRateModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            username="rate_test_owner",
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

    def create_rate(self, **overrides):

        data = {
            "base_currency": self.usd,
            "quote_currency": self.afn,
            "unit_quantity": 1,
            "buy_rate": Decimal("70.00000000"),
            "sell_rate": Decimal("70.30000000"),
            "effective_at": timezone.now(),
            "created_by": self.user,
        }

        data.update(overrides)

        return ExchangeRate.objects.create(**data)

    def test_exchange_rate_creation(self):

        rate = self.create_rate()

        self.assertEqual(rate.base_currency, self.usd)
        self.assertEqual(rate.quote_currency, self.afn)
        self.assertEqual(rate.created_by, self.user)

    def test_decimal_precision_preserved(self):

        rate = self.create_rate(
            buy_rate=Decimal("70.12345678"),
            sell_rate=Decimal("70.87654321"),
        )

        rate.refresh_from_db()

        self.assertEqual(
            rate.buy_rate,
            Decimal("70.12345678"),
        )

        self.assertEqual(
            rate.sell_rate,
            Decimal("70.87654321"),
        )

    def test_same_currency_pair_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_rate(
                    quote_currency=self.usd,
                )

    def test_zero_units_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_rate(unit_quantity=0)

    def test_zero_buy_rate_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_rate(
                    buy_rate=Decimal("0"),
                )

    def test_negative_buy_rate_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_rate(
                    buy_rate=Decimal("-1"),
                )

    def test_zero_sell_rate_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_rate(
                    sell_rate=Decimal("0"),
                )

    def test_negative_sell_rate_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_rate(
                    sell_rate=Decimal("-1"),
                )

    def test_invalid_spread_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                self.create_rate(
                    buy_rate=Decimal("71"),
                    sell_rate=Decimal("70"),
                )

    def test_equal_buy_and_sell_rates_allowed(self):

        rate = self.create_rate(
            buy_rate=Decimal("70"),
            sell_rate=Decimal("70"),
        )

        self.assertEqual(
            rate.buy_rate,
            rate.sell_rate,
        )

    def test_multiple_rate_records_preserved(self):

        first = self.create_rate()

        second = self.create_rate(
            buy_rate=Decimal("71"),
            sell_rate=Decimal("71.30"),
        )

        self.assertNotEqual(first.id, second.id)

        self.assertEqual(
            ExchangeRate.objects.count(),
            2,
        )

        first.refresh_from_db()

        self.assertEqual(
            first.buy_rate,
            Decimal("70.00000000"),
        )

    def test_referenced_base_currency_protected(self):

        self.create_rate()

        with self.assertRaises(ProtectedError):

            self.usd.delete()

    def test_referenced_quote_currency_protected(self):

        self.create_rate()

        with self.assertRaises(ProtectedError):

            self.afn.delete()

    def test_rate_creator_protected(self):

        self.create_rate()

        with self.assertRaises(ProtectedError):

            self.user.delete()

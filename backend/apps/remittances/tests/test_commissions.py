from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.currencies.models import Currency
from apps.remittances.models import CommissionRule

from apps.remittances.services.commissions import (
    calculate_commission,
)

from apps.remittances.services.exceptions import (
    RemittanceValidationError,
    CommissionRuleNotFoundError,
)


class CommissionTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = get_user_model().objects.create_user(
            username="remittance_test_owner",
            password="TestPassword123!",
            role="owner",
        )

        call_command("seed_currencies", verbosity=0)

        cls.afn = Currency.objects.get(code="AFN")
        cls.usd = Currency.objects.get(code="USD")

        cls.rule = CommissionRule.objects.create(
            currency=cls.afn,
            direction="outgoing",
            minimum_amount=Decimal("1000"),
            maximum_amount=Decimal("50000.01"),
            commission_amount=Decimal("100"),
            created_by=cls.owner,
        )

    def calculate(self, **overrides):

        data = {
            "currency": self.afn,
            "direction": "outgoing",
            "amount": Decimal("20000"),
        }

        data.update(overrides)

        return calculate_commission(**data)

    def test_standard_commission(self):

        result = self.calculate()

        self.assertEqual(
            result["sender_commission"], Decimal("50")
        )
        self.assertEqual(
            result["receiver_commission"], Decimal("50")
        )
        self.assertEqual(
            result["total_commission"], Decimal("100")
        )
        self.assertEqual(
            result["customer_amount"], Decimal("20100")
        )
        self.assertEqual(
            result["payout_amount"], Decimal("20000")
        )

    def test_partial_discount(self):

        result = self.calculate(
            sender_discount=Decimal("30")
        )

        self.assertEqual(
            result["sender_commission"], Decimal("20")
        )
        self.assertEqual(
            result["receiver_commission"], Decimal("50")
        )
        self.assertEqual(
            result["total_commission"], Decimal("70")
        )

    def test_full_sender_waiver(self):

        result = self.calculate(
            sender_discount=Decimal("50")
        )

        self.assertEqual(
            result["sender_commission"], Decimal("0")
        )
        self.assertEqual(
            result["receiver_commission"], Decimal("50")
        )
        self.assertEqual(
            result["customer_amount"], Decimal("20050")
        )

    def test_excessive_discount_rejected(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(
                sender_discount=Decimal("50.01")
            )

    def test_negative_discount_rejected(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(
                sender_discount=Decimal("-1")
            )

    def test_deducted_commission(self):

        result = self.calculate(
            commission_method="deducted"
        )

        self.assertEqual(
            result["customer_amount"], Decimal("20000")
        )
        self.assertEqual(
            result["payout_amount"], Decimal("19900")
        )

    def test_deducted_commission_with_discount(self):

        result = self.calculate(
            commission_method="deducted",
            sender_discount=Decimal("50"),
        )

        self.assertEqual(
            result["payout_amount"], Decimal("19950")
        )

    def test_manual_commission(self):

        result = self.calculate(
            direction="incoming",
            commission_mode="manual",
            manual_commission=Decimal("120"),
        )

        self.assertIsNone(result["commission_rule"])

        self.assertEqual(
            result["sender_commission"], Decimal("60")
        )
        self.assertEqual(
            result["receiver_commission"], Decimal("60")
        )

    def test_manual_commission_required(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(commission_mode="manual")

    def test_manual_amount_rejected_in_automatic_mode(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(
                manual_commission=Decimal("120")
            )

    def test_missing_commission_rule(self):

        with self.assertRaises(CommissionRuleNotFoundError):

            self.calculate(amount=Decimal("500"))

    def test_minimum_boundary(self):

        result = self.calculate(amount=Decimal("1000"))

        self.assertEqual(
            result["standard_commission"], Decimal("100")
        )

    def test_upper_boundary(self):

        result = self.calculate(amount=Decimal("50000"))

        self.assertEqual(
            result["standard_commission"], Decimal("100")
        )

        with self.assertRaises(CommissionRuleNotFoundError):

            self.calculate(amount=Decimal("50000.01"))

    def test_invalid_currency_precision(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(amount=Decimal("20000.001"))

    def test_float_rejected(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(amount=20000.0)

    def test_zero_amount_rejected(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(amount=Decimal("0"))

    def test_negative_amount_rejected(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(amount=Decimal("-1000"))

    def test_rounding_remainder(self):

        result = self.calculate(
            commission_mode="manual",
            manual_commission=Decimal("100.01"),
        )

        self.assertEqual(
            result["sender_commission"], Decimal("50.00")
        )
        self.assertEqual(
            result["receiver_commission"], Decimal("50.01")
        )

    def test_zero_commission(self):

        result = self.calculate(
            commission_mode="manual",
            manual_commission=Decimal("0"),
        )

        self.assertEqual(
            result["customer_amount"], Decimal("20000")
        )
        self.assertEqual(
            result["payout_amount"], Decimal("20000")
        )

    def test_nonpositive_payout_rejected(self):

        with self.assertRaises(RemittanceValidationError):

            self.calculate(
                amount=Decimal("100"),
                commission_mode="manual",
                manual_commission=Decimal("100"),
                commission_method="deducted",
            )

    def test_overlapping_rule_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():

                CommissionRule.objects.create(
                    currency=self.afn,
                    direction="outgoing",
                    minimum_amount=Decimal("20000"),
                    maximum_amount=Decimal("60000"),
                    commission_amount=Decimal("200"),
                    created_by=self.owner,
                )

    def test_adjacent_rule_allowed(self):

        rule = CommissionRule.objects.create(
            currency=self.afn,
            direction="outgoing",
            minimum_amount=Decimal("50000.01"),
            maximum_amount=None,
            commission_amount=Decimal("200"),
            created_by=self.owner,
        )

        result = self.calculate(
            amount=Decimal("50000.01")
        )

        self.assertEqual(result["commission_rule"], rule)

        self.assertEqual(
            result["standard_commission"], Decimal("200")
        )

    def test_separate_direction_allowed(self):

        CommissionRule.objects.create(
            currency=self.afn,
            direction="incoming",
            minimum_amount=Decimal("1000"),
            maximum_amount=Decimal("50000.01"),
            commission_amount=Decimal("120"),
            created_by=self.owner,
        )

        result = self.calculate(direction="incoming")

        self.assertEqual(
            result["standard_commission"], Decimal("120")
        )

    def test_separate_currency_allowed(self):

        CommissionRule.objects.create(
            currency=self.usd,
            direction="outgoing",
            minimum_amount=Decimal("1000"),
            maximum_amount=Decimal("50000.01"),
            commission_amount=Decimal("10"),
            created_by=self.owner,
        )

        result = self.calculate(currency=self.usd)

        self.assertEqual(
            result["standard_commission"], Decimal("10")
        )

    def test_database_precision_protection(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Invalid commission currency precision.",
        ):
            with transaction.atomic():

                CommissionRule.objects.filter(
                    pk=self.rule.pk
                ).update(
                    commission_amount=Decimal("100.001")
                )

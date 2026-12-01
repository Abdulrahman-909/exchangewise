from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)
from apps.currencies.models import Currency


User = get_user_model()


class JournalEntryLineModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            username="journal_line_test_user",
            role="owner",
        )

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        cls.cash = Account.objects.create(
            code="1100-AFN",
            name_en="Cash AFN",
            name_fa="Cash AFN",
            account_type=Account.AccountType.ASSET,
            currency=cls.afn,
            is_postable=True,
        )

        cls.deposit = Account.objects.create(
            code="2100-AFN",
            name_en="Customer Deposits",
            name_fa="Customer Deposits",
            account_type=Account.AccountType.LIABILITY,
            currency=cls.afn,
            is_postable=True,
        )

        cls.entry = JournalEntry.objects.create(
            entry_number="JE-000001",
            entry_date=timezone.localdate(),
            description="Test journal entry",
            created_by=cls.user,
        )

    def create_line(self, **overrides):

        data = {
            "journal_entry": self.entry,
            "account": self.cash,
            "line_number": 1,
            "debit": Decimal("30000.00"),
            "credit": Decimal("0.00"),
        }

        data.update(overrides)

        return JournalEntryLine.objects.create(**data)

    def test_create_debit_line(self):

        line = self.create_line()

        self.assertEqual(
            line.debit,
            Decimal("30000.00"),
        )

        self.assertEqual(line.credit, Decimal("0"))

    def test_create_credit_line(self):

        line = self.create_line(
            account=self.deposit,
            debit=Decimal("0"),
            credit=Decimal("30000.00"),
        )

        self.assertEqual(
            line.credit,
            Decimal("30000.00"),
        )

        self.assertEqual(line.debit, Decimal("0"))

    def test_both_positive_amounts_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_line(
                    debit=Decimal("100"),
                    credit=Decimal("100"),
                )

    def test_both_zero_amounts_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_line(
                    debit=Decimal("0"),
                    credit=Decimal("0"),
                )

    def test_negative_debit_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_line(
                    debit=Decimal("-100"),
                )

    def test_negative_credit_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_line(
                    debit=Decimal("0"),
                    credit=Decimal("-100"),
                )

    def test_zero_line_number_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_line(line_number=0)

    def test_negative_line_number_rejected(self):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_line(line_number=-1)

    def test_duplicate_line_number_rejected(self):

        self.create_line()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_line()

    def test_different_entries_can_share_line_number(self):

        self.create_line()

        second_entry = JournalEntry.objects.create(
            entry_number="JE-000002",
            entry_date=timezone.localdate(),
            description="Second test entry",
            created_by=self.user,
        )

        line = self.create_line(
            journal_entry=second_entry,
            line_number=1,
        )

        self.assertEqual(line.line_number, 1)

    def test_debit_amount_property(self):

        line = self.create_line()

        self.assertEqual(
            line.amount,
            Decimal("30000.00"),
        )

    def test_credit_amount_property(self):

        line = self.create_line(
            debit=Decimal("0"),
            credit=Decimal("500"),
        )

        self.assertEqual(
            line.amount,
            Decimal("500"),
        )

    def test_debit_side_property(self):

        line = self.create_line()

        self.assertEqual(line.side, "debit")

    def test_credit_side_property(self):

        line = self.create_line(
            debit=Decimal("0"),
            credit=Decimal("500"),
        )

        self.assertEqual(line.side, "credit")

    def test_decimal_precision_preserved(self):

        line = self.create_line(
            debit=Decimal("123456.123456"),
        )

        line.refresh_from_db()

        self.assertEqual(
            line.debit,
            Decimal("123456.123456"),
        )

    def test_large_amount_preserved(self):

        amount = Decimal(
            "999999999999999999.999999"
        )

        line = self.create_line(debit=amount)

        line.refresh_from_db()

        self.assertEqual(line.debit, amount)

    def test_journal_entry_with_lines_cannot_be_deleted(self):

        self.create_line()

        with self.assertRaises(ProtectedError):
            self.entry.delete()

    def test_account_with_lines_cannot_be_deleted(self):

        self.create_line()

        with self.assertRaises(ProtectedError):
            self.cash.delete()

    def test_line_string_representation(self):

        line = self.create_line()

        self.assertEqual(
            str(line),
            "JE-000001 - Line 1 - 1100-AFN",
        )

    def test_lines_ordered_by_line_number(self):

        self.create_line(line_number=3)
        self.create_line(line_number=1)
        self.create_line(line_number=2)

        numbers = list(
            self.entry.lines.values_list(
                "line_number",
                flat=True,
            )
        )

        self.assertEqual(numbers, [1, 2, 3])

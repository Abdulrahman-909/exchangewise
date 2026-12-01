from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
    JournalSequence,
)
from apps.currencies.models import Currency

from apps.accounting.services.exceptions import (
    AccountingPermissionError,
    CurrencyPrecisionError,
    InactiveAccountError,
    InvalidAccountError,
    InvalidAmountError,
    InvalidCurrencyError,
    InvalidJournalEntryError,
    NonPostableAccountError,
    UnbalancedEntryError,
)

from apps.accounting.services.posting import (
    post_journal_entry,
)


User = get_user_model()


class AccountingPostingTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="posting_owner",
            role="owner",
        )

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        cls.usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="Dollar",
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

        cls.capital = Account.objects.create(
            code="3100-AFN",
            name_en="Capital AFN",
            name_fa="Capital AFN",
            account_type=Account.AccountType.EQUITY,
            currency=cls.afn,
            is_postable=True,
        )

        cls.usd_cash = Account.objects.create(
            code="1100-USD",
            name_en="Cash USD",
            name_fa="Cash USD",
            account_type=Account.AccountType.ASSET,
            currency=cls.usd,
            is_postable=True,
        )

        cls.usd_capital = Account.objects.create(
            code="3100-USD",
            name_en="Capital USD",
            name_fa="Capital USD",
            account_type=Account.AccountType.EQUITY,
            currency=cls.usd,
            is_postable=True,
        )

    def valid_lines(self):

        return [
            {
                "account_id": self.cash.pk,
                "debit": "500000.00",
            },
            {
                "account_id": self.capital.pk,
                "credit": "500000.00",
            },
        ]

    def post(self, **overrides):

        data = {
            "user": self.owner,
            "description": "Opening capital",
            "lines": self.valid_lines(),
            "source_type": JournalEntry.SourceType.OPENING,
        }

        data.update(overrides)

        return post_journal_entry(**data)

    def assert_no_posting(self):

        self.assertEqual(JournalEntry.objects.count(), 0)
        self.assertEqual(JournalEntryLine.objects.count(), 0)
        self.assertEqual(JournalSequence.objects.count(), 0)

    def test_description_maximum_length(self):

        description = "A" * 1000

        entry = self.post(description=description)

        entry.refresh_from_db()

        self.assertEqual(entry.description, description)
        self.assertEqual(len(entry.description), 1000)

    def test_description_exceeds_maximum_length(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(description="A" * 1001)

        self.assert_no_posting()

    def test_whitespace_only_description(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(description="     ")

        self.assert_no_posting()

    def test_invalid_description_preserves_existing_ledger(self):

        self.post()

        def snapshot():
            return (
                list(JournalEntry.objects.order_by("pk").values()),
                list(JournalEntryLine.objects.order_by("pk").values()),
                list(JournalSequence.objects.order_by("pk").values()),
            )

        before = snapshot()

        with self.assertRaises(InvalidJournalEntryError):

            self.post(description="A" * 1001)

        self.assertEqual(before, snapshot())

    def test_successful_posting(self):

        entry = self.post()

        entry.refresh_from_db()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(JournalEntry.objects.count(), 1)
        self.assertEqual(entry.lines.count(), 2)

    def test_posting_metadata(self):

        entry = self.post()

        self.assertEqual(entry.created_by, self.owner)
        self.assertEqual(entry.posted_by, self.owner)
        self.assertIsNotNone(entry.posted_at)

    def test_automatic_journal_number(self):

        entry = self.post()

        year = timezone.localdate().year

        self.assertEqual(
            entry.entry_number,
            f"JE-{year:04d}-000001",
        )

    def test_sequential_journal_numbers(self):

        first = self.post()
        second = self.post()

        self.assertTrue(
            first.entry_number.endswith("000001")
        )

        self.assertTrue(
            second.entry_number.endswith("000002")
        )

    def test_correct_debit_credit_amounts(self):

        entry = self.post()

        first, second = list(entry.lines.all())

        self.assertEqual(
            first.debit,
            Decimal("500000.00"),
        )

        self.assertEqual(
            second.credit,
            Decimal("500000.00"),
        )

        self.assertEqual(first.credit, Decimal("0"))
        self.assertEqual(second.debit, Decimal("0"))

    def test_automatic_line_numbers(self):

        entry = self.post()

        numbers = list(
            entry.lines.values_list(
                "line_number",
                flat=True,
            )
        )

        self.assertEqual(numbers, [1, 2])

    def test_source_reference_preserved(self):

        entry = self.post(
            source_reference="OPENING-001"
        )

        self.assertEqual(
            entry.source_reference,
            "OPENING-001",
        )

    def test_description_is_trimmed(self):

        entry = self.post(
            description="  Opening capital  "
        )

        self.assertEqual(
            entry.description,
            "Opening capital",
        )

    def test_default_entry_date(self):

        entry = self.post()

        self.assertEqual(
            entry.entry_date,
            timezone.localdate(),
        )

    def test_future_date_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(
                entry_date=(
                    timezone.localdate()
                    + timedelta(days=1)
                )
            )

        self.assert_no_posting()

    def test_invalid_date_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(entry_date="2026-12-01")

        self.assert_no_posting()

    def test_empty_description_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(description="   ")

        self.assert_no_posting()

    def test_invalid_source_type_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(source_type="invalid")

        self.assert_no_posting()

    def test_direct_reversal_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(
                source_type=JournalEntry.SourceType.REVERSAL
            )

        self.assert_no_posting()

    def test_long_source_reference_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(source_reference="X" * 101)

        self.assert_no_posting()

    def test_empty_lines_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(lines=[])

        self.assert_no_posting()

    def test_single_line_rejected(self):

        with self.assertRaises(InvalidJournalEntryError):

            self.post(lines=self.valid_lines()[:1])

        self.assert_no_posting()

    def test_missing_account_rejected(self):

        lines = self.valid_lines()

        lines[0]["account_id"] = (
            Account.objects.order_by("-pk").first().pk + 1
        )

        with self.assertRaises(InvalidAccountError):

            self.post(lines=lines)

        self.assert_no_posting()

    def test_invalid_account_id_rejected(self):

        lines = self.valid_lines()

        lines[0]["account_id"] = True

        with self.assertRaises(InvalidAccountError):

            self.post(lines=lines)

        self.assert_no_posting()

    def test_inactive_account_rejected(self):

        Account.objects.filter(
            pk=self.cash.pk
        ).update(is_active=False)

        with self.assertRaises(InactiveAccountError):

            self.post()

        self.assert_no_posting()

    def test_non_postable_account_rejected(self):

        Account.objects.filter(
            pk=self.cash.pk
        ).update(is_postable=False)

        with self.assertRaises(NonPostableAccountError):

            self.post()

        self.assert_no_posting()

    def test_inactive_currency_rejected(self):

        Currency.objects.filter(
            pk=self.afn.pk
        ).update(is_active=False)

        with self.assertRaises(InvalidCurrencyError):

            self.post()

        self.assert_no_posting()

    def test_negative_amount_rejected(self):

        lines = self.valid_lines()

        lines[0]["debit"] = "-100"

        with self.assertRaises(InvalidAmountError):

            self.post(lines=lines)

        self.assert_no_posting()

    def test_float_amount_rejected(self):

        lines = self.valid_lines()

        lines[0]["debit"] = 500000.00

        with self.assertRaises(InvalidAmountError):

            self.post(lines=lines)

        self.assert_no_posting()

    def test_excessive_precision_rejected(self):

        lines = self.valid_lines()

        lines[0]["debit"] = "500000.001"

        with self.assertRaises(CurrencyPrecisionError):

            self.post(lines=lines)

        self.assert_no_posting()

    def test_unbalanced_entry_rejected(self):

        lines = self.valid_lines()

        lines[1]["credit"] = "400000"

        with self.assertRaises(UnbalancedEntryError):

            self.post(lines=lines)

        self.assert_no_posting()

    def test_balanced_multi_currency_posting(self):

        lines = self.valid_lines() + [
            {
                "account_id": self.usd_cash.pk,
                "debit": "1000",
            },
            {
                "account_id": self.usd_capital.pk,
                "credit": "1000",
            },
        ]

        entry = self.post(lines=lines)

        self.assertEqual(entry.lines.count(), 4)

        self.assertEqual(
            entry.status,
            JournalEntry.Status.POSTED,
        )

    def test_cross_currency_imbalance_rejected(self):

        lines = [
            {
                "account_id": self.cash.pk,
                "debit": "100",
            },
            {
                "account_id": self.usd_capital.pk,
                "credit": "100",
            },
        ]

        with self.assertRaises(UnbalancedEntryError):

            self.post(lines=lines)

        self.assert_no_posting()

    def test_changed_user_role_is_rechecked(self):

        User.objects.filter(
            pk=self.owner.pk
        ).update(role="cashier")

        with self.assertRaises(AccountingPermissionError):

            self.post()

        self.assert_no_posting()

    def test_atomic_rollback_on_line_creation_failure(self):

        with patch(
            "apps.accounting.services.posting."
            "JournalEntryLine.objects.bulk_create",
            side_effect=RuntimeError("Simulated failure"),
        ):

            with self.assertRaises(RuntimeError):

                self.post()

        self.assert_no_posting()

        entry = self.post()

        self.assertTrue(
            entry.entry_number.endswith("000001")
        )

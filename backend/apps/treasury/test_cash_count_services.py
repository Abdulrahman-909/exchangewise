from decimal import Decimal
from uuid import uuid4
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from apps.accounting.models import JournalEntry

from .models import CashCount, CashSession, CashTransaction
from .test_models import TreasuryFixtures

from .services.counts import (
    validate_count_type,
    validate_count_amount,
    validate_count_notes,
    record_opening_count,
    record_closing_count,
    get_cash_count,
    list_cash_counts,
    get_session_cash_counts,
)

from .services.transactions import cash_in, cash_out

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    TreasuryAccountingError,
    InvalidCashCountError,
    DuplicateCashCountError,
    MissingCashCountError,
    CashSessionNotFoundError,
    RegisterAccountNotFoundError,
    SessionNotOpenError,
)


User = get_user_model()


class CashCountServiceTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        for role in ("manager", "cashier", "accountant"):

            user = User.objects.create_user(
                username=f"cash_count_{role}",
                password="test-password",
                role=role,
            )

            setattr(cls, role, user)

    def opening(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counted_amount": "0.00",
            "notes": "Opening cash count",
        }

        data.update(overrides)

        return record_opening_count(**data)

    def closing(self, **overrides):

        data = {
            "user": self.owner,
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counted_amount": "0.00",
            "notes": "Closing cash count",
        }

        data.update(overrides)

        return record_closing_count(**data)

    def fund(self, amount="1000.00"):

        return cash_in(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counterpart_account_id=self.capital.pk,
            amount=amount,
            description="Cash count test funding",
            reference=uuid4(),
        )

    def withdraw(self, amount="300.00"):

        return cash_out(
            user=self.owner,
            session_id=self.session.pk,
            register_account_id=self.register_account.pk,
            counterpart_account_id=self.capital.pk,
            amount=amount,
            description="Cash count test withdrawal",
            reference=uuid4(),
        )

    def close_session_directly(self):

        return self.close_balanced_test_session()

    # -----------------------------------------
    # Count validators
    # -----------------------------------------

    def test_valid_count_types(self):

        for value in ("opening", "closing"):

            self.assertEqual(
                validate_count_type(value),
                value,
            )

    def test_invalid_count_types(self):

        for value in (None, "", "invalid", 123, True):

            with self.subTest(value=value):

                with self.assertRaises(InvalidCashCountError):

                    validate_count_type(value)

    def test_zero_count_allowed(self):

        self.assertEqual(
            validate_count_amount("0", self.afn),
            Decimal("0.00"),
        )

    def test_decimal_count_allowed(self):

        self.assertEqual(
            validate_count_amount(
                Decimal("1500.25"),
                self.afn,
            ),
            Decimal("1500.25"),
        )

    def test_integer_count_allowed(self):

        self.assertEqual(
            validate_count_amount(1500, self.afn),
            Decimal("1500.00"),
        )

    def test_negative_count_rejected(self):

        with self.assertRaises(InvalidCashCountError):

            validate_count_amount("-100", self.afn)

    def test_negative_expected_amount_allowed(self):

        self.assertEqual(
            validate_count_amount(
                "-100.00",
                self.afn,
                allow_negative=True,
            ),
            Decimal("-100.00"),
        )

    def test_invalid_amount_types_rejected(self):

        for value in (True, False, None, 10.25, [], {}):

            with self.subTest(value=value):

                with self.assertRaises(InvalidCashCountError):

                    validate_count_amount(value, self.afn)

    def test_non_finite_amounts_rejected(self):

        for value in ("NaN", "Infinity", "-Infinity"):

            with self.subTest(value=value):

                with self.assertRaises(InvalidCashCountError):

                    validate_count_amount(value, self.afn)

    def test_invalid_decimal_string_rejected(self):

        with self.assertRaises(InvalidCashCountError):

            validate_count_amount("invalid", self.afn)

    def test_excessive_precision_rejected(self):

        with self.assertRaises(InvalidCashCountError):

            validate_count_amount("100.123", self.afn)

    def test_large_count_amount_allowed(self):

        value = "9" * 44 + ".99"

        self.assertEqual(
            validate_count_amount(value, self.afn),
            Decimal(value),
        )

    def test_amount_above_supported_limit_rejected(self):

        with self.assertRaises(InvalidCashCountError):

            validate_count_amount("1" + "0" * 44, self.afn)

    def test_notes_are_trimmed(self):

        self.assertEqual(
            validate_count_notes("  Test notes  "),
            "Test notes",
        )

    def test_empty_notes_allowed(self):

        self.assertEqual(
            validate_count_notes(""),
            "",
        )

    def test_long_notes_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            validate_count_notes("a" * 1001)

    def test_null_character_in_notes_rejected(self):

        with self.assertRaises(InvalidCashCountError):

            validate_count_notes("Invalid\x00notes")

    # -----------------------------------------
    # Opening Count
    # -----------------------------------------

    def test_owner_can_record_opening_count(self):

        count = self.opening()

        self.assertEqual(count.count_type, "opening")
        self.assertEqual(count.counted_by_id, self.owner.pk)

    def test_manager_can_record_opening_count(self):

        count = self.opening(user=self.manager)

        self.assertEqual(
            count.counted_by_id,
            self.manager.pk,
        )

    def test_cashier_can_record_opening_count(self):

        count = self.opening(user=self.cashier)

        self.assertEqual(
            count.counted_by_id,
            self.cashier.pk,
        )

    def test_accountant_cannot_record_opening_count(self):

        with self.assertRaises(TreasuryPermissionError):

            self.opening(user=self.accountant)

    def test_anonymous_cannot_record_opening_count(self):

        with self.assertRaises(TreasuryPermissionError):

            self.opening(user=AnonymousUser())

    def test_stale_inactive_user_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(is_active=False)

        with self.assertRaises(TreasuryPermissionError):

            self.opening(user=self.manager)

    def test_stale_user_role_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(role="accountant")

        with self.assertRaises(TreasuryPermissionError):

            self.opening(user=self.manager)

    def test_opening_count_metadata(self):

        count = self.opening()

        self.assertEqual(
            count.session_id,
            self.session.pk,
        )

        self.assertEqual(
            count.register_account_id,
            self.register_account.pk,
        )

        self.assertEqual(
            count.notes,
            "Opening cash count",
        )

        self.assertIsNotNone(count.counted_at)

    def test_opening_expected_balance_is_zero(self):

        count = self.opening()

        self.assertEqual(
            count.expected_amount,
            Decimal("0"),
        )

    def test_opening_surplus_recorded(self):

        count = self.opening(
            counted_amount="100.00",
        )

        self.assertEqual(
            count.difference,
            Decimal("100.00"),
        )

    def test_duplicate_opening_count_rejected(self):

        self.opening()

        with self.assertRaises(DuplicateCashCountError):

            self.opening()

    def test_opening_after_first_transaction_rejected(self):

        with patch(
            "apps.treasury.services.counts."
            "CashTransaction.objects.filter",
        ) as movement_filter:

            movement_filter.return_value.exists.return_value = True

            with self.assertRaisesMessage(
                InvalidCashCountError,
                "Opening count must be recorded before "
                "the first cash transaction.",
            ):

                self.opening()

            movement_filter.assert_called_once()

        self.assertFalse(
            CashCount.objects.filter(
                session=self.session,
                count_type="opening",
            ).exists()
        )

    def test_database_rejects_transaction_without_opening_count(self):

        from django.db import IntegrityError, transaction

        with self.assertRaisesMessage(
            IntegrityError,
            "An opening count is required before "
            "recording cash transactions.",
        ):

            with transaction.atomic():

                movement = self.make_transaction()
                movement.save()

        self.assertFalse(CashTransaction.objects.exists())
        self.assertFalse(JournalEntry.objects.exists())
        self.assertFalse(CashCount.objects.exists())

    def test_opening_closed_session_rejected(self):

        self.close_session_directly()

        with self.assertRaises(SessionNotOpenError):

            self.opening()

    def test_missing_opening_session_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            self.opening(session_id=999999999)

    def test_missing_opening_mapping_rejected(self):

        with self.assertRaises(RegisterAccountNotFoundError):

            self.opening(
                register_account_id=999999999,
            )

    def test_wrong_session_register_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.opening(
                session_id=self.second_session.pk,
            )

    def test_opening_negative_count_rejected(self):

        with self.assertRaises(InvalidCashCountError):

            self.opening(counted_amount="-1")

    def test_opening_creates_no_accounting_records(self):

        journals = JournalEntry.objects.count()
        movements = CashTransaction.objects.count()

        self.opening(counted_amount="100")

        self.assertEqual(
            JournalEntry.objects.count(),
            journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movements,
        )

    # -----------------------------------------
    # Closing Count
    # -----------------------------------------

    def test_closing_requires_opening_count(self):

        with self.assertRaises(MissingCashCountError):

            self.closing()

    def test_closing_without_movements(self):

        self.opening()

        count = self.closing()

        self.assertEqual(count.count_type, "closing")
        self.assertEqual(count.expected_amount, Decimal("0"))
        self.assertEqual(count.difference, Decimal("0"))

    def test_closing_after_cash_in(self):

        self.opening()
        self.fund()

        count = self.closing(
            counted_amount="1000.00",
        )

        self.assertEqual(
            count.expected_amount,
            Decimal("1000.00"),
        )

        self.assertEqual(
            count.difference,
            Decimal("0"),
        )

    def test_closing_after_cash_out(self):

        self.opening()
        self.fund()
        self.withdraw()

        count = self.closing(
            counted_amount="700.00",
        )

        self.assertEqual(
            count.expected_amount,
            Decimal("700.00"),
        )

    def test_closing_shortage(self):

        self.opening()
        self.fund()

        count = self.closing(
            counted_amount="950.00",
        )

        self.assertEqual(
            count.difference,
            Decimal("-50.00"),
        )

    def test_closing_surplus(self):

        self.opening()
        self.fund()

        count = self.closing(
            counted_amount="1050.00",
        )

        self.assertEqual(
            count.difference,
            Decimal("50.00"),
        )

    def test_closing_zero_actual_cash_allowed(self):

        self.opening()
        self.fund()

        count = self.closing(
            counted_amount="0",
        )

        self.assertEqual(
            count.difference,
            Decimal("-1000.00"),
        )

    def test_opening_difference_does_not_change_ledger(self):

        self.opening(counted_amount="100")
        self.fund()

        count = self.closing(
            counted_amount="1100",
        )

        self.assertEqual(
            count.expected_amount,
            Decimal("1000.00"),
        )

        self.assertEqual(
            count.difference,
            Decimal("100.00"),
        )

    def test_duplicate_closing_count_rejected(self):

        self.opening()
        self.closing()

        with self.assertRaises(DuplicateCashCountError):

            self.closing()

    def test_manager_can_record_closing_count(self):

        self.opening()

        count = self.closing(user=self.manager)

        self.assertEqual(
            count.counted_by_id,
            self.manager.pk,
        )

    def test_cashier_can_record_closing_count(self):

        self.opening()

        count = self.closing(user=self.cashier)

        self.assertEqual(
            count.counted_by_id,
            self.cashier.pk,
        )

    def test_accountant_cannot_record_closing_count(self):

        self.opening()

        with self.assertRaises(TreasuryPermissionError):

            self.closing(user=self.accountant)

    def test_anonymous_cannot_record_closing_count(self):

        self.opening()

        with self.assertRaises(TreasuryPermissionError):

            self.closing(user=AnonymousUser())

    def test_closing_closed_session_rejected(self):

        self.opening()
        self.close_session_directly()

        with self.assertRaises(SessionNotOpenError):

            self.closing()

    def test_closing_negative_count_rejected(self):

        self.opening()

        with self.assertRaises(InvalidCashCountError):

            self.closing(counted_amount="-100")

    def test_closing_creates_no_accounting_records(self):

        self.opening()
        self.fund()

        journals = JournalEntry.objects.count()
        movements = CashTransaction.objects.count()

        self.closing(counted_amount="900")

        self.assertEqual(
            JournalEntry.objects.count(),
            journals,
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            movements,
        )

    def test_ledger_mismatch_rejects_closing_count(self):

        self.opening()

        with patch(
            "apps.treasury.services.counts."
            "get_session_balance",
            return_value={
                "expected_balance": Decimal("999.00"),
            },
        ):

            with self.assertRaises(TreasuryAccountingError):

                self.closing()

        self.assertFalse(
            CashCount.objects.filter(
                session=self.session,
                count_type="closing",
            ).exists()
        )

    def test_failed_count_creation_leaves_no_count(self):

        with patch(
            "apps.treasury.services.counts."
            "CashCount.objects.create",
            side_effect=RuntimeError("Simulated failure"),
        ):

            with self.assertRaises(RuntimeError):

                self.opening()

        self.assertFalse(
            CashCount.objects.filter(
                session=self.session,
            ).exists()
        )

    # -----------------------------------------
    # Read Services
    # -----------------------------------------

    def test_get_cash_count(self):

        count = self.opening()

        result = get_cash_count(
            user=self.owner,
            count_id=count.pk,
        )

        self.assertEqual(result["id"], count.pk)
        self.assertEqual(result["count_type"], "opening")
        self.assertEqual(result["currency"], self.afn.code)
        self.assertEqual(result["difference_status"], "balanced")

    def test_read_shortage_status(self):

        self.opening()
        self.fund()

        count = self.closing(
            counted_amount="900",
        )

        result = get_cash_count(
            user=self.owner,
            count_id=count.pk,
        )

        self.assertEqual(
            result["difference_status"],
            "shortage",
        )

    def test_read_surplus_status(self):

        count = self.opening(
            counted_amount="100",
        )

        result = get_cash_count(
            user=self.owner,
            count_id=count.pk,
        )

        self.assertEqual(
            result["difference_status"],
            "surplus",
        )

    def test_all_authorized_roles_can_read(self):

        count = self.opening()

        for user in (
            self.owner,
            self.manager,
            self.accountant,
            self.cashier,
        ):

            with self.subTest(user=user.username):

                result = get_cash_count(
                    user=user,
                    count_id=count.pk,
                )

                self.assertEqual(
                    result["id"],
                    count.pk,
                )

    def test_anonymous_read_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            list_cash_counts(
                user=AnonymousUser(),
            )

    def test_missing_count_rejected(self):

        with self.assertRaises(MissingCashCountError):

            get_cash_count(
                user=self.owner,
                count_id=999999999,
            )

    def test_invalid_count_id_rejected(self):

        for value in (0, -1, True, "1"):

            with self.subTest(value=value):

                with self.assertRaises(TreasuryValidationError):

                    get_cash_count(
                        user=self.owner,
                        count_id=value,
                    )

    def test_empty_count_list(self):

        self.assertEqual(
            list_cash_counts(user=self.owner),
            [],
        )

    def test_list_opening_and_closing_counts(self):

        self.opening()
        self.closing()

        results = list_cash_counts(
            user=self.owner,
        )

        self.assertEqual(len(results), 2)

    def test_filter_by_count_type(self):

        self.opening()
        self.closing()

        results = list_cash_counts(
            user=self.owner,
            count_type="opening",
        )

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0]["count_type"],
            "opening",
        )

    def test_filter_by_session(self):

        self.opening()

        results = list_cash_counts(
            user=self.owner,
            session_id=self.session.pk,
        )

        self.assertEqual(len(results), 1)

    def test_filter_by_register(self):

        self.opening()

        results = list_cash_counts(
            user=self.owner,
            register_id=self.session.register_id,
        )

        self.assertEqual(len(results), 1)

    def test_filter_by_register_account(self):

        self.opening()

        results = list_cash_counts(
            user=self.owner,
            register_account_id=self.register_account.pk,
        )

        self.assertEqual(len(results), 1)

    def test_filter_by_currency(self):

        self.opening()

        results = list_cash_counts(
            user=self.owner,
            currency_id=self.afn.pk,
        )

        self.assertEqual(len(results), 1)

    def test_filter_by_other_currency_returns_empty(self):

        self.opening()

        results = list_cash_counts(
            user=self.owner,
            currency_id=self.usd.pk,
        )

        self.assertEqual(results, [])

    def test_invalid_count_type_filter_rejected(self):

        with self.assertRaises(InvalidCashCountError):

            list_cash_counts(
                user=self.owner,
                count_type="invalid",
            )

    def test_get_session_cash_counts(self):

        self.opening()
        self.closing()

        results = get_session_cash_counts(
            user=self.owner,
            session_id=self.session.pk,
        )

        self.assertEqual(len(results), 2)

    def test_missing_session_counts_rejected(self):

        with self.assertRaises(CashSessionNotFoundError):

            get_session_cash_counts(
                user=self.owner,
                session_id=999999999,
            )

    def test_closed_session_counts_remain_visible(self):

        self.opening()
        self.closing()
        self.close_session_directly()

        results = get_session_cash_counts(
            user=self.owner,
            session_id=self.session.pk,
        )

        self.assertEqual(len(results), 2)

        for result in results:

            self.assertEqual(
                result["session_status"],
                "closed",
            )

    def test_counts_ordered_newest_first(self):

        opening = self.opening()
        closing = self.closing()

        results = list_cash_counts(
            user=self.owner,
        )

        self.assertEqual(
            [result["id"] for result in results],
            [closing.pk, opening.pk],
        )

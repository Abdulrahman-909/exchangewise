from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from apps.accounting.models import Account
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

from apps.accounting.services.validators import (
    validate_account,
    validate_amount,
    validate_line,
    validate_entry_balance,
    validate_posting_user,
)


User = get_user_model()


class AccountingValidatorTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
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
            name_en="Owner Capital AFN",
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
            name_en="Owner Capital USD",
            name_fa="Capital USD",
            account_type=Account.AccountType.EQUITY,
            currency=cls.usd,
            is_postable=True,
        )

        cls.owner = User.objects.create_user(
            username="validator_owner",
            role="owner",
        )

    def make_line(self, account, debit="0", credit="0"):

        return SimpleNamespace(
            account=account,
            debit=Decimal(debit),
            credit=Decimal(credit),
        )

    def test_valid_account(self):

        self.assertEqual(
            validate_account(self.cash),
            self.cash,
        )

    def test_missing_account_rejected(self):

        with self.assertRaises(InvalidAccountError):
            validate_account(None)

    def test_unsaved_account_rejected(self):

        with self.assertRaises(InvalidAccountError):
            validate_account(Account())

    def test_inactive_account_rejected(self):

        self.cash.is_active = False

        with self.assertRaises(InactiveAccountError):
            validate_account(self.cash)

    def test_non_postable_account_rejected(self):

        self.cash.is_postable = False

        with self.assertRaises(NonPostableAccountError):
            validate_account(self.cash)

    def test_account_without_currency_rejected(self):

        self.cash.currency = None

        with self.assertRaises(InvalidCurrencyError):
            validate_account(self.cash)

    def test_inactive_currency_rejected(self):

        self.afn.is_active = False
        self.cash.currency = self.afn

        with self.assertRaises(InvalidCurrencyError):
            validate_account(self.cash)

    def test_valid_decimal_amount(self):

        self.assertEqual(
            validate_amount(
                Decimal("30000.25"),
                self.afn,
            ),
            Decimal("30000.25"),
        )

    def test_valid_string_amount(self):

        self.assertEqual(
            validate_amount("100.50", self.afn),
            Decimal("100.50"),
        )

    def test_valid_integer_amount(self):

        self.assertEqual(
            validate_amount(100, self.afn),
            Decimal("100.00"),
        )

    def test_float_amount_rejected(self):

        with self.assertRaises(InvalidAmountError):
            validate_amount(100.25, self.afn)

    def test_boolean_amount_rejected(self):

        with self.assertRaises(InvalidAmountError):
            validate_amount(True, self.afn)

    def test_negative_amount_rejected(self):

        with self.assertRaises(InvalidAmountError):
            validate_amount("-100", self.afn)

    def test_invalid_decimal_rejected(self):

        with self.assertRaises(InvalidAmountError):
            validate_amount("invalid", self.afn)

    def test_non_finite_amounts_rejected(self):

        for value in ("NaN", "Infinity", "-Infinity"):

            with self.subTest(value=value):

                with self.assertRaises(InvalidAmountError):
                    validate_amount(value, self.afn)

    def test_excessive_amount_rejected(self):

        with self.assertRaises(InvalidAmountError):

            validate_amount(
                "1000000000000000000",
                self.afn,
            )

    def test_excessive_precision_rejected(self):

        with self.assertRaises(CurrencyPrecisionError):

            validate_amount(
                "100.123",
                self.afn,
            )

    def test_trailing_zeros_are_allowed(self):

        self.assertEqual(
            validate_amount("100.120000", self.afn),
            Decimal("100.12"),
        )

    def test_valid_debit_line(self):

        debit, credit = validate_line(
            self.cash,
            debit="100",
        )

        self.assertEqual(debit, Decimal("100.00"))
        self.assertEqual(credit, Decimal("0.00"))

    def test_valid_credit_line(self):

        debit, credit = validate_line(
            self.capital,
            credit="100",
        )

        self.assertEqual(debit, Decimal("0.00"))
        self.assertEqual(credit, Decimal("100.00"))

    def test_both_positive_sides_rejected(self):

        with self.assertRaises(InvalidAmountError):

            validate_line(
                self.cash,
                debit="100",
                credit="100",
            )

    def test_both_zero_sides_rejected(self):

        with self.assertRaises(InvalidAmountError):
            validate_line(self.cash)

    def test_single_line_entry_rejected(self):

        lines = [
            self.make_line(
                self.cash,
                debit="100",
            )
        ]

        with self.assertRaises(InvalidJournalEntryError):
            validate_entry_balance(lines)

    def test_balanced_single_currency_entry(self):

        lines = [
            self.make_line(self.cash, debit="100"),
            self.make_line(self.capital, credit="100"),
        ]

        totals = validate_entry_balance(lines)

        self.assertEqual(
            totals["AFN"]["debit"],
            Decimal("100"),
        )

        self.assertEqual(
            totals["AFN"]["credit"],
            Decimal("100"),
        )

    def test_unbalanced_entry_rejected(self):

        lines = [
            self.make_line(self.cash, debit="100"),
            self.make_line(self.capital, credit="90"),
        ]

        with self.assertRaises(UnbalancedEntryError):
            validate_entry_balance(lines)

    def test_balanced_multi_currency_entry(self):

        lines = [
            self.make_line(self.cash, debit="7025"),
            self.make_line(self.capital, credit="7025"),
            self.make_line(self.usd_cash, debit="100"),
            self.make_line(self.usd_capital, credit="100"),
        ]

        totals = validate_entry_balance(lines)

        self.assertEqual(
            totals["AFN"]["debit"],
            Decimal("7025"),
        )

        self.assertEqual(
            totals["USD"]["credit"],
            Decimal("100"),
        )

    def test_cross_currency_imbalance_rejected(self):

        lines = [
            self.make_line(self.cash, debit="100"),
            self.make_line(self.usd_capital, credit="100"),
        ]

        with self.assertRaises(UnbalancedEntryError):
            validate_entry_balance(lines)

    def test_authorized_roles(self):

        for role in ("owner", "manager", "accountant"):

            with self.subTest(role=role):

                self.owner.role = role

                self.assertEqual(
                    validate_posting_user(self.owner),
                    self.owner,
                )

    def test_unauthorized_roles(self):

        for role in ("cashier", "viewer"):

            with self.subTest(role=role):

                self.owner.role = role

                with self.assertRaises(
                    AccountingPermissionError
                ):
                    validate_posting_user(self.owner)

    def test_inactive_and_anonymous_users_rejected(self):

        self.owner.is_active = False

        for user in (
            self.owner,
            AnonymousUser(),
            None,
        ):

            with self.subTest(user=user):

                with self.assertRaises(
                    AccountingPermissionError
                ):
                    validate_posting_user(user)

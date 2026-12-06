from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import transaction

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)

from .models import (
    CashRegister,
    CashRegisterAccount,
)

from .test_models import TreasuryFixtures

from .services.balances import (
    get_register_account_balance,
    get_register_balances,
    get_all_register_balances,
)

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    CashRegisterNotFoundError,
    RegisterAccountNotFoundError,
)


User = get_user_model()


class TreasuryBalanceServiceTests(TreasuryFixtures):

    def setUp(self):

        super().setUp()

        self.prepare_test_opening_counts()


    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        cls.usd_mapping = CashRegisterAccount.objects.create(
            register=cls.register,
            currency=cls.usd,
            account=cls.usd_cash,
        )

        cls.second_cash = Account.objects.create(
            code="TEST-SECOND-BAL-AFN",
            name_en="Second Register Cash",
            name_fa="Second Register Cash",
            account_type="asset",
            currency=cls.afn,
            is_postable=True,
        )

        cls.second_mapping = CashRegisterAccount.objects.create(
            register=cls.second_register,
            currency=cls.afn,
            account=cls.second_cash,
        )

        cls.manager = User.objects.create_user(
            username="balance_manager",
            password="test-password",
            role="manager",
        )

        cls.cashier = User.objects.create_user(
            username="balance_cashier",
            password="test-password",
            role="cashier",
        )

        cls.accountant = User.objects.create_user(
            username="balance_accountant",
            password="test-password",
            role="accountant",
        )

    def get_balance(self, **overrides):

        data = {
            "user": self.owner,
            "register_account_id": self.register_account.pk,
        }

        data.update(overrides)

        return get_register_account_balance(**data)

    def create_cash_in(self):

        with transaction.atomic():

            journal = self.make_journal()

            movement = self.make_transaction(
                journal_entry=journal,
            )

            movement.save()

        return movement

    def create_cash_out(self):

        with transaction.atomic():

            journal = self.make_journal(
                source_reference="BALANCE-OUT-001",
                lines=[
                    {
                        "account_id": self.capital.pk,
                        "debit": "300.00",
                    },
                    {
                        "account_id": self.cash.pk,
                        "credit": "300.00",
                    },
                ],
            )

            movement = self.make_transaction(
                transaction_type="cash_out",
                source_account=self.register_account,
                source_session=self.session,
                destination_account=None,
                destination_session=None,
                amount=Decimal("300.00"),
                journal_entry=journal,
            )

            movement.save()

        return movement

    def test_empty_account_balance_is_zero(self):

        result = self.get_balance()

        self.assertEqual(
            result["balance"],
            Decimal("0"),
        )

    def test_empty_account_debit_is_zero(self):

        self.assertEqual(
            self.get_balance()["total_debit"],
            Decimal("0"),
        )

    def test_empty_account_credit_is_zero(self):

        self.assertEqual(
            self.get_balance()["total_credit"],
            Decimal("0"),
        )

    def test_balance_uses_decimal(self):

        self.assertIsInstance(
            self.get_balance()["balance"],
            Decimal,
        )

    def test_cash_in_increases_balance(self):

        self.create_cash_in()

        self.assertEqual(
            self.get_balance()["balance"],
            Decimal("1000.00"),
        )

    def test_cash_out_decreases_balance(self):

        self.create_cash_in()
        self.create_cash_out()

        self.assertEqual(
            self.get_balance()["balance"],
            Decimal("700.00"),
        )

    def test_debit_and_credit_totals(self):

        self.create_cash_in()
        self.create_cash_out()

        result = self.get_balance()

        self.assertEqual(
            result["total_debit"],
            Decimal("1000.00"),
        )

        self.assertEqual(
            result["total_credit"],
            Decimal("300.00"),
        )

    def test_balance_metadata(self):

        result = self.get_balance()

        self.assertEqual(
            result["register_id"],
            self.register.pk,
        )

        self.assertEqual(
            result["register_account_id"],
            self.register_account.pk,
        )

        self.assertEqual(
            result["account_id"],
            self.cash.pk,
        )

        self.assertEqual(result["currency"], "AFN")
        self.assertEqual(result["register_code"], "MAIN")
        self.assertTrue(result["is_active"])

    def test_historical_balance_before_transaction(self):

        self.create_cash_in()

        result = self.get_balance(
            as_of=self.today - timedelta(days=1),
        )

        self.assertEqual(
            result["balance"],
            Decimal("0"),
        )

    def test_historical_balance_on_transaction_date(self):

        self.create_cash_in()

        result = self.get_balance(
            as_of=self.today,
        )

        self.assertEqual(
            result["balance"],
            Decimal("1000.00"),
        )

    def test_historical_date_returned(self):

        result = self.get_balance(
            as_of=self.today,
        )

        self.assertEqual(
            result["as_of"],
            self.today,
        )

    def test_future_balance_date_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.get_balance(
                as_of=self.today + timedelta(days=1),
            )

    def test_invalid_balance_date_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            self.get_balance(as_of="2026-12-02")

    def test_draft_journal_excluded(self):

        journal = JournalEntry.objects.create(
            entry_number="TEST-BAL-DRAFT-001",
            entry_date=self.today,
            description="Draft balance test",
            source_type="treasury",
            status="draft",
            created_by=self.owner,
        )

        JournalEntryLine.objects.create(
            journal_entry=journal,
            account=self.cash,
            line_number=1,
            debit=Decimal("9000.00"),
            credit=Decimal("0"),
        )

        JournalEntryLine.objects.create(
            journal_entry=journal,
            account=self.capital,
            line_number=2,
            debit=Decimal("0"),
            credit=Decimal("9000.00"),
        )

        self.assertEqual(
            self.get_balance()["balance"],
            Decimal("0"),
        )

    def test_currency_balances_are_independent(self):

        self.create_cash_in()

        usd_result = self.get_balance(
            register_account_id=self.usd_mapping.pk,
        )

        self.assertEqual(
            usd_result["balance"],
            Decimal("0"),
        )

        self.assertEqual(
            usd_result["currency"],
            "USD",
        )

    def test_register_balances_are_independent(self):

        self.create_cash_in()

        result = self.get_balance(
            register_account_id=self.second_mapping.pk,
        )

        self.assertEqual(
            result["balance"],
            Decimal("0"),
        )

    def test_get_all_currencies_for_register(self):

        results = get_register_balances(
            user=self.owner,
            register_id=self.register.pk,
        )

        self.assertEqual(
            {item["currency"] for item in results},
            {"AFN", "USD"},
        )

    def test_get_all_register_balances(self):

        results = get_all_register_balances(
            user=self.owner,
        )

        self.assertEqual(len(results), 3)

    def test_filter_all_balances_by_currency(self):

        results = get_all_register_balances(
            user=self.owner,
            currency_id=self.afn.pk,
        )

        self.assertEqual(len(results), 2)

        self.assertTrue(
            all(
                item["currency"] == "AFN"
                for item in results
            )
        )

    def test_register_without_mapping_returns_empty(self):

        register = CashRegister.objects.create(
            code="BALANCE-EMPTY",
            name_en="Empty Register",
            name_fa="Empty Register",
        )

        results = get_register_balances(
            user=self.owner,
            register_id=register.pk,
        )

        self.assertEqual(results, [])

    def test_missing_register_rejected(self):

        with self.assertRaises(CashRegisterNotFoundError):

            get_register_balances(
                user=self.owner,
                register_id=999999999,
            )

    def test_missing_mapping_rejected(self):

        with self.assertRaises(RegisterAccountNotFoundError):

            self.get_balance(
                register_account_id=999999999,
            )

    def test_invalid_mapping_id_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(value=value):

                with self.assertRaises(TreasuryValidationError):

                    self.get_balance(
                        register_account_id=value,
                    )

    def test_invalid_register_id_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            get_register_balances(
                user=self.owner,
                register_id=True,
            )

    def test_invalid_currency_id_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            get_all_register_balances(
                user=self.owner,
                currency_id="1",
            )

    def deactivate_usd_mapping(self):

        self.close_balanced_test_session()

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "closed")

        self.usd_mapping.is_active = False

        self.usd_mapping.save(
            update_fields=["is_active"],
        )

        self.usd_mapping.refresh_from_db()

        self.assertFalse(self.usd_mapping.is_active)

    def test_inactive_mapping_excluded_by_default(self):

        self.deactivate_usd_mapping()

        results = get_all_register_balances(
            user=self.owner,
        )

        self.assertEqual(len(results), 2)

    def test_include_inactive_mapping(self):

        self.deactivate_usd_mapping()

        results = get_all_register_balances(
            user=self.owner,
            include_inactive=True,
        )

        self.assertEqual(len(results), 3)

        result = next(
            item for item in results
            if item["register_account_id"] == self.usd_mapping.pk
        )

        self.assertFalse(result["is_active"])

    def test_inactive_mapping_individually_visible(self):

        self.deactivate_usd_mapping()

        result = self.get_balance(
            register_account_id=self.usd_mapping.pk,
        )

        self.assertFalse(result["is_active"])

    def test_invalid_include_inactive_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            get_all_register_balances(
                user=self.owner,
                include_inactive="true",
            )

    def test_all_view_roles_allowed(self):

        for user in (
            self.owner,
            self.manager,
            self.cashier,
            self.accountant,
        ):

            with self.subTest(role=user.role):

                result = self.get_balance(user=user)

                self.assertEqual(
                    result["balance"],
                    Decimal("0"),
                )

    def test_anonymous_user_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            self.get_balance(user=AnonymousUser())

    def test_balance_read_creates_no_journal(self):

        before = JournalEntry.objects.count()

        self.get_balance()

        get_all_register_balances(
            user=self.owner,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            before,
        )

    def test_grouped_balance_avoids_n_plus_one(self):

        with self.assertNumQueries(2):

            results = get_all_register_balances(
                user=self.owner,
            )

        self.assertEqual(len(results), 3)

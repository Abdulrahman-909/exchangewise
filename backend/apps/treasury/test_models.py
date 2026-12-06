from contextlib import contextmanager
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .migration_test_base import TreasuryMigrationTestCase
from django.utils import timezone

from apps.accounting.models import Account, JournalEntry
from apps.accounting.services.posting import post_journal_entry
from apps.currencies.models import Currency

from .models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
    CashTransaction,
    CashCount,
)


User = get_user_model()


class TreasuryFixtures(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="treasury_owner",
            role="owner",
        )

        cls.today = timezone.localdate()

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

        cls.register = CashRegister.objects.create(
            code="MAIN",
            name_en="Main Register",
            name_fa="Main Register",
        )

        cls.second_register = CashRegister.objects.create(
            code="SECOND",
            name_en="Second Register",
            name_fa="Second Register",
        )

        cls.cash = Account.objects.create(
            code="TEST-CASH-AFN",
            name_en="Cash AFN",
            name_fa="Cash AFN",
            account_type="asset",
            currency=cls.afn,
            is_postable=True,
        )

        cls.capital = Account.objects.create(
            code="TEST-CAPITAL-AFN",
            name_en="Capital AFN",
            name_fa="Capital AFN",
            account_type="equity",
            currency=cls.afn,
            is_postable=True,
        )

        cls.usd_cash = Account.objects.create(
            code="TEST-CASH-USD",
            name_en="Cash USD",
            name_fa="Cash USD",
            account_type="asset",
            currency=cls.usd,
            is_postable=True,
        )

        cls.register_account = (
            CashRegisterAccount.objects.create(
                register=cls.register,
                currency=cls.afn,
                account=cls.cash,
            )
        )

        configure = getattr(cls, "configure_test_registers", None)

        if configure is not None:
            configure()
        else:
            TreasuryFixtures.configure_test_registers.__func__(cls)

        TreasuryFixtures.create_test_sessions.__func__(cls)

    @classmethod
    def configure_test_registers(cls):

        pass

    @classmethod
    def create_test_sessions(cls):

        if not CashRegisterAccount.objects.filter(
            register=cls.second_register,
            is_active=True,
        ).exists():
            fallback_account = Account.objects.create(
                code="TEST-SECOND-FALLBACK-AFN",
                name_en="Second Register Fallback Cash",
                name_fa="Second Register Fallback Cash",
                account_type="asset",
                currency=cls.afn,
                is_postable=True,
            )

            CashRegisterAccount.objects.create(
                register=cls.second_register,
                currency=cls.afn,
                account=fallback_account,
            )

        cls.session = CashSession.objects.create(
            register=cls.register,
            business_date=cls.today,
            opened_by=cls.owner,
        )

        cls.second_session = CashSession.objects.create(
            register=cls.second_register,
            business_date=cls.today,
            opened_by=cls.owner,
        )

    def make_register_account(self, **overrides):

        data = {
            "register": self.second_register,
            "currency": self.usd,
            "account": self.usd_cash,
        }

        data.update(overrides)

        return CashRegisterAccount(**data)

    def make_session(self, **overrides):

        data = {
            "register": self.register,
            "business_date": self.today,
            "opened_by": self.owner,
        }

        data.update(overrides)

        return CashSession(**data)

    def make_count(self, **overrides):

        data = {
            "session": self.session,
            "register_account": self.register_account,
            "count_type": "opening",
            "expected_amount": Decimal("1000.00"),
            "counted_amount": Decimal("1000.00"),
            "counted_by": self.owner,
        }

        data.update(overrides)

        return CashCount(**data)

    def prepare_test_opening_counts(self, session=None):

        from .services.balances import get_session_balance
        from .services.counts import record_opening_count

        if session is None:
            session = self.session

        mappings = list(
            CashRegisterAccount.objects.filter(
                register_id=session.register_id,
                is_active=True,
            ).order_by("pk")
        )

        self.assertTrue(mappings)

        with transaction.atomic():

            for mapping in mappings:

                balance = get_session_balance(
                    user=self.owner,
                    session_id=session.pk,
                    register_account_id=mapping.pk,
                )

                record_opening_count(
                    user=self.owner,
                    session_id=session.pk,
                    register_account_id=mapping.pk,
                    counted_amount=balance["opening_balance"],
                    notes="Test fixture opening count",
                )


    def prepare_balanced_session_counts(self, session=None):

        from .services.balances import get_session_balance
        from .services.counts import (
            record_opening_count,
            record_closing_count,
        )

        if session is None:
            session = self.session

        mappings = list(
            CashRegisterAccount.objects.filter(
                register_id=session.register_id,
                is_active=True,
            ).order_by("pk")
        )

        self.assertTrue(
            mappings,
            "Test session requires active register accounts.",
        )

        with transaction.atomic():

            for mapping in mappings:

                balance = get_session_balance(
                    user=self.owner,
                    session_id=session.pk,
                    register_account_id=mapping.pk,
                )

                opening = CashCount.objects.filter(
                    session=session,
                    register_account=mapping,
                    count_type="opening",
                ).first()

                if opening is None:

                    opening = record_opening_count(
                        user=self.owner,
                        session_id=session.pk,
                        register_account_id=mapping.pk,
                        counted_amount=balance["opening_balance"],
                        notes="Test fixture opening count",
                    )

                self.assertEqual(
                    opening.difference,
                    Decimal("0"),
                )

                closing = CashCount.objects.filter(
                    session=session,
                    register_account=mapping,
                    count_type="closing",
                ).first()

                if closing is None:

                    closing = record_closing_count(
                        user=self.owner,
                        session_id=session.pk,
                        register_account_id=mapping.pk,
                        counted_amount=balance["expected_balance"],
                        notes="Test fixture closing count",
                    )

                self.assertEqual(
                    closing.difference,
                    Decimal("0"),
                )

    def close_balanced_test_session(self, session=None):

        if session is None:
            session = self.session

        with transaction.atomic():

            self.prepare_balanced_session_counts(session)

            updated = CashSession.objects.filter(
                pk=session.pk,
                status="open",
            ).update(
                status="closed",
                closed_by=self.owner,
                closed_at=timezone.now(),
            )

            self.assertEqual(updated, 1)

        session.refresh_from_db()

        return session


    @contextmanager
    def rollback_test_operation(self):

        with transaction.atomic():

            yield

            transaction.set_rollback(True)


    def make_journal(self, **overrides):

        data = {
            "user": self.owner,
            "description": "Treasury test cash in",
            "source_type": "treasury",
            "source_reference": "TREASURY-TEST-001",
            "entry_date": self.today,
            "lines": [
                {
                    "account_id": self.cash.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "1000.00",
                },
            ],
        }

        data.update(overrides)

        return post_journal_entry(**data)

    def make_transaction(self, **overrides):

        data = {
            "transaction_type": "cash_in",
            "destination_account": self.register_account,
            "destination_session": self.session,
            "currency": self.afn,
            "amount": Decimal("1000.00"),
            "transaction_date": self.today,
            "description": "Test cash in",
            "created_by": self.owner,
        }

        data.update(overrides)

        if "journal_entry" not in data:
            data["journal_entry"] = self.make_journal()

        return CashTransaction(**data)

    def assert_database_rejects(self, instance):

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                instance.save(force_insert=True)


class CashRegisterTests(TreasuryFixtures):

    def test_register_created(self):

        self.assertEqual(self.register.code, "MAIN")
        self.assertTrue(self.register.is_active)

    def test_duplicate_register_code_rejected(self):

        self.assert_database_rejects(
            CashRegister(
                code="MAIN",
                name_en="Duplicate",
                name_fa="Duplicate",
            )
        )

    def test_string_representation(self):

        self.assertEqual(
            str(self.register),
            "MAIN - Main Register",
        )


class CashRegisterAccountTests(TreasuryFixtures):

    def test_valid_account(self):

        self.make_register_account().full_clean()

    def test_currency_mismatch_rejected(self):

        instance = self.make_register_account(
            currency=self.afn,
        )

        with self.assertRaises(ValidationError):
            instance.clean()

    def test_non_asset_account_rejected(self):

        instance = self.make_register_account(
            currency=self.afn,
            account=self.capital,
        )

        with self.assertRaises(ValidationError):
            instance.clean()

    def test_non_postable_account_rejected(self):

        account = Account.objects.create(
            code="TEST-NONPOSTABLE",
            name_en="Group",
            name_fa="Group",
            account_type="asset",
            is_postable=False,
        )

        instance = self.make_register_account(
            account=account,
        )

        with self.assertRaises(ValidationError):
            instance.clean()

    def test_duplicate_account_mapping_rejected(self):

        configuration_register = CashRegister.objects.create(
            code="TEST-DUPLICATE-MAPPING",
            name_en="Duplicate Mapping Register",
            name_fa="Duplicate Mapping Register",
        )

        with self.assertRaises(IntegrityError) as error:

            with transaction.atomic():

                self.make_register_account(
                    register=configuration_register,
                    currency=self.afn,
                    account=self.cash,
                ).save(force_insert=True)

        self.assertEqual(
            error.exception.__cause__.pgcode
            if hasattr(error.exception.__cause__, "pgcode")
            else error.exception.__cause__.sqlstate,
            "23505",
        )

    def test_inactive_register_rejected(self):

        self.second_register.is_active = False
        self.second_register.save()

        with self.assertRaises(ValidationError):
            self.make_register_account().clean()

    def test_inactive_currency_rejected(self):

        self.usd.is_active = False
        self.usd.save()

        with self.assertRaises(ValidationError):
            self.make_register_account().clean()


class CashSessionTests(TreasuryFixtures):

    def test_valid_session(self):

        self.session.full_clean()

    def test_future_business_date_rejected(self):

        instance = self.make_session(
            business_date=self.today + timedelta(days=1),
        )

        with self.assertRaises(ValidationError):
            instance.clean()

    def test_duplicate_daily_session_rejected(self):

        self.close_balanced_test_session()

        with self.assertRaises(IntegrityError) as error:

            with transaction.atomic():

                self.make_session().save(force_insert=True)

        self.assertEqual(
            error.exception.__cause__.diag.constraint_name,
            "treasury_unique_daily_session",
        )

    def test_closed_session_requires_metadata(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "Closing metadata is required.",
        ):

            with transaction.atomic():

                CashSession.objects.filter(
                    pk=self.session.pk,
                ).update(status="closed")

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "open")

    def test_inactive_register_rejected(self):

        self.register.is_active = False
        self.register.save()

        with self.assertRaises(ValidationError):
            self.make_session().clean()


class CashTransactionTests(TreasuryFixtures):

    def setUp(self):

        super().setUp()

        self.prepare_test_opening_counts()


    def test_valid_cash_in(self):

        instance = self.make_transaction()

        instance.full_clean()
        instance.save()

        self.assertIsNotNone(instance.pk)

    def test_zero_amount_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                amount=Decimal("0"),
            )

            with self.assertRaises(ValidationError):
                instance.clean()

    def test_negative_amount_database_rejected(self):

        with self.rollback_test_operation():
            self.assert_database_rejects(
                self.make_transaction(
                    amount=Decimal("-100"),
                )
            )

    def test_currency_precision_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                amount=Decimal("100.001"),
            )

            with self.assertRaises(ValidationError):
                instance.clean()

    def test_currency_mismatch_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                currency=self.usd,
            )

            with self.assertRaises(ValidationError):
                instance.clean()

    def test_session_register_mismatch_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                destination_session=self.second_session,
            )

            with self.assertRaises(ValidationError):
                instance.clean()

    def test_invalid_transaction_sides_rejected(self):

        with self.rollback_test_operation():
            self.assert_database_rejects(
                self.make_transaction(
                    destination_account=None,
                    destination_session=None,
                )
            )

    def test_wrong_journal_source_rejected(self):

        unmanaged_account = Account.objects.create(
            code="TEST-UNMANAGED-AFN",
            name_en="Unmanaged Asset AFN",
            name_fa="Unmanaged Asset AFN",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        journal = self.make_journal(
            source_type="manual",
            lines=[
                {
                    "account_id": unmanaged_account.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "1000.00",
                },
            ],
        )

        instance = self.make_transaction(
            journal_entry=journal,
        )

        with self.assertRaises(ValidationError):
            instance.clean()


class CashCountTests(TreasuryFixtures):

    def test_valid_cash_count(self):

        instance = self.make_count()

        instance.full_clean()
        instance.save()

        self.assertIsNotNone(instance.pk)

    def test_zero_difference(self):

        self.assertEqual(
            self.make_count().difference,
            Decimal("0"),
        )

    def test_shortage_difference(self):

        instance = self.make_count(
            counted_amount=Decimal("950.00"),
        )

        self.assertEqual(
            instance.difference,
            Decimal("-50.00"),
        )

    def test_surplus_difference(self):

        instance = self.make_count(
            counted_amount=Decimal("1050.00"),
        )

        self.assertEqual(
            instance.difference,
            Decimal("50.00"),
        )

    def test_negative_count_rejected(self):

        self.assert_database_rejects(
            self.make_count(
                counted_amount=Decimal("-1"),
            )
        )

    def test_duplicate_count_rejected(self):

        self.make_count().save()

        self.assert_database_rejects(
            self.make_count()
        )


class HistoricalSessionConstraintTests(TreasuryMigrationTestCase):

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

    def test_duplicate_open_session_rejected(self):

        register = CashRegister.objects.create(
            code="TEST-OPEN-CONSTRAINT",
            name_en="Open Constraint Register",
            name_fa="Open Constraint Register",
        )

        account = Account.objects.create(
            code="TEST-OPEN-CONSTRAINT-AFN",
            name_en="Open Constraint Cash",
            name_fa="Open Constraint Cash",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        CashRegisterAccount.objects.create(
            register=register,
            currency=self.afn,
            account=account,
        )

        with self.historical_fixture_state():

            CashSession.objects.create(
                register=register,
                business_date=self.today - timedelta(days=1),
                opened_by=self.owner,
                status="open",
            )

        with self.assertRaises(IntegrityError) as error:

            with transaction.atomic():

                CashSession.objects.create(
                    register=register,
                    business_date=self.today,
                    opened_by=self.owner,
                    status="open",
                )

        self.assertEqual(
            error.exception.__cause__.diag.constraint_name,
            "treasury_one_open_session",
        )

        self.assertEqual(
            CashSession.objects.filter(
                register=register,
                status="open",
            ).count(),
            1,
        )

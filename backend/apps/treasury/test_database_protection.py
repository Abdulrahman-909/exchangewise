from django.db import IntegrityError, transaction

from apps.accounting.models import Account

from .models import CashRegister, CashRegisterAccount
from .test_models import TreasuryFixtures
from .migration_test_base import TreasuryMigrationTestCase


class RegisterAccountProtectionTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.configuration_register = CashRegister.objects.create(
            code="DB-MAPPING-CONFIG",
            name_en="Database Mapping Register",
            name_fa="Database Mapping Register",
        )

    def make_register_account(self, **overrides):

        overrides.setdefault(
            "register",
            self.configuration_register,
        )

        return super().make_register_account(**overrides)

    def assert_protection(self, message, operation):

        with self.assertRaisesMessage(IntegrityError, message):
            with transaction.atomic():
                operation()

    def test_valid_mapping_allowed(self):

        instance = self.make_register_account()
        instance.save()

        self.assertIsNotNone(instance.pk)

    def test_non_asset_account_rejected(self):

        instance = self.make_register_account(
            currency=self.afn,
            account=self.capital,
        )

        self.assert_protection(
            "Cash register account must be an asset account.",
            instance.save,
        )

    def test_non_postable_account_rejected(self):

        account = Account.objects.create(
            code="TEST-GROUP",
            name_en="Test Group",
            name_fa="Test Group",
            account_type="asset",
            is_postable=False,
        )

        instance = self.make_register_account(
            account=account,
        )

        self.assert_protection(
            "Cash register account must be postable.",
            instance.save,
        )

    def test_currency_mismatch_rejected(self):

        instance = self.make_register_account(
            currency=self.afn,
        )

        self.assert_protection(
            "Cash register account currency mismatch.",
            instance.save,
        )

    def test_inactive_register_rejected(self):

        self.configuration_register.is_active = False
        self.configuration_register.save()

        instance = self.make_register_account()

        self.assert_protection(
            "Cash register must be active.",
            instance.save,
        )

    def test_inactive_account_rejected(self):

        self.usd_cash.is_active = False
        self.usd_cash.save()

        instance = self.make_register_account()

        self.assert_protection(
            "Accounting account must be active.",
            instance.save,
        )

    def test_inactive_currency_rejected(self):

        self.usd.is_active = False
        self.usd.save()

        instance = self.make_register_account()

        self.assert_protection(
            "Currency must be active.",
            instance.save,
        )

    def test_register_change_rejected(self):

        self.assert_protection(
            "Cash register account mapping is immutable.",
            lambda: CashRegisterAccount.objects.filter(
                pk=self.register_account.pk,
            ).update(
                register=self.second_register,
            ),
        )

    def test_currency_change_rejected(self):

        self.assert_protection(
            "Cash register account mapping is immutable.",
            lambda: CashRegisterAccount.objects.filter(
                pk=self.register_account.pk,
            ).update(
                currency=self.usd,
            ),
        )

    def test_account_change_rejected(self):

        self.assert_protection(
            "Cash register account mapping is immutable.",
            lambda: CashRegisterAccount.objects.filter(
                pk=self.register_account.pk,
            ).update(
                account=self.usd_cash,
            ),
        )

    def test_mapping_deletion_rejected(self):

        self.assert_protection(
            "Cash register account mappings cannot be deleted.",
            lambda: CashRegisterAccount.objects.filter(
                pk=self.register_account.pk,
            ).delete(),
        )

    def test_mapping_deactivation_allowed(self):

        self.close_balanced_test_session()

        CashRegisterAccount.objects.filter(
            pk=self.register_account.pk,
        ).update(is_active=False)

        self.register_account.refresh_from_db()

        self.assertFalse(
            self.register_account.is_active
        )

    def test_mapping_reactivation_allowed(self):

        self.close_balanced_test_session()

        CashRegisterAccount.objects.filter(
            pk=self.register_account.pk,
        ).update(is_active=False)

        CashRegisterAccount.objects.filter(
            pk=self.register_account.pk,
        ).update(is_active=True)

        self.register_account.refresh_from_db()

        self.assertTrue(
            self.register_account.is_active
        )

    def test_invalid_reactivation_rejected(self):

        self.close_balanced_test_session()

        CashRegisterAccount.objects.filter(
            pk=self.register_account.pk,
        ).update(is_active=False)

        self.cash.is_active = False
        self.cash.save()

        self.assert_protection(
            "Accounting account must be active.",
            lambda: CashRegisterAccount.objects.filter(
                pk=self.register_account.pk,
            ).update(is_active=True),
        )


from datetime import timedelta

from django.utils import timezone

from .models import CashSession


class CashSessionProtectionTests(TreasuryFixtures):

    def assert_protection(self, message, operation):

        with self.assertRaisesMessage(IntegrityError, message):
            with transaction.atomic():
                operation()

    def update_session(self, **changes):

        return CashSession.objects.filter(
            pk=self.session.pk,
        ).update(**changes)

    def close_session(self):

        return self.close_balanced_test_session()

    def test_valid_session_creation_allowed(self):

        from apps.accounting.models import Account
        from .models import CashRegister, CashRegisterAccount

        register = CashRegister.objects.create(
            code="DB-VALID-SESSION",
            name_en="Valid Session Register",
            name_fa="Valid Session Register",
        )

        account = Account.objects.create(
            code="TEST-DB-SESSION-AFN",
            name_en="Valid Session Cash",
            name_fa="Valid Session Cash",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        CashRegisterAccount.objects.create(
            register=register,
            currency=self.afn,
            account=account,
        )

        instance = CashSession.objects.create(
            register=register,
            business_date=self.today,
            opened_by=self.owner,
        )

        self.assertEqual(instance.status, "open")
        self.assertIsNotNone(instance.pk)
        self.assertEqual(instance.business_date, self.today)

    def test_closed_session_creation_rejected(self):

        instance = self.make_session(
            business_date=self.today - timedelta(days=1),
            status="closed",
            closed_by=self.owner,
            closed_at=timezone.now() + timedelta(seconds=1),
        )

        self.assert_protection(
            "New cash sessions must be open.",
            instance.save,
        )

    def test_future_session_date_rejected(self):

        instance = self.make_session(
            business_date=self.today + timedelta(days=1),
        )

        self.assert_protection(
            "Cash session date cannot be in the future.",
            instance.save,
        )

    def test_inactive_register_session_rejected(self):

        self.register.is_active = False
        self.register.save()

        instance = self.make_session(
            business_date=self.today - timedelta(days=1),
        )

        self.assert_protection(
            "Cannot open an inactive cash register.",
            instance.save,
        )

    def test_register_change_rejected(self):

        self.assert_protection(
            "Cash session identity is immutable.",
            lambda: self.update_session(
                register=self.second_register,
            ),
        )

    def test_business_date_change_rejected(self):

        self.assert_protection(
            "Cash session identity is immutable.",
            lambda: self.update_session(
                business_date=self.today - timedelta(days=1),
            ),
        )

    def test_opening_time_change_rejected(self):

        self.assert_protection(
            "Cash session identity is immutable.",
            lambda: self.update_session(
                opened_at=self.session.opened_at
                - timedelta(hours=1),
            ),
        )

    def test_invalid_status_rejected(self):

        self.assert_protection(
            "Invalid cash session status.",
            lambda: self.update_session(
                status="invalid",
            ),
        )

    def test_closing_without_metadata_rejected(self):

        self.assert_protection(
            "Closing metadata is required.",
            lambda: self.update_session(
                status="closed",
            ),
        )

    def test_invalid_closing_time_rejected(self):

        self.assert_protection(
            "Closing time cannot precede opening time.",
            lambda: self.update_session(
                status="closed",
                closed_by=self.owner,
                closed_at=self.session.opened_at
                - timedelta(seconds=1),
            ),
        )

    def test_valid_closing_allowed(self):

        self.close_session()

        self.assertEqual(self.session.status, "closed")
        self.assertEqual(self.session.closed_by, self.owner)
        self.assertIsNotNone(self.session.closed_at)

    def test_closed_session_reopening_rejected(self):

        self.close_session()

        self.assert_protection(
            "Closed cash sessions are immutable.",
            lambda: self.update_session(
                status="open",
                closed_by=None,
                closed_at=None,
            ),
        )

    def test_closed_session_modification_rejected(self):

        self.close_session()

        self.assert_protection(
            "Closed cash sessions are immutable.",
            lambda: self.update_session(
                notes="Modified after closing",
            ),
        )

    def test_session_deletion_rejected(self):

        self.assert_protection(
            "Cash sessions cannot be deleted.",
            lambda: CashSession.objects.filter(
                pk=self.session.pk,
            ).delete(),
        )


from decimal import Decimal

from apps.accounting.models import JournalEntry

from .models import CashTransaction


class CashTransactionProtectionTests(TreasuryFixtures):

    def setUp(self):

        super().setUp()

        self.prepare_test_opening_counts()


    def assert_protection(self, message, operation):

        with self.assertRaisesMessage(IntegrityError, message):
            with transaction.atomic():
                operation()

    def test_valid_transaction_allowed(self):

        instance = self.make_transaction()
        instance.save()

        self.assertIsNotNone(instance.pk)

    def test_zero_amount_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                amount=Decimal("0"),
            )

            self.assert_protection(
                "Cash transaction amount must be positive and finite.",
                instance.save,
            )

    def test_negative_amount_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                amount=Decimal("-100"),
            )

            self.assert_protection(
                "Cash transaction amount must be positive and finite.",
                instance.save,
            )

    def test_nan_amount_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction()

            with self.assertRaisesMessage(
                IntegrityError,
                "Cash transaction amount must be positive and finite.",
            ):
                with transaction.atomic():

                    from django.db import connection

                    instance.save()

                    with connection.cursor() as cursor:

                        cursor.execute(
                            """
                            INSERT INTO treasury_cashtransaction (
                                reference,
                                transaction_type,
                                source_account_id,
                                destination_account_id,
                                source_session_id,
                                destination_session_id,
                                currency_id,
                                amount,
                                transaction_date,
                                description,
                                journal_entry_id,
                                created_by_id,
                                created_at
                            )
                            SELECT
                                reference,
                                transaction_type,
                                source_account_id,
                                destination_account_id,
                                source_session_id,
                                destination_session_id,
                                currency_id,
                                'NaN'::numeric,
                                transaction_date,
                                description,
                                journal_entry_id,
                                created_by_id,
                                created_at
                            FROM treasury_cashtransaction
                            WHERE id = %s
                            """,
                            [instance.pk],
                        )

    def test_invalid_precision_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                amount=Decimal("100.001"),
            )

            self.assert_protection(
                "Cash transaction currency precision mismatch.",
                instance.save,
            )

    def test_future_transaction_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                transaction_date=self.today + timedelta(days=1),
            )

            self.assert_protection(
                "Cash transaction date cannot be in the future.",
                instance.save,
            )

    def test_missing_transaction_sides_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                destination_account=None,
                destination_session=None,
            )

            self.assert_protection(
                "Invalid cash transaction sides.",
                instance.save,
            )

    def test_same_account_transfer_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                transaction_type="transfer",
                source_account=self.register_account,
                source_session=self.session,
            )

            self.assert_protection(
                "Invalid cash transaction sides.",
                instance.save,
            )

    def test_currency_mismatch_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                currency=self.usd,
            )

            self.assert_protection(
                "Cash transaction currency mismatch.",
                instance.save,
            )

    def test_session_register_mismatch_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                destination_session=self.second_session,
            )

            self.assert_protection(
                "Cash transaction session register mismatch.",
                instance.save,
            )

    def test_closed_session_rejected(self):

        with self.rollback_test_operation():
            self.close_balanced_test_session()

            instance = self.make_transaction()

            self.assert_protection(
                "Cash transaction requires an open session.",
                instance.save,
            )

    def test_session_date_mismatch_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                transaction_date=self.today - timedelta(days=1),
            )

            self.assert_protection(
                "Cash transaction session date mismatch.",
                instance.save,
            )

    def test_inactive_register_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction()

            self.register.is_active = False
            self.register.save()

            self.assert_protection(
                "Cash transaction requires active accounts and registers.",
                instance.save,
            )

    def test_inactive_ledger_account_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction()

            self.cash.is_active = False
            self.cash.save()

            self.assert_protection(
                "Cash transaction requires active accounts and registers.",
                instance.save,
            )

    def test_inactive_currency_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction()

            self.afn.is_active = False
            self.afn.save()

            self.assert_protection(
                "Cash transaction currency must be active.",
                instance.save,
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

        self.assert_protection(
            "A treasury journal entry is required.",
            instance.save,
        )

    def test_amount_modification_rejected(self):

        instance = self.make_transaction()
        instance.save()

        self.assert_protection(
            "Cash transactions are immutable.",
            lambda: CashTransaction.objects.filter(
                pk=instance.pk,
            ).update(
                amount=Decimal("2000"),
            ),
        )

    def test_description_modification_rejected(self):

        instance = self.make_transaction()
        instance.save()

        self.assert_protection(
            "Cash transactions are immutable.",
            lambda: CashTransaction.objects.filter(
                pk=instance.pk,
            ).update(
                description="Modified transaction",
            ),
        )

    def test_transaction_deletion_rejected(self):

        instance = self.make_transaction()
        instance.save()

        self.assert_protection(
            "Cash transactions cannot be deleted.",
            lambda: CashTransaction.objects.filter(
                pk=instance.pk,
            ).delete(),
        )


from django.db import connection

from .models import CashCount


class CashCountProtectionTests(TreasuryFixtures):

    def assert_protection(self, message, operation):

        with self.assertRaisesMessage(IntegrityError, message):
            with transaction.atomic():
                operation()

    def test_valid_opening_count_allowed(self):

        instance = self.make_count()
        instance.save()

        self.assertIsNotNone(instance.pk)
        self.assertEqual(instance.count_type, "opening")

    def test_valid_closing_count_allowed(self):

        self.make_count().save()

        instance = self.make_count(
            count_type="closing",
        )

        instance.save()

        self.assertIsNotNone(instance.pk)
        self.assertEqual(instance.count_type, "closing")

    def test_negative_counted_amount_rejected(self):

        instance = self.make_count(
            counted_amount=Decimal("-100"),
        )

        self.assert_protection(
            "Counted cash amount cannot be negative.",
            instance.save,
        )

    def test_negative_expected_amount_allowed(self):

        instance = self.make_count(
            expected_amount=Decimal("-100"),
            counted_amount=Decimal("0"),
        )

        instance.save()

        self.assertEqual(
            instance.difference,
            Decimal("100"),
        )

    def test_invalid_count_type_rejected(self):

        instance = self.make_count(
            count_type="invalid",
        )

        self.assert_protection(
            "Invalid cash count type.",
            instance.save,
        )

    def test_expected_amount_precision_rejected(self):

        instance = self.make_count(
            expected_amount=Decimal("100.001"),
        )

        self.assert_protection(
            "Cash count currency precision mismatch.",
            instance.save,
        )

    def test_counted_amount_precision_rejected(self):

        instance = self.make_count(
            counted_amount=Decimal("100.001"),
        )

        self.assert_protection(
            "Cash count currency precision mismatch.",
            instance.save,
        )

    def test_nan_expected_amount_rejected(self):

        instance = self.make_count()

        def insert_nan():

            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO treasury_cashcount (
                        session_id,
                        register_account_id,
                        count_type,
                        expected_amount,
                        counted_amount,
                        counted_by_id,
                        counted_at,
                        notes
                    )
                    VALUES (
                        %s, %s, %s,
                        'NaN'::numeric,
                        %s, %s, %s, %s
                    )
                    """,
                    [
                        instance.session_id,
                        instance.register_account_id,
                        instance.count_type,
                        instance.counted_amount,
                        instance.counted_by_id,
                        timezone.now(),
                        instance.notes,
                    ],
                )

        self.assert_protection(
            "Cash count amounts must be finite.",
            insert_nan,
        )

    def test_nan_counted_amount_rejected(self):

        instance = self.make_count()

        def insert_nan():

            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO treasury_cashcount (
                        session_id,
                        register_account_id,
                        count_type,
                        expected_amount,
                        counted_amount,
                        counted_by_id,
                        counted_at,
                        notes
                    )
                    VALUES (
                        %s, %s, %s, %s,
                        'NaN'::numeric,
                        %s, %s, %s
                    )
                    """,
                    [
                        instance.session_id,
                        instance.register_account_id,
                        instance.count_type,
                        instance.expected_amount,
                        instance.counted_by_id,
                        timezone.now(),
                        instance.notes,
                    ],
                )

        self.assert_protection(
            "Cash count amounts must be finite.",
            insert_nan,
        )

    def test_session_register_mismatch_rejected(self):

        instance = self.make_count(
            session=self.second_session,
        )

        self.assert_protection(
            "Cash count session register mismatch.",
            instance.save,
        )

    def test_closed_session_rejected(self):

        self.close_balanced_test_session()

        instance = self.make_count()

        self.assert_protection(
            "Cash count requires an open session.",
            instance.save,
        )

    def test_inactive_register_rejected(self):

        self.register.is_active = False
        self.register.save()

        instance = self.make_count()

        self.assert_protection(
            "Cash count requires an active register.",
            instance.save,
        )

    def test_inactive_ledger_account_rejected(self):

        self.cash.is_active = False
        self.cash.save()

        instance = self.make_count()

        self.assert_protection(
            "Invalid cash count ledger account.",
            instance.save,
        )

    def test_inactive_currency_rejected(self):

        self.afn.is_active = False
        self.afn.save()

        instance = self.make_count()

        self.assert_protection(
            "Cash count currency must be active.",
            instance.save,
        )

    def test_amount_modification_rejected(self):

        instance = self.make_count()
        instance.save()

        self.assert_protection(
            "Cash counts are immutable.",
            lambda: CashCount.objects.filter(
                pk=instance.pk,
            ).update(
                counted_amount=Decimal("2000"),
            ),
        )

    def test_notes_modification_rejected(self):

        instance = self.make_count()
        instance.save()

        self.assert_protection(
            "Cash counts are immutable.",
            lambda: CashCount.objects.filter(
                pk=instance.pk,
            ).update(
                notes="Modified cash count",
            ),
        )

    def test_cash_count_deletion_rejected(self):

        instance = self.make_count()
        instance.save()

        self.assert_protection(
            "Cash counts cannot be deleted.",
            lambda: CashCount.objects.filter(
                pk=instance.pk,
            ).delete(),
        )


class LegacyInactiveMappingProtectionTests(TreasuryMigrationTestCase):

    legacy_migration = (
        "treasury",
        "0017_protect_business_dates",
    )

    def setUp(self):

        super().setUp()

        TreasuryFixtures.setUpTestData.__func__(self)

    make_count = TreasuryFixtures.make_count
    make_journal = TreasuryFixtures.make_journal
    make_transaction = TreasuryFixtures.make_transaction

    prepare_test_opening_counts = (
        TreasuryFixtures.prepare_test_opening_counts
    )

    rollback_test_operation = (
        TreasuryFixtures.rollback_test_operation
    )

    def assert_protection(self, message, operation):

        with self.assertRaisesMessage(IntegrityError, message):

            with transaction.atomic():

                operation()

    def prepare_inactive_mapping(self):

        with self.historical_fixture_state(
            target=self.legacy_migration,
        ):

            updated = CashRegisterAccount.objects.filter(
                pk=self.register_account.pk,
            ).update(is_active=False)

            self.assertEqual(updated, 1)

        self.register_account.refresh_from_db()
        self.session.refresh_from_db()

        self.assertFalse(self.register_account.is_active)
        self.assertEqual(self.session.status, "open")

    def test_inactive_mapping_transaction_rejected(self):

        self.prepare_test_opening_counts()

        self.prepare_inactive_mapping()

        with self.rollback_test_operation():

            instance = self.make_transaction()

            self.assert_protection(
                "Cash transaction requires active accounts and registers.",
                instance.save,
            )

    def test_inactive_mapping_count_rejected(self):

        self.prepare_inactive_mapping()

        instance = self.make_count()

        self.assert_protection(
            "Cash count requires an active account mapping.",
            instance.save,
        )

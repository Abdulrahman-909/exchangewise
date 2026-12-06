from decimal import Decimal

from django.db import IntegrityError, transaction

from apps.accounting.models import Account

from .models import CashRegisterAccount
from .test_models import TreasuryFixtures


class JournalLineProtectionTests(TreasuryFixtures):

    def setUp(self):

        super().setUp()

        self.prepare_test_opening_counts()


    def assert_protection(self, message, operation):

        with self.assertRaisesMessage(IntegrityError, message):
            with transaction.atomic():
                operation()

    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        account = Account.objects.create(
            code="TEST-SECOND-CASH-AFN",
            name_en="Second Cash AFN",
            name_fa="Second Cash AFN",
            account_type="asset",
            currency=cls.afn,
            is_postable=True,
        )

        cls.second_mapping = CashRegisterAccount.objects.create(
            register=cls.second_register,
            currency=cls.afn,
            account=account,
        )

    def make_second_cash_mapping(self):

        self.prepare_test_opening_counts(self.second_session)

        return self.second_mapping

    def make_cash_out(self, journal, **overrides):

        data = {
            "transaction_type": "cash_out",
            "source_account": self.register_account,
            "source_session": self.session,
            "destination_account": None,
            "destination_session": None,
            "journal_entry": journal,
        }

        data.update(overrides)

        return self.make_transaction(**data)

    def make_transfer(self, mapping, journal, **overrides):

        data = {
            "transaction_type": "transfer",
            "source_account": self.register_account,
            "source_session": self.session,
            "destination_account": mapping,
            "destination_session": self.second_session,
            "journal_entry": journal,
        }

        data.update(overrides)

        return self.make_transaction(**data)

    def test_valid_cash_in_journal(self):

        instance = self.make_transaction()
        instance.save()

        self.assertIsNotNone(instance.pk)

    def test_cash_in_amount_mismatch_rejected(self):

        with self.rollback_test_operation():
            instance = self.make_transaction(
                amount=Decimal("500.00"),
            )

            self.assert_protection(
                "Cash in journal debit does not match transaction.",
                instance.save,
            )

    def test_cash_in_wrong_direction_rejected(self):

        with self.rollback_test_operation():
            journal = self.make_journal(
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "credit": "1000.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "debit": "1000.00",
                    },
                ],
            )

            instance = self.make_transaction(
                journal_entry=journal,
            )

            self.assert_protection(
                "Cash in journal debit does not match transaction.",
                instance.save,
            )

    def test_cash_in_wrong_account_rejected(self):

        with self.rollback_test_operation():
            mapping = self.make_second_cash_mapping()

            journal = self.make_journal(
                lines=[
                    {
                        "account_id": mapping.account_id,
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
                "Cash in journal debit does not match transaction.",
                instance.save,
            )

    def test_cash_in_cash_counterpart_rejected(self):

        with self.rollback_test_operation():
            mapping = self.make_second_cash_mapping()

            journal = self.make_journal(
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": mapping.account_id,
                        "credit": "1000.00",
                    },
                ],
            )

            instance = self.make_transaction(
                journal_entry=journal,
            )

            self.assert_protection(
                "Invalid cash in counterpart account.",
                instance.save,
            )

    def test_valid_cash_out_journal(self):

        journal = self.make_journal(
            lines=[
                {
                    "account_id": self.capital.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.cash.pk,
                    "credit": "1000.00",
                },
            ],
        )

        instance = self.make_cash_out(journal)
        instance.save()

        self.assertIsNotNone(instance.pk)

    def test_cash_out_wrong_direction_rejected(self):

        with self.rollback_test_operation():
            journal = self.make_journal()

            instance = self.make_cash_out(journal)

            self.assert_protection(
                "Cash out journal credit does not match transaction.",
                instance.save,
            )

    def test_cash_out_amount_mismatch_rejected(self):

        with self.rollback_test_operation():
            journal = self.make_journal(
                lines=[
                    {
                        "account_id": self.capital.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.cash.pk,
                        "credit": "1000.00",
                    },
                ],
            )

            instance = self.make_cash_out(
                journal,
                amount=Decimal("500.00"),
            )

            self.assert_protection(
                "Cash out journal credit does not match transaction.",
                instance.save,
            )

    def test_cash_out_cash_counterpart_rejected(self):

        with self.rollback_test_operation():
            mapping = self.make_second_cash_mapping()

            journal = self.make_journal(
                lines=[
                    {
                        "account_id": mapping.account_id,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.cash.pk,
                        "credit": "1000.00",
                    },
                ],
            )

            instance = self.make_cash_out(journal)

            self.assert_protection(
                "Invalid cash out counterpart account.",
                instance.save,
            )

    def test_valid_transfer_journal(self):

        mapping = self.make_second_cash_mapping()

        journal = self.make_journal(
            lines=[
                {
                    "account_id": mapping.account_id,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.cash.pk,
                    "credit": "1000.00",
                },
            ],
        )

        instance = self.make_transfer(
            mapping,
            journal,
        )

        instance.save()

        self.assertIsNotNone(instance.pk)

    def test_transfer_wrong_journal_rejected(self):

        with self.rollback_test_operation():
            mapping = self.make_second_cash_mapping()

            journal = self.make_journal()

            instance = self.make_transfer(
                mapping,
                journal,
            )

            self.assert_protection(
                "Transfer journal lines do not match transaction.",
                instance.save,
            )

    def test_extra_journal_lines_rejected(self):

        with self.rollback_test_operation():
            journal = self.make_journal(
                lines=[
                    {
                        "account_id": self.cash.pk,
                        "debit": "1000.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "500.00",
                    },
                    {
                        "account_id": self.capital.pk,
                        "credit": "500.00",
                    },
                ],
            )

            instance = self.make_transaction(
                journal_entry=journal,
            )

            self.assert_protection(
                "Cash transaction journal must contain exactly two lines.",
                instance.save,
            )

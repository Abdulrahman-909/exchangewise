from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
)
from .test_models import TreasuryFixtures


class SessionRequirementProtectionTests(TreasuryFixtures):

    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        cls.usd_mapping = CashRegisterAccount.objects.create(
            register=cls.register,
            currency=cls.usd,
            account=cls.usd_cash,
        )

    def close_directly(self):

        return CashSession.objects.filter(
            pk=self.session.pk,
        ).update(
            status="closed",
            closed_by=self.owner,
            closed_at=timezone.now(),
        )

    def assert_session_open(self):

        self.session.refresh_from_db()
        self.assertEqual(self.session.status, "open")
        self.assertIsNone(self.session.closed_at)

    def assert_closure_rejected(self, message):

        with self.assertRaisesMessage(
            IntegrityError,
            message,
        ):

            with transaction.atomic():

                self.close_directly()

        self.assert_session_open()

    def test_opening_without_mapping_rejected(self):

        register = CashRegister.objects.create(
            code="REQUIREMENTS-EMPTY",
            name_en="Empty Register",
            name_fa="Empty Register",
        )

        with self.assertRaisesMessage(
            IntegrityError,
            "The cash session has no active register accounts.",
        ):

            with transaction.atomic():

                CashSession.objects.create(
                    register=register,
                    business_date=self.today,
                    opened_by=self.owner,
                )

        self.assertFalse(
            CashSession.objects.filter(
                register=register,
            ).exists()
        )

    def test_closing_without_opening_counts_rejected(self):

        self.assert_closure_rejected(
            "Opening counts are required before closing a cash session."
        )

    def test_closing_without_closing_counts_rejected(self):

        self.prepare_test_opening_counts()

        self.assert_closure_rejected(
            "Closing counts are required before closing a cash session."
        )

    def test_closing_with_missing_currency_opening_rejected(self):

        self.make_count(
            expected_amount=0,
            counted_amount=0,
        ).save(force_insert=True)

        self.assert_closure_rejected(
            "Opening counts are required before closing a cash session."
        )

    def test_closing_with_missing_currency_closing_rejected(self):

        self.prepare_test_opening_counts()

        self.make_count(
            count_type="closing",
            expected_amount=0,
            counted_amount=0,
        ).save(force_insert=True)

        self.assert_closure_rejected(
            "Closing counts are required before closing a cash session."
        )

    def test_closing_with_all_required_counts_allowed(self):

        self.prepare_balanced_session_counts()

        updated = self.close_directly()

        self.assertEqual(updated, 1)

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "closed")
        self.assertEqual(self.session.closed_by_id, self.owner.pk)
        self.assertIsNotNone(self.session.closed_at)

    def test_opening_with_only_inactive_mapping_rejected(self):

        self.close_balanced_test_session()

        CashRegisterAccount.objects.filter(
            register=self.register,
        ).update(is_active=False)

        with self.assertRaisesMessage(
            IntegrityError,
            "The cash session has no active register accounts.",
        ):

            with transaction.atomic():

                CashSession.objects.create(
                    register=self.register,
                    business_date=self.today,
                    opened_by=self.owner,
                )

    def test_closing_with_inactive_ledger_account_rejected(self):

        self.prepare_balanced_session_counts()

        type(self.cash).objects.filter(
            pk=self.cash.pk,
        ).update(is_active=False)

        self.assert_closure_rejected(
            "Cash session requires eligible register accounts."
        )

    def test_closing_with_inactive_currency_rejected(self):

        self.prepare_balanced_session_counts()

        type(self.usd).objects.filter(
            pk=self.usd.pk,
        ).update(is_active=False)

        self.assert_closure_rejected(
            "Cash session requires eligible register accounts."
        )

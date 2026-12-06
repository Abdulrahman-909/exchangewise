from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import CashSession
from .test_models import TreasuryFixtures


class SessionDiscrepancyProtectionTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        User = get_user_model()

        cls.cashier = User.objects.create_user(
            username="discrepancy_cashier",
            password="test-password",
            role="cashier",
        )

        cls.manager = User.objects.create_user(
            username="discrepancy_manager",
            password="test-password",
            role="manager",
        )

        cls.accountant = User.objects.create_user(
            username="discrepancy_accountant",
            password="test-password",
            role="accountant",
        )

    def prepare_counts(self, *, discrepancy=False):

        self.make_count(
            count_type="opening",
            expected_amount=0,
            counted_amount=0,
        ).save(force_insert=True)

        self.make_count(
            count_type="closing",
            expected_amount=0,
            counted_amount=100 if discrepancy else 0,
        ).save(force_insert=True)

    def close_directly(
        self,
        *,
        user=None,
        has_discrepancy=False,
        reason="",
    ):

        user = user or self.owner
        now = timezone.now()

        return CashSession.objects.filter(
            pk=self.session.pk,
        ).update(
            status="closed",
            closed_by=user,
            closed_at=now,
            has_discrepancy=has_discrepancy,
            discrepancy_reason=reason,
            discrepancy_approved_by=(
                user if has_discrepancy else None
            ),
            discrepancy_approved_at=(
                now if has_discrepancy else None
            ),
        )

    def assert_rejected(self, message, **kwargs):

        with self.assertRaisesMessage(
            IntegrityError,
            message,
        ):

            with transaction.atomic():

                self.close_directly(**kwargs)

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "open")
        self.assertIsNone(self.session.closed_at)
        self.assertFalse(self.session.has_discrepancy)

    def test_concealed_discrepancy_rejected(self):

        self.prepare_counts(discrepancy=True)

        self.assert_rejected(
            "Session discrepancy metadata does not match cash counts."
        )

    def test_false_discrepancy_rejected(self):

        self.prepare_counts()

        self.assert_rejected(
            "Session discrepancy metadata does not match cash counts.",
            has_discrepancy=True,
            reason="Incorrect discrepancy flag",
        )

    def test_cashier_discrepancy_approval_rejected(self):

        self.prepare_counts(discrepancy=True)

        self.assert_rejected(
            "Closing a session with cash discrepancies requires management approval.",
            user=self.cashier,
            has_discrepancy=True,
            reason="Cash difference",
        )

    def test_empty_reason_rejected(self):

        self.prepare_counts(discrepancy=True)

        self.assert_rejected(
            "A valid discrepancy reason is required.",
            has_discrepancy=True,
        )

    def test_whitespace_reason_rejected(self):

        self.prepare_counts(discrepancy=True)

        self.assert_rejected(
            "A valid discrepancy reason is required.",
            has_discrepancy=True,
            reason="   ",
        )

    def test_accountant_closure_rejected(self):

        self.prepare_counts()

        self.assert_rejected(
            "The user is not permitted to close cash sessions.",
            user=self.accountant,
        )

    def test_inactive_user_closure_rejected(self):

        self.prepare_counts()

        type(self.cashier).objects.filter(
            pk=self.cashier.pk,
        ).update(is_active=False)

        self.assert_rejected(
            "The user is not permitted to close cash sessions.",
            user=self.cashier,
        )

    def test_balanced_cashier_closure_allowed(self):

        self.prepare_counts()

        self.assertEqual(
            self.close_directly(user=self.cashier),
            1,
        )

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "closed")
        self.assertFalse(self.session.has_discrepancy)

    def test_owner_discrepancy_approval_allowed(self):

        self.prepare_counts(discrepancy=True)

        self.assertEqual(
            self.close_directly(
                user=self.owner,
                has_discrepancy=True,
                reason="Verified cash difference",
            ),
            1,
        )

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "closed")
        self.assertTrue(self.session.has_discrepancy)

        self.assertEqual(
            self.session.discrepancy_approved_by_id,
            self.owner.pk,
        )

    def test_manager_discrepancy_approval_allowed(self):

        self.prepare_counts(discrepancy=True)

        self.assertEqual(
            self.close_directly(
                user=self.manager,
                has_discrepancy=True,
                reason="Verified cash difference",
            ),
            1,
        )

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "closed")
        self.assertTrue(self.session.has_discrepancy)

        self.assertEqual(
            self.session.discrepancy_approved_by_id,
            self.manager.pk,
        )

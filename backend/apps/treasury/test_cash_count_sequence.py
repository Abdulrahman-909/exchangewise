from datetime import timedelta
from unittest.mock import patch

from django.db import IntegrityError, transaction

from apps.treasury.models import (
    CashCount,
    CashRegisterAccount,
)

from .test_models import TreasuryFixtures


class CashCountSequenceTests(TreasuryFixtures):

    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        cls.usd_mapping = CashRegisterAccount.objects.create(
            register=cls.register,
            currency=cls.usd,
            account=cls.usd_cash,
        )

        second_cash = cls.cash.__class__.objects.create(
            code="TEST-SEQUENCE-SECOND-USD",
            name_en="Second Sequence Cash USD",
            name_fa="Second Sequence Cash USD",
            account_type="asset",
            currency=cls.usd,
            is_postable=True,
        )

        cls.second_mapping = CashRegisterAccount.objects.create(
            register=cls.second_register,
            currency=cls.usd,
            account=second_cash,
        )

    def assert_sequence_rejected(self, instance, message):

        before = CashCount.objects.count()

        with self.assertRaisesMessage(
            IntegrityError,
            message,
        ):
            with transaction.atomic():
                instance.save(force_insert=True)

        self.assertEqual(
            CashCount.objects.count(),
            before,
        )

    def test_closing_without_opening_rejected(self):

        instance = self.make_count(
            count_type="closing",
        )

        self.assert_sequence_rejected(
            instance,
            "An opening count is required before recording a closing count.",
        )

    def test_count_before_session_opening_rejected(self):

        instance = self.make_count()

        earlier = (
            self.session.opened_at
            - timedelta(seconds=1)
        )

        with patch(
            "django.utils.timezone.now",
            return_value=earlier,
        ):
            self.assert_sequence_rejected(
                instance,
                "Cash count cannot precede session opening.",
            )

    def test_closing_before_opening_timestamp_rejected(self):

        opening_time = (
            self.session.opened_at
            + timedelta(seconds=2)
        )

        opening = self.make_count()

        with patch(
            "django.utils.timezone.now",
            return_value=opening_time,
        ):
            opening.save(force_insert=True)

        closing = self.make_count(
            count_type="closing",
        )

        closing_time = (
            opening_time
            - timedelta(seconds=1)
        )

        with patch(
            "django.utils.timezone.now",
            return_value=closing_time,
        ):
            self.assert_sequence_rejected(
                closing,
                "Closing count cannot precede opening count.",
            )

    def test_other_currency_opening_does_not_satisfy_requirement(self):

        usd_mapping = self.usd_mapping

        self.make_count(
            register_account=usd_mapping,
        ).save(force_insert=True)

        closing = self.make_count(
            count_type="closing",
        )

        self.assert_sequence_rejected(
            closing,
            "An opening count is required before recording a closing count.",
        )

    def test_other_session_opening_does_not_satisfy_requirement(self):

        second_mapping = self.second_mapping

        self.make_count(
            session=self.second_session,
            register_account=second_mapping,
        ).save(force_insert=True)

        closing = self.make_count(
            count_type="closing",
        )

        self.assert_sequence_rejected(
            closing,
            "An opening count is required before recording a closing count.",
        )

    def test_equal_opening_and_closing_timestamps_allowed(self):

        count_time = self.session.opened_at

        opening = self.make_count()

        closing = self.make_count(
            count_type="closing",
        )

        with patch(
            "django.utils.timezone.now",
            return_value=count_time,
        ):
            opening.save(force_insert=True)
            closing.save(force_insert=True)

        self.assertIsNotNone(opening.pk)
        self.assertIsNotNone(closing.pk)

        opening.refresh_from_db()
        closing.refresh_from_db()

        self.assertEqual(
            opening.counted_at,
            closing.counted_at,
        )

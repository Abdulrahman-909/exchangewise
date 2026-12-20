from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.partners.models import Partner
from apps.remittances.models import RemittanceSequence

from apps.remittances.services.numbering import (
    next_remittance_number,
)

from apps.remittances.services.exceptions import (
    RemittanceValidationError,
    RemittanceNotFoundError,
)


class NumberingTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = get_user_model().objects.create_user(
            username="numbering_test_owner",
            password="TestPassword123!",
            role="owner",
        )

        cls.kabul = Partner.objects.create(
            code="KBLTEST",
            name="Kabul Test Exchange",
            province="Kabul",
            created_by=cls.owner,
        )

        cls.herat = Partner.objects.create(
            code="HRTTEST",
            name="Herat Test Exchange",
            province="Herat",
            created_by=cls.owner,
        )

    def allocate(self, partner=None, direction="outgoing"):

        partner = partner or self.kabul

        with transaction.atomic():

            return next_remittance_number(
                partner_id=partner.pk,
                direction=direction,
            )

    def test_first_number(self):

        self.assertEqual(self.allocate(), 1)

    def test_continuous_numbering(self):

        self.assertEqual(self.allocate(), 1)
        self.assertEqual(self.allocate(), 2)
        self.assertEqual(self.allocate(), 3)

    def test_independent_partner_sequences(self):

        self.assertEqual(self.allocate(self.kabul), 1)
        self.assertEqual(self.allocate(self.kabul), 2)
        self.assertEqual(self.allocate(self.herat), 1)

    def test_independent_direction_sequences(self):

        self.assertEqual(
            self.allocate(direction="outgoing"), 1
        )

        self.assertEqual(
            self.allocate(direction="outgoing"), 2
        )

        self.assertEqual(
            self.allocate(direction="incoming"), 1
        )

    def test_number_allocation_rollback(self):

        self.assertEqual(self.allocate(), 1)

        with transaction.atomic():

            number = self.allocate()

            self.assertEqual(number, 2)

            transaction.set_rollback(True)

        self.assertEqual(self.allocate(), 2)

    def test_invalid_direction(self):

        with self.assertRaises(RemittanceValidationError):

            self.allocate(direction="invalid")

    def test_invalid_partner_id(self):

        with self.assertRaises(RemittanceValidationError):

            next_remittance_number(
                partner_id=0,
                direction="outgoing",
            )

    def test_missing_partner(self):

        with self.assertRaises(RemittanceNotFoundError):

            next_remittance_number(
                partner_id=999999999,
                direction="outgoing",
            )

    def test_sequence_reset_rejected(self):

        self.allocate()
        self.allocate()

        with self.assertRaisesMessage(
            IntegrityError,
            "Invalid remittance sequence increment.",
        ):
            with transaction.atomic():

                RemittanceSequence.objects.filter(
                    partner=self.kabul,
                    direction="outgoing",
                ).update(last_number=0)

    def test_sequence_skip_rejected(self):

        self.allocate()

        with self.assertRaisesMessage(
            IntegrityError,
            "Invalid remittance sequence increment.",
        ):
            with transaction.atomic():

                RemittanceSequence.objects.filter(
                    partner=self.kabul,
                    direction="outgoing",
                ).update(last_number=100)

    def test_sequence_deletion_rejected(self):

        self.allocate()

        with self.assertRaisesMessage(
            IntegrityError,
            "Remittance sequences cannot be deleted.",
        ):
            with transaction.atomic():

                RemittanceSequence.objects.filter(
                    partner=self.kabul,
                    direction="outgoing",
                ).delete()

    def test_sequence_identity_protected(self):

        self.allocate()

        with self.assertRaisesMessage(
            IntegrityError,
            "Sequence identity cannot be modified.",
        ):
            with transaction.atomic():

                RemittanceSequence.objects.filter(
                    partner=self.kabul,
                    direction="outgoing",
                ).update(partner=self.herat)

    def test_invalid_initial_sequence_rejected(self):

        with self.assertRaisesMessage(
            IntegrityError,
            "New sequences must start at zero.",
        ):
            with transaction.atomic():

                RemittanceSequence.objects.create(
                    partner=self.kabul,
                    direction="outgoing",
                    last_number=100,
                )

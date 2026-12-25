from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from apps.currencies.models import Currency
from apps.system_settings.models import SystemSettings


User = get_user_model()


class SystemSettingsModelTests(TestCase):

    def test_default_configuration(self):

        configuration = SystemSettings.objects.create()

        self.assertEqual(configuration.pk, 1)

        self.assertEqual(
            configuration.office_name,
            "ExchangeWise",
        )

        self.assertEqual(configuration.revision, 0)

        self.assertIsNone(configuration.default_currency)

        self.assertIsNone(configuration.updated_by)

        self.assertIsNotNone(configuration.created_at)

        self.assertIsNotNone(configuration.updated_at)


    def test_optional_fields_default_to_empty_strings(self):

        configuration = SystemSettings()

        for field in (
            "office_name_fa",
            "address",
            "phone_number",
            "email",
            "receipt_footer",
        ):

            with self.subTest(field=field):

                self.assertEqual(
                    getattr(configuration, field),
                    "",
                )


    def test_configuration_string_representation(self):

        configuration = SystemSettings(
            office_name="Test Exchange Office",
        )

        self.assertEqual(
            str(configuration),
            "Test Exchange Office",
        )


    def test_office_name_is_trimmed(self):

        configuration = SystemSettings(
            office_name="  Test Exchange Office  ",
        )

        configuration.full_clean()

        self.assertEqual(
            configuration.office_name,
            "Test Exchange Office",
        )


    def test_empty_office_name_is_rejected(self):

        configuration = SystemSettings(
            office_name="",
        )

        with self.assertRaises(ValidationError):

            configuration.full_clean()


    def test_whitespace_only_office_name_is_rejected(self):

        configuration = SystemSettings(
            office_name="   ",
        )

        with self.assertRaises(ValidationError):

            configuration.full_clean()


    def test_office_name_maximum_length(self):

        configuration = SystemSettings(
            office_name="A" * 151,
        )

        with self.assertRaises(ValidationError):

            configuration.full_clean()


    def test_address_maximum_length(self):

        configuration = SystemSettings(
            address="A" * 501,
        )

        with self.assertRaises(ValidationError):

            configuration.full_clean()


    def test_receipt_footer_maximum_length(self):

        configuration = SystemSettings(
            receipt_footer="A" * 501,
        )

        with self.assertRaises(ValidationError):

            configuration.full_clean()


    def test_invalid_email_is_rejected(self):

        configuration = SystemSettings(
            email="invalid-email",
        )

        with self.assertRaises(ValidationError):

            configuration.full_clean()


    def test_valid_contact_details(self):

        configuration = SystemSettings(
            office_name="Test Exchange Office",
            address="Kabul, Afghanistan",
            phone_number="+93 700 000 000",
            email="office@example.com",
            receipt_footer="Thank you for your business.",
        )

        configuration.full_clean()

        configuration.save()

        configuration.refresh_from_db()

        self.assertEqual(
            configuration.email,
            "office@example.com",
        )

        self.assertEqual(
            configuration.address,
            "Kabul, Afghanistan",
        )


    def test_invalid_singleton_id_model_validation(self):

        configuration = SystemSettings(
            id=2,
        )

        with self.assertRaises(ValidationError):

            configuration.full_clean()


    def test_invalid_singleton_id_database_constraint(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                SystemSettings.objects.create(
                    id=2,
                )

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_duplicate_configuration_is_rejected(self):

        SystemSettings.objects.create()

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                SystemSettings.objects.create()

        self.assertEqual(
            SystemSettings.objects.count(),
            1,
        )


    def test_negative_revision_is_rejected(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                SystemSettings.objects.create(
                    revision=-1,
                )


    def test_currency_can_be_assigned(self):

        currency = Currency.objects.create(
            code="XTS",
            name_en="Test Currency",
            name_fa="Test Currency",
        )

        configuration = SystemSettings.objects.create(
            default_currency=currency,
        )

        configuration.refresh_from_db()

        self.assertEqual(
            configuration.default_currency_id,
            currency.pk,
        )


    def test_selected_currency_is_protected_from_deletion(self):

        currency = Currency.objects.create(
            code="XTS",
            name_en="Test Currency",
            name_fa="Test Currency",
        )

        SystemSettings.objects.create(
            default_currency=currency,
        )

        with self.assertRaises(ProtectedError):

            currency.delete()


    def test_updated_by_user_is_recorded(self):

        owner = User.objects.create_user(
            username="settings-test-owner",
            role=User.Role.OWNER,
        )

        configuration = SystemSettings.objects.create(
            updated_by=owner,
        )

        configuration.refresh_from_db()

        self.assertEqual(
            configuration.updated_by_id,
            owner.pk,
        )


    def test_updated_by_user_is_protected_from_deletion(self):

        owner = User.objects.create_user(
            username="settings-test-owner",
            role=User.Role.OWNER,
        )

        SystemSettings.objects.create(
            updated_by=owner,
        )

        with self.assertRaises(ProtectedError):

            owner.delete()


    def test_existing_configuration_can_be_updated(self):

        configuration = SystemSettings.objects.create()

        configuration.office_name = "Updated Exchange Office"

        configuration.revision = 1

        configuration.full_clean()

        configuration.save()

        configuration.refresh_from_db()

        self.assertEqual(
            configuration.office_name,
            "Updated Exchange Office",
        )

        self.assertEqual(configuration.revision, 1)

        self.assertEqual(
            SystemSettings.objects.count(),
            1,
        )

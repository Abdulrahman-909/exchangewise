from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import close_old_connections, connections
from django.test import TestCase, TransactionTestCase

from apps.currencies.models import Currency

from apps.system_settings.models import SystemSettings

from apps.system_settings.services import (
    MAX_REVISION,
    SettingsConflictError,
    get_system_settings,
    update_system_settings,
)


User = get_user_model()


class SystemSettingsServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="settings-owner",
            role=User.Role.OWNER,
        )

        cls.currency = Currency.objects.create(
            code="XTS",
            name_en="Test Currency",
            name_fa="Test Currency",
            is_active=True,
        )

        cls.inactive_currency = Currency.objects.create(
            code="XUA",
            name_en="Inactive Currency",
            name_fa="Inactive Currency",
            is_active=False,
        )


    def update(
        self,
        changes,
        revision=0,
        actor_id=None,
    ):

        return update_system_settings(
            actor_id=(
                self.owner.pk
                if actor_id is None
                else actor_id
            ),
            expected_revision=revision,
            changes=changes,
        )


    def test_fresh_installation_returns_default_settings(self):

        configuration = get_system_settings()

        self.assertEqual(
            configuration.office_name,
            "ExchangeWise",
        )

        self.assertEqual(configuration.revision, 0)

        self.assertIsNone(configuration.default_currency)

        self.assertIsNone(configuration.updated_by)


    def test_read_does_not_initialize_database_record(self):

        get_system_settings()

        get_system_settings()

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_owner_can_initialize_configuration(self):

        configuration = self.update({
            "office_name": "Test Exchange Office",
        })

        self.assertEqual(
            configuration.office_name,
            "Test Exchange Office",
        )

        self.assertEqual(configuration.revision, 1)

        self.assertEqual(
            configuration.updated_by_id,
            self.owner.pk,
        )

        self.assertEqual(
            SystemSettings.objects.count(),
            1,
        )


    def test_first_save_of_default_values_initializes_revision(self):

        configuration = self.update({
            "office_name": "ExchangeWise",
        })

        self.assertEqual(configuration.revision, 1)

        self.assertEqual(
            configuration.updated_by_id,
            self.owner.pk,
        )


    def test_reads_persisted_configuration(self):

        self.update({
            "office_name": "Registered Office",
        })

        configuration = get_system_settings()

        self.assertEqual(
            configuration.office_name,
            "Registered Office",
        )

        self.assertEqual(configuration.revision, 1)


    def test_updates_existing_configuration(self):

        self.update({
            "office_name": "Original Office",
        })

        configuration = self.update(
            {
                "office_name": "Updated Office",
            },
            revision=1,
        )

        self.assertEqual(
            configuration.office_name,
            "Updated Office",
        )

        self.assertEqual(configuration.revision, 2)

        self.assertEqual(
            SystemSettings.objects.count(),
            1,
        )


    def test_partial_update_preserves_other_fields(self):

        self.update({
            "office_name": "Test Office",
            "address": "Kabul",
        })

        configuration = self.update(
            {
                "email": "office@example.com",
            },
            revision=1,
        )

        self.assertEqual(
            configuration.office_name,
            "Test Office",
        )

        self.assertEqual(
            configuration.address,
            "Kabul",
        )

        self.assertEqual(
            configuration.email,
            "office@example.com",
        )


    def test_normalizes_text_fields(self):

        configuration = self.update({
            "office_name": "  Test Office  ",
            "address": "  Kabul  ",
            "phone_number": "  +93 700 000 000  ",
            "email": "  office@example.com  ",
            "receipt_footer": "  Thank you.  ",
        })

        self.assertEqual(
            configuration.office_name,
            "Test Office",
        )

        self.assertEqual(configuration.address, "Kabul")

        self.assertEqual(
            configuration.phone_number,
            "+93 700 000 000",
        )

        self.assertEqual(
            configuration.email,
            "office@example.com",
        )

        self.assertEqual(
            configuration.receipt_footer,
            "Thank you.",
        )


    def test_preserves_unicode_text(self):

        name = "\u0635\u0631\u0627\u0641\u06cc"

        configuration = self.update({
            "office_name_fa": name,
        })

        configuration.refresh_from_db()

        self.assertEqual(
            configuration.office_name_fa,
            name,
        )


    def test_nonowners_cannot_update_configuration(self):

        for role in (
            User.Role.MANAGER,
            User.Role.ACCOUNTANT,
            User.Role.CASHIER,
            User.Role.VIEWER,
        ):

            with self.subTest(role=role):

                actor = User.objects.create_user(
                    username=f"settings-{role}",
                    role=role,
                )

                with self.assertRaises(PermissionDenied):

                    self.update(
                        {"office_name": "Unauthorized"},
                        actor_id=actor.pk,
                    )

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_inactive_owner_cannot_update_configuration(self):

        User.objects.filter(
            pk=self.owner.pk,
        ).update(
            is_active=False,
        )

        with self.assertRaises(PermissionDenied):

            self.update({
                "office_name": "Unauthorized",
            })


    def test_demoted_owner_loses_update_permission(self):

        User.objects.filter(
            pk=self.owner.pk,
        ).update(
            role=User.Role.VIEWER,
        )

        with self.assertRaises(PermissionDenied):

            self.update({
                "office_name": "Unauthorized",
            })


    def test_missing_actor_is_rejected(self):

        with self.assertRaises(PermissionDenied):

            self.update(
                {"office_name": "Unauthorized"},
                actor_id=0,
            )


    def test_staff_flag_does_not_bypass_owner_permission(self):

        actor = User.objects.create_user(
            username="settings-staff",
            role=User.Role.VIEWER,
            is_staff=True,
            is_superuser=True,
        )

        with self.assertRaises(PermissionDenied):

            self.update(
                {"office_name": "Unauthorized"},
                actor_id=actor.pk,
            )


    def test_stale_revision_is_rejected(self):

        self.update({
            "office_name": "First Update",
        })

        with self.assertRaises(SettingsConflictError) as error:

            self.update(
                {"office_name": "Stale Update"},
                revision=0,
            )

        self.assertEqual(
            error.exception.current_revision,
            1,
        )

        configuration = get_system_settings()

        self.assertEqual(
            configuration.office_name,
            "First Update",
        )

        self.assertEqual(configuration.revision, 1)


    def test_future_revision_is_rejected(self):

        with self.assertRaises(SettingsConflictError):

            self.update(
                {"office_name": "Future Update"},
                revision=10,
            )

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_invalid_revision_values_are_rejected(self):

        for revision in (
            -1,
            None,
            True,
            "0",
            1.5,
            MAX_REVISION + 1,
        ):

            with self.subTest(revision=revision):

                with self.assertRaises(ValidationError):

                    self.update(
                        {"office_name": "Test Office"},
                        revision=revision,
                    )

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_identical_update_preserves_revision_and_timestamp(self):

        original = self.update({
            "office_name": "Test Office",
        })

        updated = self.update(
            {
                "office_name": "  Test Office  ",
            },
            revision=1,
        )

        self.assertEqual(
            updated.revision,
            original.revision,
        )

        self.assertEqual(
            updated.updated_at,
            original.updated_at,
        )

        self.assertEqual(
            updated.updated_by_id,
            original.updated_by_id,
        )


    def test_revision_overflow_is_rejected(self):

        SystemSettings.objects.create(
            revision=MAX_REVISION,
        )

        with self.assertRaises(ValidationError):

            self.update(
                {"office_name": "Another Office"},
                revision=MAX_REVISION,
            )

        self.assertEqual(
            get_system_settings().revision,
            MAX_REVISION,
        )


    def test_unknown_fields_are_rejected(self):

        for field in (
            "id",
            "revision",
            "updated_by",
            "updated_at",
            "created_at",
            "financial_balance",
        ):

            with self.subTest(field=field):

                with self.assertRaises(ValidationError):

                    self.update({
                        field: 5,
                    })

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_empty_changes_are_rejected(self):

        with self.assertRaises(ValidationError):

            self.update({})


    def test_invalid_changes_object_is_rejected(self):

        for changes in (
            None,
            [],
            "invalid",
        ):

            with self.subTest(changes=changes):

                with self.assertRaises(ValidationError):

                    self.update(changes)


    def test_invalid_text_values_are_rejected(self):

        for value in (
            None,
            123,
            True,
            [],
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValidationError):

                    self.update({
                        "office_name": value,
                    })


    def test_invalid_email_rolls_back_initialization(self):

        with self.assertRaises(ValidationError):

            self.update({
                "office_name": "Test Office",
                "email": "invalid-email",
            })

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_invalid_update_rolls_back_all_changed_fields(self):

        self.update({
            "office_name": "Original Office",
            "address": "Original Address",
        })

        with self.assertRaises(ValidationError):

            self.update(
                {
                    "office_name": "Changed Office",
                    "address": "Changed Address",
                    "email": "invalid",
                },
                revision=1,
            )

        configuration = get_system_settings()

        self.assertEqual(
            configuration.office_name,
            "Original Office",
        )

        self.assertEqual(
            configuration.address,
            "Original Address",
        )

        self.assertEqual(configuration.revision, 1)


    def test_active_currency_can_be_selected(self):

        configuration = self.update({
            "default_currency_id": self.currency.pk,
        })

        self.assertEqual(
            configuration.default_currency_id,
            self.currency.pk,
        )

        self.assertEqual(configuration.revision, 1)


    def test_inactive_currency_cannot_be_newly_selected(self):

        with self.assertRaises(ValidationError):

            self.update({
                "default_currency_id": (
                    self.inactive_currency.pk
                ),
            })

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_nonexistent_currency_is_rejected(self):

        with self.assertRaises(ValidationError):

            self.update({
                "default_currency_id": MAX_REVISION,
            })


    def test_invalid_currency_identifiers_are_rejected(self):

        for currency_id in (
            0,
            -1,
            True,
            "1",
            1.5,
        ):

            with self.subTest(currency_id=currency_id):

                with self.assertRaises(ValidationError):

                    self.update({
                        "default_currency_id": currency_id,
                    })


    def test_default_currency_can_be_cleared(self):

        self.update({
            "default_currency_id": self.currency.pk,
        })

        configuration = self.update(
            {
                "default_currency_id": None,
            },
            revision=1,
        )

        self.assertIsNone(
            configuration.default_currency,
        )

        self.assertEqual(configuration.revision, 2)


    def test_other_fields_can_change_if_currency_becomes_inactive(self):

        self.update({
            "default_currency_id": self.currency.pk,
        })

        Currency.objects.filter(
            pk=self.currency.pk,
        ).update(
            is_active=False,
        )

        configuration = self.update(
            {
                "office_name": "Updated Office",
            },
            revision=1,
        )

        self.assertEqual(
            configuration.default_currency_id,
            self.currency.pk,
        )

        self.assertEqual(configuration.revision, 2)


    def test_last_modifier_reflects_the_actual_owner(self):

        self.update({
            "office_name": "First Office",
        })

        second_owner = User.objects.create_user(
            username="second-settings-owner",
            role=User.Role.OWNER,
        )

        configuration = self.update(
            {
                "office_name": "Second Office",
            },
            revision=1,
            actor_id=second_owner.pk,
        )

        self.assertEqual(
            configuration.updated_by_id,
            second_owner.pk,
        )

        self.assertEqual(configuration.revision, 2)


class SystemSettingsConcurrencyTests(TransactionTestCase):

    def setUp(self):

        self.owner_one = User.objects.create_user(
            username="concurrent-owner-one",
            role=User.Role.OWNER,
        )

        self.owner_two = User.objects.create_user(
            username="concurrent-owner-two",
            role=User.Role.OWNER,
        )


    def concurrent_updates(self, revision):

        barrier = Barrier(2)

        def worker(actor_id, office_name):

            close_old_connections()

            try:

                barrier.wait(timeout=15)

                try:

                    configuration = update_system_settings(
                        actor_id=actor_id,
                        expected_revision=revision,
                        changes={
                            "office_name": office_name,
                        },
                    )

                    return (
                        "success",
                        configuration.revision,
                    )

                except SettingsConflictError as error:

                    return (
                        "conflict",
                        error.current_revision,
                    )

            finally:

                connections.close_all()


        with ThreadPoolExecutor(max_workers=2) as executor:

            first = executor.submit(
                worker,
                self.owner_one.pk,
                "Office One",
            )

            second = executor.submit(
                worker,
                self.owner_two.pk,
                "Office Two",
            )

            results = [
                first.result(timeout=30),
                second.result(timeout=30),
            ]

        return results


    def test_concurrent_initialization_creates_one_record(self):

        results = self.concurrent_updates(
            revision=0,
        )

        self.assertCountEqual(
            results,
            [
                ("success", 1),
                ("conflict", 1),
            ],
        )

        self.assertEqual(
            SystemSettings.objects.count(),
            1,
        )

        self.assertEqual(
            get_system_settings().revision,
            1,
        )


    def test_concurrent_updates_reject_stale_revision(self):

        SystemSettings.objects.create(
            revision=1,
        )

        results = self.concurrent_updates(
            revision=1,
        )

        self.assertCountEqual(
            results,
            [
                ("success", 2),
                ("conflict", 2),
            ],
        )

        self.assertEqual(
            SystemSettings.objects.count(),
            1,
        )

        configuration = get_system_settings()

        self.assertEqual(configuration.revision, 2)

        self.assertIn(
            configuration.office_name,
            ("Office One", "Office Two"),
        )

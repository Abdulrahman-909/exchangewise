from unittest.mock import patch

from django.contrib.auth import get_user_model

from django.db import DatabaseError, OperationalError

from django.urls import reverse

from rest_framework.test import APITestCase, APIClient

from apps.currencies.models import Currency

from apps.system_settings.models import SystemSettings

from apps.system_settings.services import MAX_REVISION


User = get_user_model()


class SystemSettingsAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="settings-api-owner",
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


    def setUp(self):

        self.url = reverse(
            "system_settings:configuration",
        )

        self.client.force_authenticate(
            user=self.owner,
        )


    def update(self, **changes):

        payload = {
            "expected_revision": "0",
            **changes,
        }

        return self.client.patch(
            self.url,
            payload,
            format="json",
        )


    def test_owner_can_read_default_configuration(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertFalse(response.data["initialized"])

        self.assertEqual(
            response.data["office_name"],
            "ExchangeWise",
        )

        self.assertEqual(
            response.data["revision"],
            "0",
        )

        self.assertIsNone(
            response.data["default_currency_id"],
        )


    def test_reading_defaults_does_not_create_database_records(self):

        self.client.get(self.url)

        self.client.get(self.url)

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_configuration_response_is_not_cacheable(self):

        response = self.client.get(self.url)

        self.assertIn(
            "no-store",
            response["Cache-Control"],
        )

        self.assertIn(
            "private",
            response["Cache-Control"],
        )


    def test_unauthenticated_read_is_denied(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(self.url)

        self.assertIn(
            response.status_code,
            (401, 403),
        )


    def test_unauthenticated_update_is_denied(self):

        self.client.force_authenticate(user=None)

        response = self.update(
            office_name="Unauthorized",
        )

        self.assertIn(
            response.status_code,
            (401, 403),
        )

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_nonowners_cannot_read_or_update_settings(self):

        for role in (
            User.Role.MANAGER,
            User.Role.ACCOUNTANT,
            User.Role.CASHIER,
            User.Role.VIEWER,
        ):

            with self.subTest(role=role):

                actor = User.objects.create_user(
                    username=f"settings-api-{role}",
                    role=role,
                )

                self.client.force_authenticate(user=actor)

                self.assertEqual(
                    self.client.get(self.url).status_code,
                    403,
                )

                self.assertEqual(
                    self.update(
                        office_name="Unauthorized",
                    ).status_code,
                    403,
                )

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_inactive_owner_is_denied(self):

        owner = User.objects.create_user(
            username="inactive-settings-owner",
            role=User.Role.OWNER,
            is_active=False,
        )

        self.client.force_authenticate(user=owner)

        self.assertEqual(
            self.client.get(self.url).status_code,
            403,
        )

        self.assertEqual(
            self.update(
                office_name="Unauthorized",
            ).status_code,
            403,
        )


    def test_owner_can_initialize_settings(self):

        response = self.update(
            office_name="Test Exchange Office",
            address="Kabul",
            phone_number="+93 700 000 000",
            email="office@example.com",
            receipt_footer="Thank you.",
            default_currency_id=self.currency.pk,
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(response.data["initialized"])

        self.assertEqual(response.data["revision"], "1")

        self.assertEqual(
            response.data["updated_by_id"],
            self.owner.pk,
        )

        self.assertEqual(
            response.data["updated_by_username"],
            self.owner.username,
        )

        self.assertEqual(
            response.data["default_currency_code"],
            "XTS",
        )

        self.assertTrue(
            response.data["default_currency_is_active"],
        )

        self.assertIsNotNone(response.data["created_at"])

        self.assertIsNotNone(response.data["updated_at"])

        self.assertEqual(
            SystemSettings.objects.count(),
            1,
        )


    def test_saved_configuration_can_be_retrieved(self):

        self.update(
            office_name="Saved Office",
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.data["office_name"],
            "Saved Office",
        )

        self.assertEqual(response.data["revision"], "1")


    def test_partial_update_preserves_existing_settings(self):

        self.update(
            office_name="Original Office",
            address="Kabul",
        )

        response = self.update(
            expected_revision="1",
            email="office@example.com",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["office_name"],
            "Original Office",
        )

        self.assertEqual(response.data["address"], "Kabul")

        self.assertEqual(response.data["revision"], "2")


    def test_text_fields_are_normalized(self):

        response = self.update(
            office_name="  Test Office  ",
            address="  Kabul  ",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["office_name"],
            "Test Office",
        )

        self.assertEqual(response.data["address"], "Kabul")


    def test_dari_business_name_is_preserved(self):

        name = "\u0635\u0631\u0627\u0641\u06cc"

        response = self.update(
            office_name_fa=name,
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["office_name_fa"],
            name,
        )


    def test_identical_update_preserves_revision(self):

        original = self.update(
            office_name="Test Office",
        )

        response = self.update(
            expected_revision="1",
            office_name="Test Office",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["revision"], "1")

        self.assertEqual(
            response.data["updated_at"],
            original.data["updated_at"],
        )


    def test_stale_revision_returns_conflict(self):

        self.update(
            office_name="First Update",
        )

        response = self.update(
            office_name="Stale Update",
        )

        self.assertEqual(response.status_code, 409)

        self.assertEqual(
            response.data["code"],
            "settings_conflict",
        )

        self.assertEqual(
            response.data["current_revision"],
            "1",
        )

        self.assertEqual(
            SystemSettings.objects.get().office_name,
            "First Update",
        )


    def test_large_revisions_are_serialized_without_precision_loss(self):

        revision = 9007199254740993

        SystemSettings.objects.create(
            revision=revision,
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.data["revision"],
            str(revision),
        )

        response = self.update(
            expected_revision=str(revision),
            office_name="Updated Office",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["revision"],
            str(revision + 1),
        )


    def test_missing_revision_is_rejected(self):

        response = self.client.patch(
            self.url,
            {"office_name": "Test Office"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn(
            "expected_revision",
            response.data,
        )


    def test_invalid_revision_formats_are_rejected(self):

        for revision in (
            None,
            True,
            0,
            1.5,
            "",
            "-1",
            "01",
            "1.0",
            "1e2",
            " 0",
            str(MAX_REVISION + 1),
        ):

            with self.subTest(revision=revision):

                response = self.update(
                    expected_revision=revision,
                    office_name="Test Office",
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_empty_update_is_rejected(self):

        response = self.update()

        self.assertEqual(response.status_code, 400)


    def test_unsupported_fields_are_rejected(self):

        for field in (
            "id",
            "revision",
            "updated_by_id",
            "updated_by_username",
            "created_at",
            "updated_at",
            "initialized",
            "financial_balance",
        ):

            with self.subTest(field=field):

                response = self.update(
                    **{field: 1},
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_nontext_values_are_rejected(self):

        for value in (
            None,
            123,
            True,
            [],
            {},
        ):

            with self.subTest(value=value):

                response = self.update(
                    office_name=value,
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_invalid_office_names_are_rejected(self):

        for name in (
            "",
            "   ",
            "A" * 151,
        ):

            with self.subTest(name=name):

                response = self.update(
                    office_name=name,
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_invalid_email_rolls_back_update(self):

        self.update(
            office_name="Original Office",
        )

        response = self.update(
            expected_revision="1",
            office_name="Modified Office",
            email="invalid-email",
        )

        self.assertEqual(response.status_code, 400)

        configuration = SystemSettings.objects.get()

        self.assertEqual(
            configuration.office_name,
            "Original Office",
        )

        self.assertEqual(configuration.revision, 1)


    def test_inactive_currency_is_rejected(self):

        response = self.update(
            default_currency_id=self.inactive_currency.pk,
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_nonexistent_currency_is_rejected(self):

        response = self.update(
            default_currency_id=MAX_REVISION,
        )

        self.assertEqual(response.status_code, 400)


    def test_invalid_currency_value_types_are_rejected(self):

        for value in (
            True,
            "1",
            1.0,
            -1,
            0,
            {},
        ):

            with self.subTest(value=value):

                response = self.update(
                    default_currency_id=value,
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_default_currency_can_be_cleared(self):

        self.update(
            default_currency_id=self.currency.pk,
        )

        response = self.update(
            expected_revision="1",
            default_currency_id=None,
        )

        self.assertEqual(response.status_code, 200)

        self.assertIsNone(
            response.data["default_currency_id"],
        )

        self.assertIsNone(
            response.data["default_currency_code"],
        )

        self.assertIsNone(
            response.data["default_currency_is_active"],
        )


    def test_inactive_existing_currency_is_reported(self):

        self.update(
            default_currency_id=self.currency.pk,
        )

        Currency.objects.filter(
            pk=self.currency.pk,
        ).update(is_active=False)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            response.data["default_currency_is_active"],
        )


    def test_nonobject_json_is_rejected(self):

        response = self.client.patch(
            self.url,
            ["invalid"],
            format="json",
        )

        self.assertEqual(response.status_code, 400)


    def test_malformed_json_is_rejected(self):

        response = self.client.patch(
            self.url,
            '{"office_name":',
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)


    def test_nonjson_updates_are_rejected(self):

        response = self.client.patch(
            self.url,
            {
                "expected_revision": "0",
                "office_name": "Test Office",
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 415)


    def test_unsupported_http_methods_are_rejected(self):

        self.assertEqual(
            self.client.post(
                self.url,
                {},
                format="json",
            ).status_code,
            405,
        )

        self.assertEqual(
            self.client.delete(self.url).status_code,
            405,
        )

        self.assertEqual(
            self.client.put(
                self.url,
                {},
                format="json",
            ).status_code,
            405,
        )


    def test_database_error_response_hides_private_information(self):

        with patch(
            "apps.system_settings.views.get_system_settings",
            side_effect=DatabaseError(
                "PRIVATE DATABASE INFORMATION",
            ),
        ):

            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 500)

        self.assertNotIn(
            "PRIVATE DATABASE INFORMATION",
            response.content.decode(),
        )


    def test_temporary_database_conflict_returns_503(self):

        class TemporaryConflict(Exception):

            sqlstate = "40P01"

        error = OperationalError(
            "PRIVATE DATABASE INFORMATION",
        )

        error.__cause__ = TemporaryConflict()

        with patch(
            "apps.system_settings.views.update_system_settings",
            side_effect=error,
        ):

            response = self.update(
                office_name="Test Office",
            )

        self.assertEqual(response.status_code, 503)

        self.assertNotIn(
            "PRIVATE DATABASE INFORMATION",
            response.content.decode(),
        )


    def test_authenticated_update_requires_csrf_token(self):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        client.force_login(self.owner)

        response = client.patch(
            self.url,
            {
                "expected_revision": "0",
                "office_name": "Test Office",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(
            SystemSettings.objects.count(),
            0,
        )


    def test_authenticated_update_with_csrf_token_succeeds(self):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        client.force_login(self.owner)

        csrf_response = client.get(
            reverse("accounts:csrf"),
        )

        self.assertEqual(
            csrf_response.status_code,
            200,
        )

        csrf_token = csrf_response.data["csrfToken"]

        response = client.patch(
            self.url,
            {
                "expected_revision": "0",
                "office_name": "CSRF Protected Office",
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            SystemSettings.objects.get().office_name,
            "CSRF Protected Office",
        )

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import DatabaseError
from django.urls import reverse

from rest_framework.test import APITestCase, APIClient


User = get_user_model()


class ManagedUserAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="api_owner",
            password="OwnerSecurity123!",
            role=User.Role.OWNER,
        )

        cls.manager = User.objects.create_user(
            username="api_manager",
            role=User.Role.MANAGER,
        )

        cls.accountant = User.objects.create_user(
            username="api_accountant",
            role=User.Role.ACCOUNTANT,
        )

        cls.cashier = User.objects.create_user(
            username="api_cashier",
            password="RiverMountain!7392",
            first_name="Ahmad",
            last_name="Rahimi",
            email="ahmad@example.com",
            phone_number="0700123456",
            role=User.Role.CASHIER,
        )

        cls.viewer = User.objects.create_user(
            username="api_viewer",
            role=User.Role.VIEWER,
        )

        cls.inactive = User.objects.create_user(
            username="api_inactive",
            role=User.Role.CASHIER,
            is_active=False,
        )

        cls.administrator = User.objects.create_superuser(
            username="api_admin",
            password="AdminSecurity123!",
            role=User.Role.OWNER,
        )


    def setUp(self):

        cache.clear()

        self.addCleanup(cache.clear)

        self.client.force_authenticate(
            user=self.owner,
        )

        self.list_url = reverse(
            "accounts:user-list-create",
        )

        self.detail_url = reverse(
            "accounts:user-detail",
            args=[self.cashier.pk],
        )

        self.role_url = reverse(
            "accounts:user-role",
            args=[self.cashier.pk],
        )

        self.status_url = reverse(
            "accounts:user-status",
            args=[self.cashier.pk],
        )


    def registration_payload(self, **changes):

        payload = {
            "username": "new_api_user",
            "password": "OceanForest!8642",
            "role": User.Role.ACCOUNTANT,
            "first_name": "Ali",
            "last_name": "Ahmadi",
            "email": "ali@example.com",
            "phone_number": "0790123456",
        }

        payload.update(changes)

        return payload


    def test_owner_can_list_users(self):

        response = self.client.get(
            self.list_url,
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.data["count"],
            User.objects.count(),
        )

        self.assertIn("results", response.data)

        self.assertIn("next", response.data)

        self.assertIn("previous", response.data)


    def test_users_are_ordered_by_username(self):

        response = self.client.get(
            self.list_url,
        )

        usernames = [
            user["username"]

            for user in response.data["results"]
        ]

        self.assertEqual(
            usernames,
            sorted(usernames),
        )


    def test_user_list_supports_pagination(self):

        first = self.client.get(
            self.list_url,
            {
                "page": 1,
                "page_size": 2,
            },
        )

        second = self.client.get(
            self.list_url,
            {
                "page": 2,
                "page_size": 2,
            },
        )

        self.assertEqual(first.status_code, 200)

        self.assertEqual(second.status_code, 200)

        self.assertEqual(
            len(first.data["results"]),
            2,
        )

        self.assertIsNotNone(
            first.data["next"],
        )

        first_ids = {
            row["id"]
            for row in first.data["results"]
        }

        second_ids = {
            row["id"]
            for row in second.data["results"]
        }

        self.assertFalse(
            first_ids & second_ids,
        )


    def test_user_search_supports_profile_fields(self):

        for search in (
            "api_cashier",
            "AHMAD",
            "Rahimi",
            "ahmad@example.com",
            "0700123456",
        ):

            with self.subTest(search=search):

                response = self.client.get(
                    self.list_url,
                    {"search": search},
                )

                self.assertEqual(
                    response.status_code,
                    200,
                )

                self.assertEqual(
                    response.data["count"],
                    1,
                )

                self.assertEqual(
                    response.data["results"][0]["id"],
                    self.cashier.pk,
                )


    def test_user_list_supports_role_filter(self):

        response = self.client.get(
            self.list_url,
            {"role": "cashier"},
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.data["count"],
            2,
        )


    def test_user_list_supports_inactive_filter(self):

        response = self.client.get(
            self.list_url,
            {"is_active": "false"},
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

        self.assertEqual(
            response.data["results"][0]["id"],
            self.inactive.pk,
        )


    def test_user_list_combines_filters(self):

        response = self.client.get(
            self.list_url,
            {
                "role": "cashier",
                "is_active": "true",
                "search": "Ahmad",
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )


    def test_unknown_query_parameters_are_rejected(self):

        response = self.client.get(
            self.list_url,
            {"unknown": "value"},
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_repeated_query_parameters_are_rejected(self):

        response = self.client.get(
            self.list_url
            + "?role=cashier&role=owner",
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_invalid_query_values_are_rejected(self):

        for filters in (
            {"role": "administrator"},
            {"is_active": "maybe"},
            {"page": 0},
            {"page_size": 0},
            {"page_size": 101},
            {"search": "x" * 151},
        ):

            with self.subTest(filters=filters):

                response = self.client.get(
                    self.list_url,
                    filters,
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_owner_can_register_user(self):

        response = self.client.post(
            self.list_url,
            self.registration_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
        )

        user = User.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            user.role,
            User.Role.ACCOUNTANT,
        )

        self.assertTrue(
            user.check_password(
                "OceanForest!8642",
            ),
        )

        self.assertFalse(user.is_staff)

        self.assertFalse(user.is_superuser)


    def test_password_and_internal_fields_are_never_exposed(self):

        forbidden_fields = {
            "password",
            "session_revision",
            "is_staff",
            "is_superuser",
            "groups",
            "user_permissions",
        }

        response = self.client.get(
            self.list_url,
        )

        for user in response.data["results"]:

            self.assertFalse(
                forbidden_fields & set(user),
            )

        response = self.client.get(
            self.detail_url,
        )

        self.assertFalse(
            forbidden_fields & set(response.data),
        )

        response = self.client.post(
            self.list_url,
            self.registration_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
        )

        self.assertFalse(
            forbidden_fields & set(response.data),
        )


    def test_duplicate_username_returns_validation_error(self):

        response = self.client.post(
            self.list_url,
            self.registration_payload(
                username=self.cashier.username,
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertIn(
            "username",
            response.data,
        )


    def test_registration_rejects_weak_password(self):

        response = self.client.post(
            self.list_url,
            self.registration_payload(
                password="123",
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertIn(
            "password",
            response.data,
        )


    def test_registration_rejects_privileged_fields(self):

        for field in (
            "is_staff",
            "is_superuser",
            "actor_id",
            "is_active",
            "session_revision",
        ):

            with self.subTest(field=field):

                response = self.client.post(
                    self.list_url,
                    self.registration_payload(
                        **{field: True},
                    ),
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )

        self.assertFalse(
            User.objects.filter(
                username="new_api_user",
            ).exists(),
        )


    def test_registration_requires_text_values(self):

        response = self.client.post(
            self.list_url,
            self.registration_payload(
                username=123456,
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_owner_can_view_user_details(self):

        response = self.client.get(
            self.detail_url,
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.data["id"],
            self.cashier.pk,
        )

        self.assertEqual(
            response.data["full_name"],
            "Ahmad Rahimi",
        )

        self.assertFalse(
            response.data["is_protected"],
        )


    def test_administrative_accounts_are_marked_protected(self):

        response = self.client.get(
            reverse(
                "accounts:user-detail",
                args=[self.administrator.pk],
            ),
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertTrue(
            response.data["is_protected"],
        )


    def test_owner_can_edit_user_profile(self):

        response = self.client.patch(
            self.detail_url,
            {
                "first_name": "Ali",
                "phone_number": "0790123456",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.cashier.refresh_from_db()

        self.assertEqual(
            self.cashier.first_name,
            "Ali",
        )

        self.assertEqual(
            self.cashier.last_name,
            "Rahimi",
        )

        self.assertEqual(
            self.cashier.phone_number,
            "0790123456",
        )


    def test_empty_profile_update_is_rejected(self):

        response = self.client.patch(
            self.detail_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_profile_update_rejects_protected_fields(self):

        for field in (
            "role",
            "username",
            "password",
            "is_active",
            "is_superuser",
        ):

            with self.subTest(field=field):

                response = self.client.patch(
                    self.detail_url,
                    {field: "unauthorized"},
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_invalid_email_returns_validation_error(self):

        response = self.client.patch(
            self.detail_url,
            {"email": "invalid-email"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertIn(
            "email",
            response.data,
        )


    def test_owner_can_change_user_role(self):

        response = self.client.post(
            self.role_url,
            {"role": "accountant"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.cashier.refresh_from_db()

        self.assertEqual(
            self.cashier.role,
            User.Role.ACCOUNTANT,
        )

        self.assertEqual(
            self.cashier.session_revision,
            1,
        )


    def test_owner_can_deactivate_and_reactivate_user(self):

        for active in (False, True):

            response = self.client.post(
                self.status_url,
                {"is_active": active},
                format="json",
            )

            self.assertEqual(
                response.status_code,
                200,
            )

            self.assertEqual(
                response.data["is_active"],
                active,
            )

        self.cashier.refresh_from_db()

        self.assertEqual(
            self.cashier.session_revision,
            2,
        )


    def test_status_requires_explicit_boolean(self):

        for payload in (
            {"is_active": "false"},
            {"is_active": 0},
            {"is_active": None},
            {},
        ):

            with self.subTest(payload=payload):

                response = self.client.post(
                    self.status_url,
                    payload,
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )

        self.cashier.refresh_from_db()

        self.assertTrue(
            self.cashier.is_active,
        )


    def test_form_encoded_status_requests_are_rejected(self):

        response = self.client.post(
            self.status_url,
            {"is_active": "false"},
            format="multipart",
        )

        self.assertEqual(
            response.status_code,
            415,
        )


    def test_owner_cannot_change_own_role_or_deactivate_self(self):

        for name, payload in (
            ("user-role", {"role": "viewer"}),
            ("user-status", {"is_active": False}),
        ):

            response = self.client.post(
                reverse(
                    f"accounts:{name}",
                    args=[self.owner.pk],
                ),
                payload,
                format="json",
            )

            self.assertEqual(
                response.status_code,
                403,
            )


    def test_protected_admin_cannot_be_modified(self):

        for name, method, payload in (
            (
                "user-detail",
                "patch",
                {"first_name": "Changed"},
            ),
            (
                "user-role",
                "post",
                {"role": "viewer"},
            ),
            (
                "user-status",
                "post",
                {"is_active": False},
            ),
        ):

            response = getattr(
                self.client,
                method,
            )(
                reverse(
                    f"accounts:{name}",
                    args=[self.administrator.pk],
                ),
                payload,
                format="json",
            )

            self.assertEqual(
                response.status_code,
                403,
            )


    def test_missing_users_return_not_found(self):

        missing_id = 999999999

        response = self.client.get(
            reverse(
                "accounts:user-detail",
                args=[missing_id],
            ),
        )

        self.assertEqual(
            response.status_code,
            404,
        )

        response = self.client.post(
            reverse(
                "accounts:user-role",
                args=[missing_id],
            ),
            {"role": "viewer"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            404,
        )


    def test_user_deletion_is_not_supported(self):

        response = self.client.delete(
            self.detail_url,
        )

        self.assertEqual(
            response.status_code,
            405,
        )

        self.assertTrue(
            User.objects.filter(
                pk=self.cashier.pk,
            ).exists(),
        )


    def test_non_owner_roles_cannot_access_management_apis(self):

        for user in (
            self.manager,
            self.accountant,
            self.cashier,
            self.viewer,
        ):

            self.client.force_authenticate(
                user=user,
            )

            with self.subTest(role=user.role):

                responses = [
                    self.client.get(self.list_url),
                    self.client.get(self.detail_url),

                    self.client.post(
                        self.list_url,
                        self.registration_payload(),
                        format="json",
                    ),

                    self.client.patch(
                        self.detail_url,
                        {"first_name": "Changed"},
                        format="json",
                    ),

                    self.client.post(
                        self.role_url,
                        {"role": "owner"},
                        format="json",
                    ),

                    self.client.post(
                        self.status_url,
                        {"is_active": False},
                        format="json",
                    ),
                ]

                for response in responses:

                    self.assertEqual(
                        response.status_code,
                        403,
                    )


    def test_anonymous_user_cannot_list_users(self):

        self.client.force_authenticate(
            user=None,
        )

        response = self.client.get(
            self.list_url,
        )

        self.assertEqual(
            response.status_code,
            403,
        )


    def test_inactive_owner_cannot_access_management(self):

        self.owner.is_active = False

        self.owner.save(
            update_fields=["is_active"],
        )

        self.client.force_authenticate(
            user=self.owner,
        )

        response = self.client.get(
            self.list_url,
        )

        self.assertEqual(
            response.status_code,
            403,
        )


    def test_user_management_responses_are_not_cached(self):

        response = self.client.get(
            self.list_url,
        )

        cache_control = response.headers.get(
            "Cache-Control",
            "",
        )

        self.assertIn(
            "no-store",
            cache_control,
        )

        self.assertIn(
            "private",
            cache_control,
        )


    def test_session_authenticated_mutations_require_csrf(self):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        self.assertTrue(
            client.login(
                username=self.owner.username,
                password="OwnerSecurity123!",
            ),
        )

        response = client.post(
            self.list_url,
            self.registration_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            403,
        )

        csrf = client.get(
            reverse("accounts:csrf"),
        )

        response = client.post(
            self.list_url,
            self.registration_payload(),
            format="json",
            HTTP_X_CSRFTOKEN=csrf.data["csrfToken"],
        )

        self.assertEqual(
            response.status_code,
            201,
        )


    @patch(
        "apps.accounts.user_management_views.create_managed_user",
    )
    def test_unexpected_database_errors_are_sanitized(
        self,
        service,
    ):

        service.side_effect = DatabaseError(
            "PRIVATE DATABASE INFORMATION",
        )

        response = self.client.post(
            self.list_url,
            self.registration_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            500,
        )

        self.assertNotIn(
            "PRIVATE DATABASE INFORMATION",
            str(response.data),
        )


    @patch(
        "apps.accounts.user_management_views.create_managed_user",
    )
    def test_temporary_database_conflict_returns_retryable_error(
        self,
        service,
    ):

        class TemporaryConflict(Exception):

            sqlstate = "40P01"

        error = DatabaseError(
            "PRIVATE DATABASE INFORMATION",
        )

        error.__cause__ = TemporaryConflict()

        service.side_effect = error

        response = self.client.post(
            self.list_url,
            self.registration_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            503,
        )

        self.assertNotIn(
            "PRIVATE DATABASE INFORMATION",
            str(response.data),
        )

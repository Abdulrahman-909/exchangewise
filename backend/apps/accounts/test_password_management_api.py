from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse

from rest_framework.test import APITestCase, APIClient


User = get_user_model()


class PasswordManagementAPITests(APITestCase):

    original_password = "RiverMountain!7392"

    new_password = "OceanForest!8642"


    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="password_api_owner",
            password="OwnerSecurity123!",
            role=User.Role.OWNER,
        )

        cls.cashier = User.objects.create_user(
            username="password_api_cashier",
            password=cls.original_password,
            role=User.Role.CASHIER,
        )

        cls.viewer = User.objects.create_user(
            username="password_api_viewer",
            password=cls.original_password,
            role=User.Role.VIEWER,
        )

        cls.manager = User.objects.create_user(
            username="password_api_manager",
            role=User.Role.MANAGER,
        )

        cls.administrator = User.objects.create_superuser(
            username="password_api_admin",
            password=cls.original_password,
            role=User.Role.OWNER,
        )


    def setUp(self):

        cache.clear()

        self.addCleanup(cache.clear)

        self.reset_url = reverse(
            "accounts:user-reset-password",
            args=[self.cashier.pk],
        )

        self.change_url = reverse(
            "accounts:change-password",
        )

        self.me_url = reverse(
            "accounts:me",
        )

        self.client.force_authenticate(
            user=self.owner,
        )


    def reset_password(self, **changes):

        payload = {
            "new_password": self.new_password,
        }

        payload.update(changes)

        return self.client.post(
            self.reset_url,
            payload,
            format="json",
        )


    def change_password(self, **changes):

        payload = {
            "current_password": self.original_password,
            "new_password": self.new_password,
        }

        payload.update(changes)

        return self.client.post(
            self.change_url,
            payload,
            format="json",
        )


    def login_cashier(self):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        self.assertTrue(
            client.login(
                username=self.cashier.username,
                password=self.original_password,
            ),
        )

        return client


    def test_owner_can_reset_user_password(self):

        response = self.reset_password()

        self.assertEqual(
            response.status_code,
            200,
        )

        self.cashier.refresh_from_db()

        self.assertTrue(
            self.cashier.check_password(
                self.new_password,
            ),
        )

        self.assertEqual(
            self.cashier.session_revision,
            1,
        )


    def test_password_reset_response_contains_no_credentials(self):

        response = self.reset_password()

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            set(response.data),
            {"message"},
        )

        self.assertNotIn(
            self.new_password,
            str(response.data),
        )

        self.cashier.refresh_from_db()

        self.assertNotIn(
            self.cashier.password,
            str(response.data),
        )


    def test_non_owner_cannot_reset_password(self):

        for user in (
            self.cashier,
            self.viewer,
            self.manager,
        ):

            with self.subTest(role=user.role):

                self.client.force_authenticate(
                    user=user,
                )

                response = self.reset_password()

                self.assertEqual(
                    response.status_code,
                    403,
                )


    def test_owner_cannot_reset_own_password(self):

        response = self.client.post(
            reverse(
                "accounts:user-reset-password",
                args=[self.owner.pk],
            ),
            {
                "new_password": self.new_password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            403,
        )


    def test_protected_administrator_password_cannot_be_reset(self):

        response = self.client.post(
            reverse(
                "accounts:user-reset-password",
                args=[self.administrator.pk],
            ),
            {
                "new_password": self.new_password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            403,
        )


    def test_missing_password_reset_target_returns_not_found(self):

        response = self.client.post(
            reverse(
                "accounts:user-reset-password",
                args=[999999999],
            ),
            {
                "new_password": self.new_password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            404,
        )


    def test_password_reset_maps_weak_password_errors(self):

        response = self.reset_password(
            new_password="123",
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertIn(
            "new_password",
            response.data,
        )


    def test_password_reset_rejects_unknown_fields(self):

        response = self.reset_password(
            actor_id=self.viewer.pk,
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_password_reset_rejects_non_string_passwords(self):

        response = self.reset_password(
            new_password=123456789,
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_password_reset_invalidates_target_session(self):

        cashier_client = self.login_cashier()

        self.assertEqual(
            cashier_client.get(
                self.me_url,
            ).status_code,
            200,
        )

        response = self.reset_password()

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            cashier_client.get(
                self.me_url,
            ).status_code,
            403,
        )


    def test_active_user_can_change_own_password(self):

        self.client.force_authenticate(
            user=self.viewer,
        )

        response = self.change_password()

        self.assertEqual(
            response.status_code,
            200,
        )

        self.viewer.refresh_from_db()

        self.assertTrue(
            self.viewer.check_password(
                self.new_password,
            ),
        )

        self.assertEqual(
            self.viewer.role,
            User.Role.VIEWER,
        )

        self.assertEqual(
            set(response.data),
            {"message"},
        )


    def test_password_change_requires_correct_current_password(self):

        self.client.force_authenticate(
            user=self.cashier,
        )

        response = self.change_password(
            current_password="WrongPassword!",
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertIn(
            "current_password",
            response.data,
        )

        self.cashier.refresh_from_db()

        self.assertTrue(
            self.cashier.check_password(
                self.original_password,
            ),
        )


    def test_own_password_change_rejects_weak_password(self):

        self.client.force_authenticate(
            user=self.cashier,
        )

        response = self.change_password(
            new_password="123",
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertIn(
            "new_password",
            response.data,
        )


    def test_password_change_rejects_target_user_override(self):

        self.client.force_authenticate(
            user=self.cashier,
        )

        response = self.change_password(
            user_id=self.owner.pk,
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_anonymous_users_cannot_change_or_reset_passwords(self):

        self.client.force_authenticate(
            user=None,
        )

        self.assertEqual(
            self.reset_password().status_code,
            403,
        )

        self.assertEqual(
            self.change_password().status_code,
            403,
        )


    def test_inactive_user_cannot_change_password(self):

        self.cashier.is_active = False

        self.cashier.save(
            update_fields=["is_active"],
        )

        self.client.force_authenticate(
            user=self.cashier,
        )

        response = self.change_password()

        self.assertEqual(
            response.status_code,
            403,
        )


    def test_password_change_requires_csrf(self):

        client = self.login_cashier()

        payload = {
            "current_password": self.original_password,
            "new_password": self.new_password,
        }

        response = client.post(
            self.change_url,
            payload,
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
            self.change_url,
            payload,
            format="json",
            HTTP_X_CSRFTOKEN=csrf.data["csrfToken"],
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            client.get(
                self.me_url,
            ).status_code,
            403,
        )


    def test_password_reset_requires_csrf(self):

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
            self.reset_url,
            {
                "new_password": self.new_password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            403,
        )


    def test_password_endpoints_require_json(self):

        response = self.client.post(
            self.reset_url,
            {
                "new_password": self.new_password,
            },
            format="multipart",
        )

        self.assertEqual(
            response.status_code,
            415,
        )


    def test_password_responses_are_not_cached(self):

        response = self.reset_password()

        self.assertEqual(
            response.status_code,
            200,
        )

        cache_control = response.headers.get(
            "Cache-Control",
            "",
        )

        self.assertIn("no-store", cache_control)

        self.assertIn("private", cache_control)


    def test_password_change_throttles_after_five_requests(self):

        self.client.force_authenticate(
            user=self.cashier,
        )

        for _ in range(5):

            response = self.change_password(
                current_password="",
            )

            self.assertEqual(
                response.status_code,
                400,
            )

        response = self.change_password()

        self.assertEqual(
            response.status_code,
            429,
        )

        self.assertIn(
            "Retry-After",
            response.headers,
        )


    def test_password_reset_throttles_after_ten_requests(self):

        for _ in range(10):

            response = self.reset_password(
                new_password="",
            )

            self.assertEqual(
                response.status_code,
                400,
            )

        response = self.reset_password()

        self.assertEqual(
            response.status_code,
            429,
        )


    def test_password_change_throttle_is_isolated_by_user(self):

        self.client.force_authenticate(
            user=self.cashier,
        )

        for _ in range(5):

            self.change_password(
                current_password="",
            )

        self.assertEqual(
            self.change_password().status_code,
            429,
        )

        self.client.force_authenticate(
            user=self.viewer,
        )

        response = self.change_password()

        self.assertEqual(
            response.status_code,
            200,
        )


    def test_password_reset_and_change_have_separate_rate_limits(self):

        for _ in range(5):

            self.change_password(
                current_password="",
            )

        self.assertEqual(
            self.change_password().status_code,
            429,
        )

        response = self.reset_password()

        self.assertEqual(
            response.status_code,
            200,
        )

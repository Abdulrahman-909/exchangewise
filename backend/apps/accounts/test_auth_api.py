
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase, APIClient


User = get_user_model()


class AuthenticationAPITests(APITestCase):

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

        self.client = APIClient(enforce_csrf_checks=True)

        self.user = User.objects.create_user(
            username="testcashier",
            password="TestPassword123!",
            role=User.Role.CASHIER,
        )

        self.credentials = {
            "username": "testcashier",
            "password": "TestPassword123!",
        }

        self.csrf_url = reverse("accounts:csrf")
        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.me_url = reverse("accounts:me")

    def get_csrf_token(self):
        response = self.client.get(self.csrf_url)
        return response.data["csrfToken"]

    def login_user(self):
        token = self.get_csrf_token()

        return self.client.post(
            self.login_url,
            self.credentials,
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_csrf_token_generation(self):
        response = self.client.get(self.csrf_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("csrfToken", response.data)
        self.assertIn("csrftoken", response.cookies)

    def test_unauthenticated_user_is_rejected(self):
        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_login_without_csrf_is_rejected(self):
        response = self.client.post(
            self.login_url,
            self.credentials,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_successful_login(self):
        response = self.login_user()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["user"]["username"],
            "testcashier",
        )

        self.assertEqual(
            response.data["user"]["role"],
            "cashier",
        )

        self.assertIn("sessionid", response.cookies)
        self.assertNotIn("password", response.data["user"])

    def test_invalid_password_is_rejected(self):
        token = self.get_csrf_token()

        response = self.client.post(
            self.login_url,
            {
                "username": "testcashier",
                "password": "WrongPassword",
            },
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save()

        response = self.login_user()

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_current_user_after_login(self):
        login_response = self.login_user()

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK,
        )

        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["username"],
            "testcashier",
        )

        self.assertNotIn("password", response.data)

    def test_logout_without_csrf_is_rejected(self):
        self.login_user()

        response = self.client.post(self.logout_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_successful_logout(self):
        login_response = self.login_user()

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK,
        )

        token = login_response.data["csrfToken"]

        response = self.client.post(
            self.logout_url,
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        response = self.client.get(self.me_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_unauthenticated_logout_is_rejected(self):
        response = self.client.post(self.logout_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

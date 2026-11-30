
from django.core.cache import cache
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase, APIClient


class LoginThrottleTests(APITestCase):

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

        self.client = APIClient(
            enforce_csrf_checks=True
        )

        self.login_url = reverse("accounts:login")
        self.csrf_url = reverse("accounts:csrf")

        response = self.client.get(self.csrf_url)

        self.csrf_token = response.data["csrfToken"]

        self.credentials = {
            "username": "nonexistent_test_user",
            "password": "InvalidTestPassword",
        }

    def attempt_login(self):
        return self.client.post(
            self.login_url,
            self.credentials,
            format="json",
            HTTP_X_CSRFTOKEN=self.csrf_token,
        )

    def test_first_five_requests_are_allowed(self):

        for attempt in range(5):

            with self.subTest(attempt=attempt + 1):

                response = self.attempt_login()

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_sixth_request_is_throttled(self):

        for _ in range(5):
            self.attempt_login()

        response = self.attempt_login()

        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    def test_throttled_response_has_retry_after(self):

        for _ in range(5):
            self.attempt_login()

        response = self.attempt_login()

        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

        self.assertIn("Retry-After", response)

        self.assertGreater(
            int(response["Retry-After"]),
            0,
        )

    def test_csrf_endpoint_remains_available(self):

        for _ in range(6):
            self.attempt_login()

        response = self.client.get(self.csrf_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

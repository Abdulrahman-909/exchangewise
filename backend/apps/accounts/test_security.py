
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.urls import reverse

from rest_framework.test import APITestCase, APIClient


User = get_user_model()


class AuthenticationSecurityTests(APITestCase):

    def setUp(self):

        cache.clear()
        self.addCleanup(cache.clear)

        self.client = APIClient(
            enforce_csrf_checks=True,
        )

        self.password = "LocalTestPassword123!"

        self.user = User.objects.create_user(
            username="security_test_user",
            password=self.password,
            role="cashier",
        )

        self.csrf_url = reverse("accounts:csrf")
        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.me_url = reverse("accounts:me")


    def login_user(self):

        csrf_response = self.client.get(
            self.csrf_url,
        )

        csrf_token = csrf_response.data["csrfToken"]

        response = self.client.post(
            self.login_url,
            {
                "username": self.user.username,
                "password": self.password,
            },
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)

        return response


    def assert_no_cache(self, response):

        cache_control = response.headers.get(
            "Cache-Control",
            "",
        )

        self.assertIn("no-store", cache_control)
        self.assertIn("no-cache", cache_control)
        self.assertIn("private", cache_control)


    def test_csrf_response_is_not_cached(self):

        response = self.client.get(self.csrf_url)

        self.assertEqual(response.status_code, 200)

        self.assert_no_cache(response)


    def test_login_response_is_not_cached(self):

        response = self.login_user()

        self.assert_no_cache(response)


    def test_current_user_response_is_not_cached(self):

        self.login_user()

        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, 200)

        self.assert_no_cache(response)


    def test_logout_response_is_not_cached(self):

        login_response = self.login_user()

        response = self.client.post(
            self.logout_url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=login_response.data["csrfToken"],
        )

        self.assertEqual(response.status_code, 200)

        self.assert_no_cache(response)


    def test_csrf_cookie_rotates_after_login(self):

        self.client.get(self.csrf_url)

        old_cookie = self.client.cookies[
            "csrftoken"
        ].value

        self.login_user()

        new_cookie = self.client.cookies[
            "csrftoken"
        ].value

        self.assertNotEqual(
            old_cookie,
            new_cookie,
        )


    def test_logout_invalidates_database_session(self):

        login_response = self.login_user()

        session_key = self.client.session.session_key

        self.assertTrue(
            Session.objects.filter(
                session_key=session_key,
            ).exists()
        )

        response = self.client.post(
            self.logout_url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=login_response.data["csrfToken"],
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            Session.objects.filter(
                session_key=session_key,
            ).exists()
        )


    def test_expired_session_cannot_access_account(self):

        self.login_user()

        session = self.client.session

        session.set_expiry(-1)
        session.save()

        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, 403)


    def test_deactivated_user_loses_access(self):

        self.login_user()

        self.user.is_active = False

        self.user.save(
            update_fields=["is_active"],
        )

        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, 403)

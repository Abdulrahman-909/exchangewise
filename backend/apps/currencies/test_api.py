
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from .models import Currency, ExchangeRate


User = get_user_model()


class CurrencyAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.users = {}

        for role in User.Role.values:

            cls.users[role] = User.objects.create_user(
                username=f"api_{role}",
                password="TestPassword123!",
                role=role,
            )

        cls.owner = cls.users[User.Role.OWNER]

        cls.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="افغانی",
        )

        cls.usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="دالر امریکایی",
        )

        cls.pkr = Currency.objects.create(
            code="PKR",
            name_en="Pakistani Rupee",
            name_fa="کلدار پاکستانی",
        )

        cls.eur = Currency.objects.create(
            code="EUR",
            name_en="Euro",
            name_fa="یورو",
            is_active=False,
        )

    def setUp(self):

        self.currency_url = reverse(
            "currencies:currency-list"
        )

        self.rates_url = reverse(
            "currencies:rate-list-create"
        )

        self.current_url = reverse(
            "currencies:rate-current"
        )

        self.client.force_authenticate(
            user=self.owner,
        )

    def get_rate_data(self, **overrides):

        data = {
            "base_currency": self.usd.id,
            "quote_currency": self.afn.id,
            "unit_quantity": 1,
            "buy_rate": "70.00000000",
            "sell_rate": "70.30000000",
            "notes": "Automated test rate",
        }

        data.update(overrides)

        return data

    def create_rate(self, **overrides):

        data = {
            "base_currency": self.usd,
            "quote_currency": self.afn,
            "unit_quantity": 1,
            "buy_rate": Decimal("70.00000000"),
            "sell_rate": Decimal("70.30000000"),
            "effective_at": timezone.now(),
            "created_by": self.owner,
        }

        data.update(overrides)

        return ExchangeRate.objects.create(**data)

    def test_currency_list(self):

        response = self.client.get(self.currency_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 4)

    def test_currency_active_filter(self):

        response = self.client.get(
            self.currency_url,
            {"is_active": "true"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)

    def test_currency_inactive_filter(self):

        response = self.client.get(
            self.currency_url,
            {"is_active": "false"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["code"],
            "EUR",
        )

    def test_currency_search(self):

        response = self.client.get(
            self.currency_url,
            {"search": "USD"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["code"],
            "USD",
        )

    def test_currency_ordering(self):

        response = self.client.get(
            self.currency_url,
            {"ordering": "code"},
        )

        codes = [
            item["code"]
            for item in response.data["results"]
        ]

        self.assertEqual(
            codes,
            ["AFN", "EUR", "PKR", "USD"],
        )

    def test_anonymous_access_denied(self):

        self.client.force_authenticate(user=None)

        for url in (
            self.currency_url,
            self.rates_url,
            self.current_url,
        ):

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    403,
                )

    def test_role_based_read_access(self):

        for role, user in self.users.items():

            self.client.force_authenticate(user=user)

            expected = (
                403
                if role == User.Role.VIEWER
                else 200
            )

            for url in (
                self.currency_url,
                self.rates_url,
                self.current_url,
            ):

                with self.subTest(role=role, url=url):

                    response = self.client.get(url)

                    self.assertEqual(
                        response.status_code,
                        expected,
                    )

    def test_owner_can_create_rate(self):

        response = self.client.post(
            self.rates_url,
            self.get_rate_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            ExchangeRate.objects.count(),
            1,
        )

        self.assertEqual(
            response.data["created_by"],
            self.owner.id,
        )

    def test_manager_can_create_rate(self):

        manager = self.users[User.Role.MANAGER]

        self.client.force_authenticate(user=manager)

        response = self.client.post(
            self.rates_url,
            self.get_rate_data(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        self.assertEqual(
            response.data["created_by"],
            manager.id,
        )

    def test_unauthorized_roles_cannot_create_rates(self):

        for role in (
            User.Role.ACCOUNTANT,
            User.Role.CASHIER,
            User.Role.VIEWER,
        ):

            with self.subTest(role=role):

                self.client.force_authenticate(
                    user=self.users[role],
                )

                response = self.client.post(
                    self.rates_url,
                    self.get_rate_data(),
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    403,
                )

        self.assertEqual(
            ExchangeRate.objects.count(),
            0,
        )

    def test_creator_cannot_be_spoofed(self):

        response = self.client.post(
            self.rates_url,
            self.get_rate_data(
                created_by=self.users[
                    User.Role.MANAGER
                ].id,
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            ExchangeRate.objects.get().created_by,
            self.owner,
        )

    def test_invalid_rate_rejected(self):

        response = self.client.post(
            self.rates_url,
            self.get_rate_data(
                buy_rate="71",
                sell_rate="70",
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("sell_rate", response.data)

        self.assertEqual(
            ExchangeRate.objects.count(),
            0,
        )

    def test_inactive_currency_rejected(self):

        response = self.client.post(
            self.rates_url,
            self.get_rate_data(
                base_currency=self.eur.id,
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn(
            "base_currency",
            response.data,
        )

    def test_history_preserves_multiple_rates(self):

        self.create_rate()

        self.create_rate(
            buy_rate=Decimal("71"),
            sell_rate=Decimal("71.30"),
        )

        response = self.client.get(self.rates_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    def test_current_rate_returns_latest_record(self):

        self.create_rate(
            effective_at=timezone.now()
            - timedelta(hours=2),
        )

        latest = self.create_rate(
            effective_at=timezone.now()
            - timedelta(hours=1),
            buy_rate=Decimal("71"),
            sell_rate=Decimal("71.30"),
        )

        response = self.client.get(self.current_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["id"],
            latest.id,
        )

    def test_current_rates_for_multiple_pairs(self):

        self.create_rate()

        self.create_rate(
            base_currency=self.pkr,
            unit_quantity=1000,
            buy_rate=Decimal("245"),
            sell_rate=Decimal("248"),
        )

        response = self.client.get(self.current_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    def test_future_rate_excluded_from_current(self):

        current = self.create_rate()

        self.create_rate(
            effective_at=timezone.now()
            + timedelta(days=1),
        )

        response = self.client.get(self.current_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["id"],
            current.id,
        )

    def test_inactive_currency_excluded_from_current(self):

        self.create_rate(
            base_currency=self.eur,
        )

        response = self.client.get(self.current_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_current_rate_timestamp_tie_breaker(self):

        timestamp = timezone.now()

        self.create_rate(
            effective_at=timestamp,
        )

        latest = self.create_rate(
            effective_at=timestamp,
        )

        response = self.client.get(self.current_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["id"],
            latest.id,
        )

    def test_rate_history_filter(self):

        self.create_rate()

        self.create_rate(
            base_currency=self.pkr,
        )

        response = self.client.get(
            self.rates_url,
            {"base_currency": self.usd.id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_rate_detail(self):

        rate = self.create_rate()

        url = reverse(
            "currencies:rate-detail",
            kwargs={"pk": rate.id},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], rate.id)

    def test_nonexistent_rate_returns_404(self):

        url = reverse(
            "currencies:rate-detail",
            kwargs={"pk": 999999},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_rate_modification_denied(self):

        rate = self.create_rate()

        url = reverse(
            "currencies:rate-detail",
            kwargs={"pk": rate.id},
        )

        for method in ("put", "patch"):

            with self.subTest(method=method):

                response = getattr(
                    self.client,
                    method,
                )(
                    url,
                    {"buy_rate": "99"},
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    403,
                )

        rate.refresh_from_db()

        self.assertEqual(
            rate.buy_rate,
            Decimal("70"),
        )

    def test_rate_deletion_denied(self):

        rate = self.create_rate()

        url = reverse(
            "currencies:rate-detail",
            kwargs={"pk": rate.id},
        )

        response = self.client.delete(url)

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            ExchangeRate.objects.filter(
                pk=rate.id,
            ).exists()
        )

    def test_currency_creation_denied(self):

        response = self.client.post(
            self.currency_url,
            {
                "code": "GBP",
                "name_en": "British Pound",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_session_authenticated_post_requires_csrf(self):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        logged_in = client.login(
            username=self.owner.username,
            password="TestPassword123!",
        )

        self.assertTrue(logged_in)

        response = client.post(
            self.rates_url,
            self.get_rate_data(),
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(
            ExchangeRate.objects.count(),
            0,
        )

    def test_session_authenticated_post_with_csrf(self):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        logged_in = client.login(
            username=self.owner.username,
            password="TestPassword123!",
        )

        self.assertTrue(logged_in)

        csrf_response = client.get(
            reverse("accounts:csrf"),
        )

        csrf_token = csrf_response.data["csrfToken"]

        response = client.post(
            self.rates_url,
            self.get_rate_data(),
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

from uuid import uuid4
from decimal import Decimal

from django.urls import reverse
from rest_framework.test import APIClient

from apps.exchange.models import ExchangeTransaction

from .test_transactions import ExchangeIntegrationTests


class ExchangeAPITests(ExchangeIntegrationTests):

    def setUp(self):
        super().setUp()

        self.client = APIClient()
        self.client.force_authenticate(user=self.owner)

        self.list_url = reverse(
            "exchange:transaction-list-create",
        )

        self.preview_url = reverse(
            "exchange:preview",
        )

    def payload(self, **overrides):

        data = {
            "reference": str(uuid4()),
            "transaction_type": "buy",
            "session_id": self.session.pk,
            "exchange_rate_id": self.rate.pk,
            "base_amount": "100.00",
            "notes": "",
        }

        data.update(overrides)

        return data

    def test_api_preview(self):

        before = self.counts()

        response = self.client.post(
            self.preview_url,
            {
                "transaction_type": "buy",
                "exchange_rate_id": self.rate.pk,
                "base_amount": "100.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Decimal(response.data["quote_amount"]),
            Decimal("6500"),
        )
        self.assertEqual(before, self.counts())

    def test_api_create_and_retry(self):

        payload = self.payload()

        first = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(first.status_code, 200)

        before = self.counts()

        second = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(second.status_code, 200)
        self.assertEqual(
            first.data["id"],
            second.data["id"],
        )
        self.assertEqual(before, self.counts())

    def test_api_history_and_detail(self):

        result = self.exchange()

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        detail_url = reverse(
            "exchange:transaction-detail",
            args=[result.pk],
        )

        response = self.client.get(detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], result.pk)

    def test_api_reference_filter(self):

        result = self.exchange()

        response = self.client.get(
            self.list_url,
            {"reference": str(result.reference)},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_api_invalid_amount(self):

        before = self.counts()

        response = self.client.post(
            self.list_url,
            self.payload(base_amount="-100"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(before, self.counts())

    def test_api_numeric_amount_rejected(self):

        response = self.client.post(
            self.list_url,
            self.payload(base_amount=100),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_api_unknown_field(self):

        response = self.client.post(
            self.list_url,
            self.payload(quote_amount="1"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_api_insufficient_balance(self):

        before = self.counts()

        response = self.client.post(
            self.list_url,
            self.payload(base_amount="1000"),
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(before, self.counts())

    def test_api_unauthenticated(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(self.list_url)

        self.assertIn(response.status_code, (401, 403))

    def test_api_missing_transaction(self):

        url = reverse(
            "exchange:transaction-detail",
            args=[999999999],
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_api_read_only_role_permissions(self):
        from apps.accounts.models import User

        result = self.exchange()

        detail_url = reverse(
            "exchange:transaction-detail",
            args=[result.pk],
        )

        before = self.counts()

        for role in (
            User.Role.ACCOUNTANT,
            User.Role.CASHIER,
            User.Role.VIEWER,
        ):
            with self.subTest(role=role):
                user = User.objects.create_user(
                    username=f"exchange_test_{role}",
                    password="TestPassword123!",
                    role=role,
                )

                self.client.force_authenticate(user=user)

                expected = (
                    403 if role == User.Role.VIEWER else 200
                )

                response = self.client.get(self.list_url)
                self.assertEqual(response.status_code, expected)

                response = self.client.get(detail_url)
                self.assertEqual(response.status_code, expected)

                response = self.client.post(
                    self.list_url,
                    self.payload(),
                    format="json",
                )
                self.assertEqual(response.status_code, 403)

                response = self.client.post(
                    self.preview_url,
                    {
                        "transaction_type": "buy",
                        "exchange_rate_id": self.rate.pk,
                        "base_amount": "10.00",
                    },
                    format="json",
                )
                self.assertEqual(response.status_code, 403)

        self.assertEqual(before, self.counts())

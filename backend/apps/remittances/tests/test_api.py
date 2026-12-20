from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from django.urls import reverse

from rest_framework.test import APIClient

from apps.remittances.models import (
    Remittance,
    CommissionRule,
)

from . import test_transactions as service_tests


D = Decimal


class RemittanceAPITests(TransactionTestCase):

    def setUp(self):

        service_tests.RemittanceIntegrationTests.setUp(self)

        self.client = APIClient()

        self.client.force_authenticate(
            user=self.owner,
        )

        self.list_url = reverse(
            "remittances:transaction-list-create",
        )

        self.preview_url = reverse(
            "remittances:commission-preview",
        )

        self.rules_url = reverse(
            "remittances:commission-rule-list-create",
        )

    def balance(self, account):

        return service_tests.RemittanceIntegrationTests.balance(
            self,
            account,
        )

    def counts(self):

        return service_tests.RemittanceIntegrationTests.counts(
            self,
        )

    def payload(self, direction="outgoing", **overrides):

        data = service_tests.RemittanceIntegrationTests.payload(
            self,
            direction,
            **overrides,
        )

        data.pop("user")

        data["reference"] = str(data["reference"])

        return {
            key: format(value, "f")
            if isinstance(value, Decimal)
            else value
            for key, value in data.items()
        }

    def action_url(self, action, remittance_id):

        return reverse(
            f"remittances:transaction-{action}",
            args=[remittance_id],
        )

    def preview_payload(self):

        return {
            "partner_account_id": self.partner_account.pk,
            "direction": "outgoing",
            "amount": "10000",
            "commission_method": "added",
            "commission_mode": "automatic",
        }

    def register_remittance(self, direction="outgoing", **overrides):

        response = self.client.post(
            self.list_url,
            self.payload(direction, **overrides),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        return response.data

    def test_anonymous_access_rejected(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(self.list_url)

        self.assertIn(
            response.status_code,
            (401, 403),
        )

    def test_role_permissions(self):

        before = self.counts()

        for role in ("manager", "cashier", "accountant"):

            with self.subTest(role=role):

                user = get_user_model().objects.create_user(
                    username=f"api-{role}",
                    email=f"api-{role}@example.test",
                    password="test-password",
                    role=role,
                )

                self.client.force_authenticate(user=user)

                response = self.client.get(self.list_url)

                self.assertEqual(response.status_code, 200)

                response = self.client.post(
                    self.preview_url,
                    self.preview_payload(),
                    format="json",
                )

                expected = 200 if role == "manager" else 403

                self.assertEqual(
                    response.status_code,
                    expected,
                    response.data,
                )

                if role in ("cashier", "accountant"):

                    response = self.client.post(
                        self.list_url,
                        self.payload(),
                        format="json",
                    )

                    self.assertEqual(
                        response.status_code,
                        403,
                    )

        self.assertEqual(before, self.counts())

    def test_commission_preview(self):

        before = self.counts()

        response = self.client.post(
            self.preview_url,
            self.preview_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            D(response.data["customer_amount"]),
            D("11000"),
        )

        self.assertEqual(
            D(response.data["payout_amount"]),
            D("10000"),
        )

        self.assertEqual(
            D(response.data["sender_commission"]),
            D("500"),
        )

        self.assertEqual(
            D(response.data["receiver_commission"]),
            D("500"),
        )

        self.assertEqual(before, self.counts())

    def test_outgoing_registration_and_idempotency(self):

        payload = self.payload()

        first = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(first.status_code, 200, first.data)

        self.assertEqual(first.data["status"], "pending")

        self.assertEqual(
            D(first.data["customer_amount"]),
            D("11000"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("111000"),
        )

        self.assertEqual(
            self.balance(
                self.partner_account.payable_account,
            ),
            D("10500"),
        )

        self.assertEqual(
            self.balance(self.clearing),
            D("0"),
        )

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

        payload["amount"] = "20000"

        conflict = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(conflict.status_code, 409)

        self.assertEqual(before, self.counts())

    def test_incoming_payout_and_retry(self):

        result = self.register_remittance(
            "incoming",
            commission_method="deducted",
        )

        url = self.action_url(
            "payout",
            result["id"],
        )

        payload = {
            "reference": str(uuid4()),
            "session_id": self.session.pk,
        }

        response = self.client.post(
            url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)

        self.assertEqual(response.data["status"], "paid")

        self.assertEqual(
            self.balance(self.cash_account),
            D("91000"),
        )

        self.assertEqual(
            self.balance(self.remittance_payable),
            D("0"),
        )

        self.assertEqual(len(response.data["payments"]), 2)

        self.assertEqual(len(response.data["events"]), 2)

        before = self.counts()

        retry = self.client.post(
            url,
            payload,
            format="json",
        )

        self.assertEqual(retry.status_code, 200)

        self.assertEqual(before, self.counts())

    def test_outgoing_confirmation(self):

        result = self.register_remittance()

        response = self.client.post(
            self.action_url("confirm", result["id"]),
            {
                "confirmation": "Partner confirmed payout",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)

        self.assertEqual(response.data["status"], "paid")

        self.assertEqual(len(response.data["payments"]), 1)

        self.assertEqual(len(response.data["events"]), 2)

    def test_outgoing_refund_and_retry(self):

        result = self.register_remittance()

        url = self.action_url(
            "cancel",
            result["id"],
        )

        payload = {
            "reference": str(uuid4()),
            "session_id": self.session.pk,
            "reason": "Approved customer cancellation",
            "partner_unpaid_confirmed": False,
        }

        before = self.counts()

        rejected = self.client.post(
            url,
            payload,
            format="json",
        )

        self.assertEqual(rejected.status_code, 400)

        self.assertEqual(before, self.counts())

        payload["partner_unpaid_confirmed"] = True

        response = self.client.post(
            url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)

        self.assertEqual(response.data["status"], "cancelled")

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

        self.assertEqual(
            self.balance(
                self.partner_account.payable_account,
            ),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.commission_income),
            D("0"),
        )

        before = self.counts()

        retry = self.client.post(
            url,
            payload,
            format="json",
        )

        self.assertEqual(retry.status_code, 200)

        self.assertEqual(before, self.counts())

    def test_incoming_cancellation(self):

        result = self.register_remittance("incoming")

        response = self.client.post(
            self.action_url("cancel", result["id"]),
            {
                "reference": str(uuid4()),
                "reason": "Partner cancelled instruction",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)

        self.assertEqual(response.data["status"], "cancelled")

        self.assertEqual(
            self.balance(
                self.partner_account.receivable_account,
            ),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.remittance_payable),
            D("0"),
        )

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

    def test_insufficient_cash_rollback(self):

        result = self.register_remittance(
            "incoming",
            amount=D("200000"),
        )

        before = self.counts()

        response = self.client.post(
            self.action_url("payout", result["id"]),
            {
                "reference": str(uuid4()),
                "session_id": self.session.pk,
            },
            format="json",
        )

        self.assertTrue(
            400 <= response.status_code < 500,
            response.data,
        )

        remittance = Remittance.objects.get(
            pk=result["id"],
        )

        self.assertEqual(remittance.status, "pending")

        self.assertEqual(before, self.counts())

        self.assertEqual(
            self.balance(self.cash_account),
            D("100000"),
        )

    def test_strict_input_validation(self):

        before = self.counts()

        invalid_inputs = [
            {"amount": 10000},
            {"amount": "100.001"},
            {"amount": "-100"},
            {"amount": "0"},
            {"unexpected_field": True},
            {"session_id": None},
            {"sender_discount": "100"},
        ]

        for overrides in invalid_inputs:

            with self.subTest(overrides=overrides):

                response = self.client.post(
                    self.list_url,
                    self.payload(**overrides),
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    400,
                    response.data,
                )

        self.assertEqual(before, self.counts())

        response = self.client.get(
            self.list_url + "?page=1&page=2",
        )

        self.assertEqual(response.status_code, 400)

        response = self.client.get(
            self.list_url + "?unknown=value",
        )

        self.assertEqual(response.status_code, 400)

    def test_search_filter_and_pagination(self):

        first = self.register_remittance(
            sender_name="Ahmad Test",
        )

        second = self.register_remittance(
            "incoming",
            sender_name="Mahmood Test",
        )

        response = self.client.get(
            self.list_url,
            {"page_size": 1},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 2)

        self.assertEqual(response.data["total_pages"], 2)

        self.assertTrue(response.data["has_next"])

        response = self.client.get(
            self.list_url,
            {"direction": "incoming"},
        )

        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["id"],
            second["id"],
        )

        response = self.client.get(
            self.list_url,
            {"search": "Ahmad"},
        )

        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["id"],
            first["id"],
        )

        response = self.client.get(
            self.action_url("detail", first["id"]),
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["id"], first["id"])

        self.assertEqual(len(response.data["payments"]), 1)

        self.assertEqual(len(response.data["events"]), 1)

    def test_commission_rule_management(self):

        response = self.client.get(self.rules_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 2)

        rule = CommissionRule.objects.get(
            currency=self.currency,
            direction="outgoing",
            is_active=True,
        )

        url = reverse(
            "remittances:commission-rule-deactivate",
            args=[rule.pk],
        )

        payload = {
            "currency_id": self.currency.pk,
            "direction": "outgoing",
            "minimum_amount": "0",
            "maximum_amount": None,
            "commission_amount": "1200",
        }

        response = self.client.post(
            self.rules_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 409)

        response = self.client.post(
            url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(response.data["is_active"])

        response = self.client.post(
            self.rules_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)

        self.assertEqual(
            D(response.data["commission_amount"]),
            D("1200"),
        )

        response = self.client.get(
            self.rules_url,
            {"is_active": "false"},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data["count"], 1)

        self.assertEqual(
            response.data["results"][0]["id"],
            rule.pk,
        )

    def test_missing_records(self):

        response = self.client.get(
            self.action_url("detail", 999999),
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.post(
            self.action_url("payout", 999999),
            {
                "reference": str(uuid4()),
                "session_id": self.session.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 404)

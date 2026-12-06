from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APIClient

from .models import CashRegister
from .test_models import TreasuryFixtures


User = get_user_model()


class TreasuryAPIFixtures(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        cls.manager = User.objects.create_user(
            username="api_treasury_manager",
            role="manager",
        )

        cls.cashier = User.objects.create_user(
            username="api_treasury_cashier",
            role="cashier",
        )

        cls.accountant = User.objects.create_user(
            username="api_treasury_accountant",
            role="accountant",
        )

        cls.inactive_user = User.objects.create_user(
            username="api_treasury_inactive",
            role="owner",
            is_active=False,
        )

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=self.owner)

    def url(self, name, **kwargs):
        return reverse(
            f"treasury:{name}",
            kwargs=kwargs or None,
        )

    def register_payload(self):
        return {
            "code": "API-REGISTER",
            "name_en": "API Register",
            "name_fa": "API Register",
            "description": "Treasury API test register",
        }

    def assert_status(self, response, expected):
        self.assertEqual(
            response.status_code,
            expected,
            getattr(response, "data", None),
        )


class TreasuryPermissionAPITests(TreasuryAPIFixtures):

    def test_anonymous_access_denied(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(
            self.url("register-list-create")
        )

        self.assert_status(response, 403)

    def test_inactive_user_denied(self):
        self.client.force_authenticate(
            user=self.inactive_user
        )

        response = self.client.get(
            self.url("register-list-create")
        )

        self.assert_status(response, 403)

    def test_authorized_roles_can_read(self):

        urls = [
            self.url("register-list-create"),
            self.url("register-account-list-create"),
            self.url("session-list"),
            self.url("count-list"),
            self.url("transaction-list"),
            self.url("all-balances"),
        ]

        for user in (
            self.owner,
            self.manager,
            self.cashier,
            self.accountant,
        ):
            self.client.force_authenticate(user=user)

            for url in urls:
                with self.subTest(
                    role=user.role,
                    url=url,
                ):
                    response = self.client.get(url)
                    self.assert_status(response, 200)

    def test_cashier_and_accountant_cannot_create_register(self):

        for user in (self.cashier, self.accountant):
            with self.subTest(role=user.role):

                self.client.force_authenticate(user=user)

                response = self.client.post(
                    self.url("register-list-create"),
                    self.register_payload(),
                    format="json",
                )

                self.assert_status(response, 403)

        self.assertFalse(
            CashRegister.objects.filter(
                code="API-REGISTER"
            ).exists()
        )

    def test_manager_can_create_register(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            self.url("register-list-create"),
            self.register_payload(),
            format="json",
        )

        self.assert_status(response, 201)

    def test_accountant_cannot_operate_sessions(self):
        self.client.force_authenticate(
            user=self.accountant
        )

        response = self.client.post(
            self.url("session-open"),
            {"register_id": self.register.pk},
            format="json",
        )

        self.assert_status(response, 403)

        response = self.client.post(
            self.url(
                "session-close",
                session_id=self.session.pk,
            ),
            {},
            format="json",
        )

        self.assert_status(response, 403)

    def test_accountant_cannot_record_counts(self):
        self.client.force_authenticate(
            user=self.accountant
        )

        for endpoint in ("count-opening", "count-closing"):

            response = self.client.post(
                self.url(endpoint),
                {
                    "session_id": self.session.pk,
                    "register_account_id": (
                        self.register_account.pk
                    ),
                    "counted_amount": "0.00",
                },
                format="json",
            )

            self.assert_status(response, 403)

    def test_unauthorized_roles_cannot_move_cash(self):

        for user in (self.cashier, self.accountant):

            self.client.force_authenticate(user=user)

            for endpoint in (
                "cash-in",
                "cash-out",
                "cash-transfer",
            ):
                with self.subTest(
                    role=user.role,
                    endpoint=endpoint,
                ):
                    response = self.client.post(
                        self.url(endpoint),
                        {},
                        format="json",
                    )

                    self.assert_status(response, 403)

    def test_session_authenticated_write_requires_csrf(self):

        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.owner)

        response = client.post(
            self.url("register-list-create"),
            self.register_payload(),
            format="json",
        )

        self.assert_status(response, 403)


class TreasuryRegisterAPITests(TreasuryAPIFixtures):

    def test_create_register(self):

        response = self.client.post(
            self.url("register-list-create"),
            self.register_payload(),
            format="json",
        )

        self.assert_status(response, 201)

        register = CashRegister.objects.get(
            code="API-REGISTER"
        )

        self.assertEqual(response.data["id"], register.pk)
        self.assertTrue(response.data["is_active"])

    def test_register_list(self):

        response = self.client.get(
            self.url("register-list-create")
        )

        self.assert_status(response, 200)

        ids = {item["id"] for item in response.data}

        self.assertIn(self.register.pk, ids)
        self.assertIn(self.second_register.pk, ids)

    def test_register_detail(self):

        response = self.client.get(
            self.url(
                "register-detail",
                register_id=self.register.pk,
            )
        )

        self.assert_status(response, 200)
        self.assertEqual(response.data["code"], "MAIN")

    def test_update_register(self):

        response = self.client.patch(
            self.url(
                "register-detail",
                register_id=self.register.pk,
            ),
            {"name_en": "Updated Register"},
            format="json",
        )

        self.assert_status(response, 200)

        self.register.refresh_from_db()

        self.assertEqual(
            self.register.name_en,
            "Updated Register",
        )

    def test_missing_register_returns_404(self):

        response = self.client.get(
            self.url(
                "register-detail",
                register_id=2147483647,
            )
        )

        self.assert_status(response, 404)

    def test_register_account_detail(self):

        response = self.client.get(
            self.url(
                "register-account-detail",
                register_account_id=(
                    self.register_account.pk
                ),
            )
        )

        self.assert_status(response, 200)

        self.assertEqual(
            response.data["account_id"],
            self.cash.pk,
        )

        self.assertEqual(
            response.data["currency"],
            "AFN",
        )


class TreasuryValidationAPITests(TreasuryAPIFixtures):

    def test_unknown_request_field_rejected(self):

        payload = self.register_payload()
        payload["unexpected_field"] = True

        response = self.client.post(
            self.url("register-list-create"),
            payload,
            format="json",
        )

        self.assert_status(response, 400)

    def test_client_cannot_override_register_status(self):

        payload = self.register_payload()
        payload["is_active"] = False

        response = self.client.post(
            self.url("register-list-create"),
            payload,
            format="json",
        )

        self.assert_status(response, 400)

    def test_register_code_cannot_be_changed(self):

        response = self.client.patch(
            self.url(
                "register-detail",
                register_id=self.register.pk,
            ),
            {"code": "CHANGED"},
            format="json",
        )

        self.assert_status(response, 400)

    def test_empty_register_update_rejected(self):

        response = self.client.patch(
            self.url(
                "register-detail",
                register_id=self.register.pk,
            ),
            {},
            format="json",
        )

        self.assert_status(response, 400)

    def test_unknown_query_parameter_rejected(self):

        response = self.client.get(
            self.url("register-list-create"),
            {"unknown": "value"},
        )

        self.assert_status(response, 400)

    def test_repeated_query_parameter_rejected(self):

        url = self.url("register-list-create")

        response = self.client.get(
            url + "?include_inactive=true&include_inactive=false"
        )

        self.assert_status(response, 400)

    def test_invalid_session_ids_rejected(self):

        for value in (0, -1, True, 1.5, None):

            with self.subTest(value=value):

                response = self.client.post(
                    self.url("session-open"),
                    {"register_id": value},
                    format="json",
                )

                self.assert_status(response, 400)

    def test_duplicate_open_session_returns_conflict(self):

        response = self.client.post(
            self.url("session-open"),
            {"register_id": self.register.pk},
            format="json",
        )

        self.assert_status(response, 409)

        self.assertEqual(
            response.data["code"],
            "treasury_conflict",
        )

    def test_session_detail(self):

        response = self.client.get(
            self.url(
                "session-detail",
                session_id=self.session.pk,
            )
        )

        self.assert_status(response, 200)
        self.assertEqual(response.data["status"], "open")

        self.assertEqual(
            response.data["register_id"],
            self.register.pk,
        )

    def test_invalid_session_status_filter_rejected(self):

        response = self.client.get(
            self.url("session-list"),
            {"status": "invalid"},
        )

        self.assert_status(response, 400)

    def test_session_balance_requires_register_account(self):

        response = self.client.get(
            self.url(
                "session-balance",
                session_id=self.session.pk,
            )
        )

        self.assert_status(response, 400)

from decimal import Decimal
from uuid import uuid4

from .models import CashTransaction, CashCount


class TreasuryFinancialAPITests(TreasuryAPIFixtures):

    def record_count(self, endpoint, amount):

        response = self.client.post(
            self.url(endpoint),
            {
                "session_id": self.session.pk,
                "register_account_id": self.register_account.pk,
                "counted_amount": amount,
            },
            format="json",
        )

        self.assert_status(response, 201)

        return response.data

    def opening_count(self):

        return self.record_count(
            "count-opening",
            "0.00",
        )

    def movement_payload(self, amount="1000.00"):

        return {
            "reference": str(uuid4()),
            "session_id": self.session.pk,
            "register_account_id": self.register_account.pk,
            "counterpart_account_id": self.capital.pk,
            "amount": amount,
            "description": "Treasury API integration test",
        }

    def deposit(self, amount="1000.00"):

        response = self.client.post(
            self.url("cash-in"),
            self.movement_payload(amount),
            format="json",
        )

        self.assert_status(response, 200)

        return response.data

    def assert_balance(self, expected):

        response = self.client.get(
            self.url(
                "register-account-balance",
                register_account_id=self.register_account.pk,
            )
        )

        self.assert_status(response, 200)

        self.assertIsInstance(
            response.data["balance"],
            str,
        )

        self.assertEqual(
            Decimal(response.data["balance"]),
            Decimal(expected),
        )

    def test_opening_count_response(self):

        data = self.opening_count()

        self.assertEqual(data["count_type"], "opening")

        self.assertEqual(
            Decimal(data["expected_amount"]),
            Decimal("0"),
        )

        self.assertEqual(
            Decimal(data["difference"]),
            Decimal("0"),
        )

        self.assertIsInstance(
            data["counted_amount"],
            str,
        )

    def test_duplicate_opening_count_rejected(self):

        self.opening_count()

        response = self.client.post(
            self.url("count-opening"),
            {
                "session_id": self.session.pk,
                "register_account_id": self.register_account.pk,
                "counted_amount": "0.00",
            },
            format="json",
        )

        self.assert_status(response, 409)

    def test_cash_in_updates_balance(self):

        self.opening_count()

        data = self.deposit()

        self.assertEqual(
            data["transaction_type"],
            "cash_in",
        )

        self.assertIsInstance(data["amount"], str)

        self.assert_balance("1000.00")

    def test_cash_out_updates_balance(self):

        self.opening_count()
        self.deposit()

        response = self.client.post(
            self.url("cash-out"),
            self.movement_payload("300.00"),
            format="json",
        )

        self.assert_status(response, 200)

        self.assertEqual(
            response.data["transaction_type"],
            "cash_out",
        )

        self.assert_balance("700.00")

    def test_insufficient_balance_rejected(self):

        self.opening_count()
        self.deposit()

        response = self.client.post(
            self.url("cash-out"),
            self.movement_payload("1500.00"),
            format="json",
        )

        self.assert_status(response, 409)

        self.assertEqual(
            CashTransaction.objects.count(),
            1,
        )

        self.assert_balance("1000.00")

    def test_identical_transaction_retry(self):

        self.opening_count()

        payload = self.movement_payload()

        first = self.client.post(
            self.url("cash-in"),
            payload,
            format="json",
        )

        second = self.client.post(
            self.url("cash-in"),
            payload,
            format="json",
        )

        self.assert_status(first, 200)
        self.assert_status(second, 200)

        self.assertEqual(
            first.data["id"],
            second.data["id"],
        )

        self.assertEqual(
            first.data["journal_entry_id"],
            second.data["journal_entry_id"],
        )

        self.assertEqual(
            CashTransaction.objects.count(),
            1,
        )

        self.assert_balance("1000.00")

    def test_conflicting_transaction_reference(self):

        self.opening_count()

        payload = self.movement_payload()

        first = self.client.post(
            self.url("cash-in"),
            payload,
            format="json",
        )

        self.assert_status(first, 200)

        payload["amount"] = "2000.00"

        second = self.client.post(
            self.url("cash-in"),
            payload,
            format="json",
        )

        self.assert_status(second, 409)

        self.assertEqual(
            CashTransaction.objects.count(),
            1,
        )

        self.assert_balance("1000.00")

    def test_session_balance_response(self):

        self.opening_count()
        self.deposit()

        response = self.client.get(
            self.url(
                "session-balance",
                session_id=self.session.pk,
            ),
            {
                "register_account_id": (
                    self.register_account.pk
                ),
            },
        )

        self.assert_status(response, 200)

        for field, expected in (
            ("opening_balance", "0"),
            ("cash_in", "1000"),
            ("cash_out", "0"),
            ("expected_balance", "1000"),
        ):
            with self.subTest(field=field):

                self.assertIsInstance(
                    response.data[field],
                    str,
                )

                self.assertEqual(
                    Decimal(response.data[field]),
                    Decimal(expected),
                )

    def test_register_balances_response(self):

        self.opening_count()
        self.deposit()

        response = self.client.get(
            self.url(
                "register-balances",
                register_id=self.register.pk,
            )
        )

        self.assert_status(response, 200)

        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            Decimal(response.data[0]["balance"]),
            Decimal("1000"),
        )

    def test_balanced_session_closure(self):

        self.opening_count()
        self.deposit()

        self.record_count(
            "count-closing",
            "1000.00",
        )

        self.client.force_authenticate(
            user=self.cashier
        )

        response = self.client.post(
            self.url(
                "session-close",
                session_id=self.session.pk,
            ),
            {},
            format="json",
        )

        self.assert_status(response, 200)

        self.assertEqual(
            response.data["status"],
            "closed",
        )

        self.assertFalse(
            response.data["has_discrepancy"]
        )

        self.assert_balance("1000.00")

    def test_discrepancy_requires_management(self):

        self.opening_count()
        self.deposit()

        self.record_count(
            "count-closing",
            "950.00",
        )

        url = self.url(
            "session-close",
            session_id=self.session.pk,
        )

        payload = {
            "discrepancy_reason": "Test cash shortage",
        }

        self.client.force_authenticate(
            user=self.cashier
        )

        response = self.client.post(
            url,
            payload,
            format="json",
        )

        self.assert_status(response, 403)

        self.client.force_authenticate(
            user=self.manager
        )

        response = self.client.post(
            url,
            payload,
            format="json",
        )

        self.assert_status(response, 200)

        self.assertTrue(
            response.data["has_discrepancy"]
        )

        self.assertEqual(
            response.data["discrepancy_approved_by_id"],
            self.manager.pk,
        )

        self.assert_balance("1000.00")

    def test_close_without_counts_rejected(self):

        response = self.client.post(
            self.url(
                "session-close",
                session_id=self.session.pk,
            ),
            {},
            format="json",
        )

        self.assert_status(response, 409)

        self.session.refresh_from_db()

        self.assertEqual(self.session.status, "open")

    def test_count_detail_and_list(self):

        count = self.opening_count()

        detail = self.client.get(
            self.url(
                "count-detail",
                count_id=count["id"],
            )
        )

        self.assert_status(detail, 200)

        self.assertEqual(
            detail.data["id"],
            count["id"],
        )

        response = self.client.get(
            self.url("count-list"),
            {"session_id": self.session.pk},
        )

        self.assert_status(response, 200)

        self.assertEqual(len(response.data), 1)

    def test_transaction_detail(self):

        self.opening_count()
        movement = self.deposit()

        response = self.client.get(
            self.url(
                "transaction-detail",
                transaction_id=movement["id"],
            )
        )

        self.assert_status(response, 200)

        self.assertEqual(
            response.data["id"],
            movement["id"],
        )

    def test_transaction_history_pagination(self):

        self.opening_count()

        first = self.deposit("100.00")
        second = self.deposit("200.00")

        response = self.client.get(
            self.url("transaction-list"),
            {
                "page": 1,
                "page_size": 1,
                "register_id": self.register.pk,
            },
        )

        self.assert_status(response, 200)

        self.assertEqual(response.data["count"], 2)
        self.assertEqual(response.data["total_pages"], 2)
        self.assertTrue(response.data["has_next"])

        self.assertEqual(
            response.data["results"][0]["id"],
            second["id"],
        )

        response = self.client.get(
            self.url("transaction-list"),
            {
                "page": 2,
                "page_size": 1,
                "register_id": self.register.pk,
            },
        )

        self.assert_status(response, 200)

        self.assertEqual(
            response.data["results"][0]["id"],
            first["id"],
        )

    def test_transaction_history_type_filter(self):

        self.opening_count()
        self.deposit()

        response = self.client.get(
            self.url("transaction-list"),
            {"transaction_type": "cash_out"},
        )

        self.assert_status(response, 200)

        self.assertEqual(response.data["count"], 0)

    def test_invalid_transaction_amounts(self):

        self.opening_count()

        for amount in (
            "0",
            "-100",
            "NaN",
            "Infinity",
            "1.1234567",
        ):
            with self.subTest(amount=amount):

                response = self.client.post(
                    self.url("cash-in"),
                    self.movement_payload(amount),
                    format="json",
                )

                self.assert_status(response, 400)

        self.assertEqual(
            CashTransaction.objects.count(),
            0,
        )

    def test_missing_transaction_returns_404(self):

        response = self.client.get(
            self.url(
                "transaction-detail",
                transaction_id=2147483647,
            )
        )

        self.assert_status(response, 404)

from unittest.mock import patch

from django.db import DatabaseError

from .models import CashRegisterAccount


class TreasuryFinalAPITests(TreasuryAPIFixtures):

    def create_configured_register(self):

        response = self.client.post(
            self.url("register-list-create"),
            self.register_payload(),
            format="json",
        )

        self.assert_status(response, 201)

        register_id = response.data["id"]

        account = type(self.cash).objects.create(
            code="API-NEW-CASH",
            name_en="API New Cash",
            name_fa="API New Cash",
            account_type="asset",
            currency=self.cash.currency,
            is_postable=True,
            is_active=True,
        )

        response = self.client.post(
            self.url("register-account-list-create"),
            {
                "register_id": register_id,
                "currency_id": self.cash.currency_id,
                "account_id": account.pk,
            },
            format="json",
        )

        self.assert_status(response, 201)

        return register_id, response.data["id"]

    def prepare_transfer(self):

        register_id, mapping_id = (
            self.create_configured_register()
        )

        response = self.client.post(
            self.url("session-open"),
            {"register_id": register_id},
            format="json",
        )

        self.assert_status(response, 201)

        destination_session_id = response.data["id"]

        for session_id, account_id in (
            (
                self.session.pk,
                self.register_account.pk,
            ),
            (
                destination_session_id,
                mapping_id,
            ),
        ):

            response = self.client.post(
                self.url("count-opening"),
                {
                    "session_id": session_id,
                    "register_account_id": account_id,
                    "counted_amount": "0.00",
                },
                format="json",
            )

            self.assert_status(response, 201)

        response = self.client.post(
            self.url("cash-in"),
            {
                "reference": str(uuid4()),
                "session_id": self.session.pk,
                "register_account_id": (
                    self.register_account.pk
                ),
                "counterpart_account_id": self.capital.pk,
                "amount": "1000.00",
                "description": "Transfer test funding",
            },
            format="json",
        )

        self.assert_status(response, 200)

        return {
            "reference": str(uuid4()),
            "source_session_id": self.session.pk,
            "destination_session_id": destination_session_id,
            "source_register_account_id": (
                self.register_account.pk
            ),
            "destination_register_account_id": mapping_id,
            "amount": "400.00",
            "description": "API transfer test",
        }

    def read_balance(self, mapping_id):

        response = self.client.get(
            self.url(
                "register-account-balance",
                register_account_id=mapping_id,
            )
        )

        self.assert_status(response, 200)

        return Decimal(response.data["balance"])

    def test_register_account_creation(self):

        register_id, mapping_id = (
            self.create_configured_register()
        )

        mapping = CashRegisterAccount.objects.get(
            pk=mapping_id,
        )

        self.assertEqual(
            mapping.register_id,
            register_id,
        )

        self.assertTrue(mapping.is_active)

    def test_duplicate_register_account_rejected(self):

        register_id, mapping_id = (
            self.create_configured_register()
        )

        mapping = CashRegisterAccount.objects.get(
            pk=mapping_id,
        )

        response = self.client.post(
            self.url("register-account-list-create"),
            {
                "register_id": register_id,
                "currency_id": mapping.currency_id,
                "account_id": mapping.account_id,
            },
            format="json",
        )

        self.assertIn(
            response.status_code,
            (400, 409),
            response.data,
        )

        self.assertEqual(
            CashRegisterAccount.objects.filter(
                register_id=register_id,
                currency_id=mapping.currency_id,
            ).count(),
            1,
        )

    def test_cashier_can_open_configured_register(self):

        register_id, mapping_id = (
            self.create_configured_register()
        )

        self.client.force_authenticate(
            user=self.cashier,
        )

        response = self.client.post(
            self.url("session-open"),
            {
                "register_id": register_id,
                "notes": "API opening test",
            },
            format="json",
        )

        self.assert_status(response, 201)

        self.assertEqual(
            response.data["status"],
            "open",
        )

        self.assertEqual(
            response.data["opened_by_id"],
            self.cashier.pk,
        )

    def test_cash_transfer_updates_both_balances(self):

        payload = self.prepare_transfer()

        response = self.client.post(
            self.url("cash-transfer"),
            payload,
            format="json",
        )

        self.assert_status(response, 200)

        self.assertEqual(
            response.data["transaction_type"],
            "transfer",
        )

        self.assertEqual(
            self.read_balance(
                payload["source_register_account_id"]
            ),
            Decimal("600.00"),
        )

        self.assertEqual(
            self.read_balance(
                payload["destination_register_account_id"]
            ),
            Decimal("400.00"),
        )

    def test_cash_transfer_idempotency(self):

        payload = self.prepare_transfer()

        first = self.client.post(
            self.url("cash-transfer"),
            payload,
            format="json",
        )

        second = self.client.post(
            self.url("cash-transfer"),
            payload,
            format="json",
        )

        self.assert_status(first, 200)
        self.assert_status(second, 200)

        self.assertEqual(
            first.data["id"],
            second.data["id"],
        )

        self.assertEqual(
            first.data["journal_entry_id"],
            second.data["journal_entry_id"],
        )

        self.assertEqual(
            CashTransaction.objects.filter(
                transaction_type="transfer",
            ).count(),
            1,
        )

        self.assertEqual(
            self.read_balance(
                payload["source_register_account_id"]
            ),
            Decimal("600.00"),
        )

        self.assertEqual(
            self.read_balance(
                payload["destination_register_account_id"]
            ),
            Decimal("400.00"),
        )

    def test_insufficient_transfer_preserves_balances(self):

        payload = self.prepare_transfer()
        payload["amount"] = "1500.00"

        response = self.client.post(
            self.url("cash-transfer"),
            payload,
            format="json",
        )

        self.assert_status(response, 409)

        self.assertFalse(
            CashTransaction.objects.filter(
                transaction_type="transfer",
            ).exists()
        )

        self.assertEqual(
            self.read_balance(
                payload["source_register_account_id"]
            ),
            Decimal("1000.00"),
        )

        self.assertEqual(
            self.read_balance(
                payload["destination_register_account_id"]
            ),
            Decimal("0.00"),
        )

    def test_retryable_database_error_returns_503(self):

        class RetryableError(Exception):
            sqlstate = "40P01"

        error = DatabaseError("Internal database conflict")
        error.__cause__ = RetryableError()

        with patch(
            "apps.treasury.views.list_cash_registers",
            side_effect=error,
        ):

            response = self.client.get(
                self.url("register-list-create")
            )

        self.assert_status(response, 503)

        self.assertEqual(
            response.data["code"],
            "database_conflict",
        )

        self.assertEqual(
            response["Retry-After"],
            "1",
        )

    def test_unexpected_database_error_is_sanitized(self):

        with patch(
            "apps.treasury.views.list_cash_registers",
            side_effect=DatabaseError(
                "PRIVATE DATABASE INFORMATION"
            ),
        ):

            response = self.client.get(
                self.url("register-list-create")
            )

        self.assert_status(response, 500)

        self.assertNotIn(
            "PRIVATE DATABASE INFORMATION",
            str(response.data),
        )

from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import (
    connection,
    connections,
    DatabaseError,
    OperationalError,
)

from django.test import TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from apps.accounting.models import Account
from apps.accounting.services.posting import post_journal_entry

from apps.currencies.models import Currency

from apps.dashboard.serializers import serialize_dashboard_value

from apps.dashboard.services import get_treasury_summary


User = get_user_model()

D = Decimal


FULL_SECTIONS = {
    "treasury",
    "exchange",
    "remittances",
    "customers",
    "partners",
    "financial",
    "financial_trend",
}


OPERATIONAL_SECTIONS = {
    "treasury",
    "exchange",
    "remittances",
}


FINANCIAL_SERVICES = (
    "get_customer_summary",
    "get_partner_summary",
    "get_financial_summary",
    "get_financial_trend",
)


OPERATIONAL_SERVICES = (
    "get_treasury_summary",
    "get_recent_treasury_activity",
    "get_exchange_activity",
    "get_recent_exchange_activity",
    "get_remittance_activity",
    "get_recent_remittance_activity",
)


class DashboardAPITests(TransactionTestCase):

    def setUp(self):

        self.url = reverse("dashboard:summary")

        self.today = timezone.localdate()

        self.client = APIClient()

        self.owner = self.make_user("owner")

        self.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        self.cash_group = Account.objects.create(
            code="1100",
            name_en="Cash",
            name_fa="Cash",
            account_type="asset",
            is_postable=False,
        )

        self.cash = Account.objects.create(
            code="1100-AFN",
            name_en="Cash AFN",
            name_fa="Cash AFN",
            account_type="asset",
            currency=self.afn,
            parent=self.cash_group,
            is_postable=True,
        )

        self.revenue = Account.objects.create(
            code="4100-AFN",
            name_en="Revenue AFN",
            name_fa="Revenue AFN",
            account_type="revenue",
            currency=self.afn,
            is_postable=True,
        )

    def make_user(self, role, **overrides):

        data = {
            "username": f"dashboard-api-{role}",
            "role": role,
        }

        data.update(overrides)

        return User.objects.create_user(**data)

    def authenticate(self, user=None):

        self.client.force_authenticate(
            user=user or self.owner,
        )

    def get_dashboard(self):

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            200,
            response.data,
        )

        return response.json()

    def assert_role_sections(self, role, expected):

        self.authenticate(
            self.make_user(role),
        )

        result = self.get_dashboard()

        self.assertEqual(
            set(result["sections"]),
            expected,
        )

    def post_revenue(self, amount):

        return post_journal_entry(
            user=self.owner,
            description="Dashboard API test income",
            entry_date=self.today,
            lines=[
                {
                    "account_id": self.cash.pk,
                    "debit": amount,
                },
                {
                    "account_id": self.revenue.pk,
                    "credit": amount,
                },
            ],
        )

    def test_unauthenticated_access_is_denied(self):

        response = self.client.get(self.url)

        self.assertIn(
            response.status_code,
            (401, 403),
        )

    def test_owner_can_view_all_sections(self):

        self.authenticate()

        result = self.get_dashboard()

        self.assertEqual(
            set(result["sections"]),
            FULL_SECTIONS,
        )

    def test_manager_can_view_all_sections(self):

        self.assert_role_sections(
            "manager",
            FULL_SECTIONS,
        )

    def test_accountant_can_view_all_sections(self):

        self.assert_role_sections(
            "accountant",
            FULL_SECTIONS,
        )

    def test_cashier_financial_services_are_not_executed(self):

        with ExitStack() as stack:

            mocks = [

                stack.enter_context(
                    patch(
                        f"apps.dashboard.views.{name}",
                        side_effect=AssertionError(
                            "Unauthorized financial query"
                        ),
                    )
                )

                for name in FINANCIAL_SERVICES
            ]

            self.assert_role_sections(
                "cashier",
                OPERATIONAL_SECTIONS,
            )

            for mock in mocks:

                mock.assert_not_called()

    def test_viewer_receives_no_financial_information(self):

        with ExitStack() as stack:

            mocks = [

                stack.enter_context(
                    patch(
                        f"apps.dashboard.views.{name}",
                        side_effect=AssertionError(
                            "Unauthorized dashboard query"
                        ),
                    )
                )

                for name in (
                    *FINANCIAL_SERVICES,
                    *OPERATIONAL_SERVICES,
                )
            ]

            self.assert_role_sections(
                "viewer",
                set(),
            )

            for mock in mocks:

                mock.assert_not_called()

    def test_inactive_user_is_denied(self):

        user = self.make_user(
            "viewer",
            is_active=False,
        )

        self.authenticate(user)

        response = self.client.get(self.url)

        self.assertIn(
            response.status_code,
            (401, 403),
        )

    def test_stale_active_user_is_denied(self):

        self.authenticate()

        User.objects.filter(
            pk=self.owner.pk,
        ).update(
            is_active=False,
        )

        response = self.client.get(self.url)

        self.assertIn(
            response.status_code,
            (401, 403),
        )

    def test_stale_session_revision_is_denied(self):

        self.authenticate()

        User.objects.filter(
            pk=self.owner.pk,
        ).update(
            session_revision=(
                self.owner.session_revision + 1
            ),
        )

        response = self.client.get(self.url)

        self.assertIn(
            response.status_code,
            (401, 403),
        )

    def test_permissions_use_current_database_role(self):

        self.authenticate()

        User.objects.filter(
            pk=self.owner.pk,
        ).update(
            role="viewer",
        )

        result = self.get_dashboard()

        self.assertEqual(
            result["sections"],
            {},
        )

    def test_write_methods_are_not_supported(self):

        self.authenticate()

        for method in (
            "post",
            "put",
            "patch",
            "delete",
        ):

            with self.subTest(method=method):

                response = getattr(
                    self.client,
                    method,
                )(self.url)

                self.assertEqual(
                    response.status_code,
                    405,
                )

    def test_query_parameters_are_rejected(self):

        self.authenticate()

        response = self.client.get(
            self.url,
            {"business_date": "2020-01-01"},
        )

        self.assertEqual(
            response.status_code,
            400,
        )

    def test_dashboard_cannot_be_cached(self):

        self.authenticate()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        cache_control = response["Cache-Control"]

        self.assertIn("no-store", cache_control)
        self.assertIn("private", cache_control)

    def test_dashboard_business_date_and_timestamp(self):

        self.authenticate()

        result = self.get_dashboard()

        self.assertEqual(
            result["business_date"],
            self.today.isoformat(),
        )

        generated_at = datetime.fromisoformat(
            result["generated_at"],
        )

        self.assertIsNotNone(
            generated_at.tzinfo,
        )

    def test_monetary_amounts_are_six_decimal_strings(self):

        self.post_revenue("125.75")

        self.authenticate()

        result = self.get_dashboard()

        financial = result["sections"]["financial"]

        row = financial["currencies"][0]

        self.assertEqual(
            row["total_revenue"],
            "125.750000",
        )

        self.assertEqual(
            row["closing_cash"],
            "125.750000",
        )

        self.assertEqual(
            row["total_expenses"],
            "0.000000",
        )

    def test_financial_trend_matches_daily_summary(self):

        self.post_revenue("500")

        self.authenticate()

        result = self.get_dashboard()

        sections = result["sections"]

        summary = sections["financial"]["currencies"][0]

        trend = sections[
            "financial_trend"
        ]["currencies"][0]["days"]

        self.assertEqual(len(trend), 7)

        self.assertEqual(
            trend[-1]["net_profit"],
            summary["net_profit"],
        )

    def test_large_decimal_precision_is_preserved(self):

        result = serialize_dashboard_value({

            "amount": D("9007199254740993.123456"),

            "negative": D("-50.25"),

            "zero": D("0"),
        })

        self.assertEqual(
            result["amount"],
            "9007199254740993.123456",
        )

        self.assertEqual(
            result["negative"],
            "-50.250000",
        )

        self.assertEqual(
            result["zero"],
            "0.000000",
        )

    def test_nested_uuid_and_date_serialization(self):

        reference = uuid4()

        result = serialize_dashboard_value({

            "records": [

                {
                    "reference": reference,
                    "date": date(2026, 12, 25),
                    "amount": D("100"),
                },
            ],
        })

        self.assertEqual(
            result["records"][0],
            {
                "reference": str(reference),
                "date": "2026-12-25",
                "amount": "100.000000",
            },
        )

    def test_dashboard_uses_read_only_repeatable_read(self):

        def inspect_snapshot(**arguments):

            with connection.cursor() as cursor:

                cursor.execute(
                    "SHOW transaction_isolation"
                )

                self.assertEqual(
                    cursor.fetchone()[0],
                    "repeatable read",
                )

                cursor.execute(
                    "SHOW transaction_read_only"
                )

                self.assertEqual(
                    cursor.fetchone()[0],
                    "on",
                )

            return get_treasury_summary(
                **arguments,
            )

        self.authenticate()

        with patch(
            "apps.dashboard.views.get_treasury_summary",
            side_effect=inspect_snapshot,
        ):

            self.get_dashboard()

    def test_concurrent_commit_does_not_change_snapshot(self):

        def insert_currency():

            try:

                Currency.objects.create(
                    code="USD",
                    name_en="US Dollar",
                    name_fa="Dollar",
                    decimal_places=2,
                )

            finally:

                connections["default"].close()

        def treasury_with_concurrent_write(**arguments):

            result = get_treasury_summary(
                **arguments,
            )

            with ThreadPoolExecutor(
                max_workers=1,
            ) as executor:

                executor.submit(
                    insert_currency,
                ).result(timeout=15)

            return result

        self.authenticate()

        with patch(
            "apps.dashboard.views.get_treasury_summary",
            side_effect=treasury_with_concurrent_write,
        ):

            result = self.get_dashboard()

        self.assertTrue(
            Currency.objects.filter(code="USD").exists()
        )

        for section in (
            "financial",
            "financial_trend",
        ):

            codes = [
                row["currency"]
                for row in result[
                    "sections"
                ][section]["currencies"]
            ]

            self.assertEqual(
                codes,
                ["AFN"],
            )

    def test_database_error_does_not_expose_private_information(self):

        self.authenticate()

        with patch(
            "apps.dashboard.views.get_treasury_summary",
            side_effect=DatabaseError(
                "PRIVATE DATABASE INFORMATION"
            ),
        ):

            response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            500,
        )

        self.assertNotIn(
            "PRIVATE DATABASE INFORMATION",
            response.content.decode(),
        )

        self.assertEqual(
            response.json()["detail"],
            "Unable to load the dashboard.",
        )

    def test_temporary_database_conflict_returns_503(self):

        self.authenticate()

        cause = RuntimeError(
            "PRIVATE DATABASE INFORMATION"
        )

        cause.sqlstate = "40001"

        error = OperationalError(
            "Temporary database error"
        )

        error.__cause__ = cause

        with patch(
            "apps.dashboard.views.get_treasury_summary",
            side_effect=error,
        ):

            response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            503,
        )

        self.assertNotIn(
            "PRIVATE DATABASE INFORMATION",
            response.content.decode(),
        )

    def test_dashboard_snapshot_rejects_database_writes(self):

        def attempt_write(**arguments):

            Currency.objects.create(
                code="EUR",
                name_en="Euro",
                name_fa="Euro",
                decimal_places=2,
            )

            return get_treasury_summary(
                **arguments,
            )

        self.authenticate()

        with patch(
            "apps.dashboard.views.get_treasury_summary",
            side_effect=attempt_write,
        ):

            response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            500,
        )

        self.assertFalse(
            Currency.objects.filter(code="EUR").exists()
        )

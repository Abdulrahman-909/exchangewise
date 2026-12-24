from datetime import timedelta
from unittest.mock import patch

from django.db import OperationalError
from django.urls import reverse
from django.utils import timezone

from rest_framework import status

from apps.accounting import test_api as fixtures

from apps.accounting.models import (
    JournalEntry,
    JournalEntryLine,
)

from apps.accounting.services.posting import (
    post_journal_entry,
)


class GeneralLedgerAPITests(
    fixtures.AccountingAPIFixtures
):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.today = timezone.localdate()

        cls.yesterday = (
            cls.today - timedelta(days=1)
        )

        cls.first_entry = post_journal_entry(

            user=cls.owner,

            entry_date=cls.yesterday,

            description="Ledger opening test",

            source_type="manual",

            source_reference="LEDGER-API-001",

            lines=[

                {
                    "account_id": cls.cash.pk,
                    "debit": "1000.00",
                    "credit": "0",
                },

                {
                    "account_id": cls.capital.pk,
                    "debit": "0",
                    "credit": "1000.00",
                },
            ],
        )

        cls.second_entry = post_journal_entry(

            user=cls.owner,

            entry_date=cls.today,

            description="Ledger movement test",

            source_type="manual",

            source_reference="LEDGER-API-002",

            lines=[

                {
                    "account_id": cls.capital.pk,
                    "debit": "250.00",
                    "credit": "0",
                },

                {
                    "account_id": cls.cash.pk,
                    "debit": "0",
                    "credit": "250.00",
                },
            ],
        )


    def statement_url(self, account=None):

        return reverse(

            "accounting:account-statement",

            kwargs={

                "pk":
                    account.pk
                    if account is not None
                    else self.cash.pk,
            },
        )


    def test_authorized_roles_can_read_statement(self):

        for user in (

            self.owner,

            self.manager,

            self.accountant,

        ):

            with self.subTest(role=user.role):

                self.client.force_authenticate(user=user)

                response = self.client.get(
                    self.statement_url(),
                )

                self.assertEqual(

                    response.status_code,

                    status.HTTP_200_OK,

                    response.data,
                )


    def test_unauthorized_roles_cannot_read_statement(self):

        for user in (

            self.cashier,

            self.viewer,

            self.inactive_user,

            None,

        ):

            with self.subTest(user=user):

                self.client.force_authenticate(user=user)

                response = self.client.get(
                    self.statement_url(),
                )

                self.assertEqual(

                    response.status_code,

                    status.HTTP_403_FORBIDDEN,
                )


    def test_statement_returns_expected_totals(self):

        response = self.client.get(
            self.statement_url(),
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["account_id"],
            self.cash.pk,
        )

        self.assertEqual(
            response.data["opening_balance"],
            "0.000000",
        )

        self.assertEqual(
            response.data["total_debit"],
            "1000.000000",
        )

        self.assertEqual(
            response.data["total_credit"],
            "250.000000",
        )

        self.assertEqual(
            response.data["closing_balance"],
            "750.000000",
        )

        self.assertEqual(
            response.data["count"],
            2,
        )


    def test_statement_returns_running_balances(self):

        response = self.client.get(
            self.statement_url(),
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            [
                row["running_balance"]
                for row in response.data["results"]
            ],

            [
                "1000.000000",
                "750.000000",
            ],
        )


    def test_statement_returns_journal_metadata(self):

        response = self.client.get(
            self.statement_url(),
        )

        self.assertEqual(response.status_code, 200)

        row = response.data["results"][0]

        self.assertEqual(
            row["journal_id"],
            self.first_entry.pk,
        )

        self.assertEqual(
            row["journal_number"],
            self.first_entry.entry_number,
        )

        self.assertEqual(
            row["journal_status"],
            "posted",
        )

        self.assertEqual(
            row["source_reference"],
            "LEDGER-API-001",
        )

        self.assertEqual(
            row["source_type"],
            "manual",
        )


    def test_date_range_returns_opening_balance(self):

        response = self.client.get(

            self.statement_url(),

            {

                "date_from": self.today.isoformat(),

                "date_to": self.today.isoformat(),
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["opening_balance"],
            "1000.000000",
        )

        self.assertEqual(
            response.data["total_debit"],
            "0.000000",
        )

        self.assertEqual(
            response.data["total_credit"],
            "250.000000",
        )

        self.assertEqual(
            response.data["closing_balance"],
            "750.000000",
        )

        self.assertEqual(
            response.data["count"],
            1,
        )


    def test_pagination_preserves_period_totals(self):

        first = self.client.get(

            self.statement_url(),

            {
                "page": 1,
                "page_size": 1,
            },
        )

        second = self.client.get(

            self.statement_url(),

            {
                "page": 2,
                "page_size": 1,
            },
        )

        self.assertEqual(first.status_code, 200)

        self.assertEqual(second.status_code, 200)

        self.assertEqual(
            first.data["total_pages"],
            2,
        )

        self.assertTrue(
            first.data["has_next"],
        )

        self.assertTrue(
            second.data["has_previous"],
        )

        self.assertFalse(
            second.data["has_next"],
        )

        self.assertEqual(
            len(second.data["results"]),
            1,
        )

        self.assertEqual(
            second.data["results"][0]["running_balance"],
            "750.000000",
        )

        self.assertEqual(
            first.data["closing_balance"],
            second.data["closing_balance"],
        )


    def test_empty_account_returns_zero(self):

        response = self.client.get(

            self.statement_url(self.usd_cash),
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["currency"],
            "USD",
        )

        self.assertEqual(
            response.data["results"],
            [],
        )

        self.assertEqual(
            response.data["closing_balance"],
            "0.000000",
        )


    def test_inactive_account_history_remains_available(self):

        response = self.client.get(

            self.statement_url(
                self.inactive_account,
            ),
        )

        self.assertEqual(response.status_code, 200)


    def test_nonpostable_account_is_rejected(self):

        response = self.client.get(

            self.statement_url(
                self.group_account,
            ),
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_missing_account_returns_not_found(self):

        response = self.client.get(

            reverse(

                "accounting:account-statement",

                kwargs={
                    "pk": 999999999,
                },
            ),
        )

        self.assertEqual(
            response.status_code,
            404,
        )


    def test_invalid_date_filters_are_rejected(self):

        for filters in (

            {"date_from": "invalid-date"},

            {"date_to": "2026-02-30"},

            {

                "date_from": self.today.isoformat(),

                "date_to": self.yesterday.isoformat(),
            },

        ):

            with self.subTest(filters=filters):

                response = self.client.get(

                    self.statement_url(),

                    filters,
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_invalid_pagination_is_rejected(self):

        for filters in (

            {"page": 0},

            {"page": -1},

            {"page": "invalid"},

            {"page": 1.5},

            {"page_size": 0},

            {"page_size": 101},

        ):

            with self.subTest(filters=filters):

                response = self.client.get(

                    self.statement_url(),

                    filters,
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_statement_endpoint_is_read_only(self):

        before_entries = (
            JournalEntry.objects.count()
        )

        before_lines = (
            JournalEntryLine.objects.count()
        )

        for method in (

            self.client.post,

            self.client.put,

            self.client.patch,

            self.client.delete,

        ):

            response = method(
                self.statement_url(),
            )

            self.assertEqual(
                response.status_code,
                405,
            )

        self.assertEqual(

            JournalEntry.objects.count(),

            before_entries,
        )

        self.assertEqual(

            JournalEntryLine.objects.count(),

            before_lines,
        )


    def test_temporary_database_conflict_returns_503(self):

        cause = Exception(
            "PRIVATE DATABASE INFORMATION",
        )

        cause.sqlstate = "40P01"

        error = OperationalError(
            "Temporary database conflict",
        )

        error.__cause__ = cause

        with patch(

            "apps.accounting.ledger_views.get_account_statement",

            side_effect=error,

        ):

            response = self.client.get(
                self.statement_url(),
            )

        self.assertEqual(
            response.status_code,
            503,
        )

        self.assertEqual(
            response.data["code"],
            "database_conflict",
        )

        self.assertEqual(
            response["Retry-After"],
            "1",
        )

        self.assertNotIn(

            "PRIVATE DATABASE INFORMATION",

            str(response.data),
        )


    def test_unexpected_database_error_is_sanitized(self):

        error = OperationalError(
            "PRIVATE DATABASE INFORMATION",
        )

        with patch(

            "apps.accounting.ledger_views.get_account_statement",

            side_effect=error,

        ):

            response = self.client.get(
                self.statement_url(),
            )

        self.assertEqual(
            response.status_code,
            500,
        )

        self.assertEqual(
            response.data["code"],
            "database_error",
        )

        self.assertNotIn(

            "PRIVATE DATABASE INFORMATION",

            str(response.data),
        )

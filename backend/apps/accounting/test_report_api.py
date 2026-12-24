from datetime import timedelta
from unittest.mock import patch

from django.db import OperationalError
from django.urls import reverse
from django.utils import timezone

from apps.accounting import test_api as fixtures

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)

from apps.accounting.services.posting import post_journal_entry


class FinancialReportsAPITests(
    fixtures.AccountingAPIFixtures
):

    report_names = (
        "report-trial-balance",
        "report-profit-and-loss",
        "report-balance-sheet",
        "report-daily",
    )


    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.today = timezone.localdate()

        cls.yesterday = (
            cls.today - timedelta(days=1)
        )

        cls.cash_group = Account.objects.create(
            code="1100",
            name_en="Cash",
            name_fa="Cash",
            account_type="asset",
            is_postable=False,
        )

        cls.cash.parent = cls.cash_group

        cls.cash.save(
            update_fields=["parent"],
        )

        cls.revenue = Account.objects.create(
            code="API-REVENUE-AFN",
            name_en="API Revenue",
            name_fa="API Revenue",
            account_type="revenue",
            currency=cls.afn,
            is_postable=True,
        )

        cls.expense = Account.objects.create(
            code="API-EXPENSE-AFN",
            name_en="API Expense",
            name_fa="API Expense",
            account_type="expense",
            currency=cls.afn,
            is_postable=True,
        )

        cls.post(
            cls.cash,
            cls.capital,
            "1000",
            cls.yesterday,
        )

        cls.post(
            cls.cash,
            cls.revenue,
            "200",
            cls.today,
        )

        cls.post(
            cls.expense,
            cls.cash,
            "80",
            cls.today,
        )


    @classmethod
    def post(
        cls,
        debit_account,
        credit_account,
        amount,
        entry_date,
    ):

        return post_journal_entry(
            user=cls.owner,
            description="Financial report API test",
            entry_date=entry_date,
            lines=[
                {
                    "account_id": debit_account.pk,
                    "debit": amount,
                },
                {
                    "account_id": credit_account.pk,
                    "credit": amount,
                },
            ],
        )


    def report_url(self, name):

        return reverse(
            f"accounting:{name}",
        )


    def report_filters(self, name):

        filters = {
            "currency_code": "AFN",
        }

        if name == "report-profit-and-loss":

            filters.update({
                "date_from": self.today.isoformat(),
                "date_to": self.today.isoformat(),
            })

        elif name == "report-daily":

            filters["report_date"] = (
                self.today.isoformat()
            )

        else:

            filters["as_of"] = (
                self.today.isoformat()
            )

        return filters


    def get_report(self, name, **overrides):

        filters = self.report_filters(name)

        filters.update(overrides)

        return self.client.get(
            self.report_url(name),
            filters,
        )


    def test_authorized_roles_can_access_all_reports(self):

        for user in (
            self.owner,
            self.manager,
            self.accountant,
        ):

            self.client.force_authenticate(
                user=user,
            )

            for name in self.report_names:

                with self.subTest(
                    role=user.role,
                    report=name,
                ):

                    response = self.get_report(name)

                    self.assertEqual(
                        response.status_code,
                        200,
                        response.data,
                    )


    def test_unauthorized_roles_cannot_access_reports(self):

        for user in (
            self.cashier,
            self.viewer,
            self.inactive_user,
            None,
        ):

            self.client.force_authenticate(
                user=user,
            )

            for name in self.report_names:

                with self.subTest(
                    user=user,
                    report=name,
                ):

                    response = self.get_report(name)

                    self.assertEqual(
                        response.status_code,
                        403,
                    )


    def test_trial_balance_response(self):

        response = self.get_report(
            "report-trial-balance",
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        data = response.json()

        report = data["currencies"][0]

        self.assertEqual(
            data["report_type"],
            "trial_balance",
        )

        self.assertEqual(
            report["total_posted_debit"],
            "1280.000000",
        )

        self.assertEqual(
            report["total_posted_credit"],
            "1280.000000",
        )

        self.assertEqual(
            report["total_debit_balance"],
            "1200.000000",
        )

        self.assertEqual(
            report["total_credit_balance"],
            "1200.000000",
        )

        self.assertTrue(data["is_balanced"])


    def test_profit_and_loss_response(self):

        response = self.get_report(
            "report-profit-and-loss",
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        report = response.json()["currencies"][0]

        self.assertEqual(
            report["total_revenue"],
            "200.000000",
        )

        self.assertEqual(
            report["total_expenses"],
            "80.000000",
        )

        self.assertEqual(
            report["net_profit"],
            "120.000000",
        )

        self.assertEqual(
            report["result"],
            "profit",
        )


    def test_balance_sheet_response(self):

        response = self.get_report(
            "report-balance-sheet",
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        report = response.json()["currencies"][0]

        self.assertEqual(
            report["total_assets"],
            "1120.000000",
        )

        self.assertEqual(
            report["recorded_equity"],
            "1000.000000",
        )

        self.assertEqual(
            report["unclosed_earnings"],
            "120.000000",
        )

        self.assertEqual(
            report["total_equity"],
            "1120.000000",
        )

        self.assertTrue(report["is_balanced"])


    def test_daily_report_response(self):

        response = self.get_report(
            "report-daily",
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        report = response.json()["currencies"][0]

        self.assertEqual(
            report["opening_cash"],
            "1000.000000",
        )

        self.assertEqual(
            report["cash_debit"],
            "200.000000",
        )

        self.assertEqual(
            report["cash_credit"],
            "80.000000",
        )

        self.assertEqual(
            report["closing_cash"],
            "1120.000000",
        )

        self.assertEqual(
            report["net_profit"],
            "120.000000",
        )

        self.assertEqual(
            report["difference"],
            "0.000000",
        )


    def test_historical_financial_reports(self):

        response = self.get_report(
            "report-balance-sheet",
            as_of=self.yesterday.isoformat(),
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        report = response.data["currencies"][0]

        self.assertEqual(
            report["total_assets"],
            "1000.000000",
        )

        self.assertEqual(
            report["unclosed_earnings"],
            "0.000000",
        )


    def test_default_report_dates(self):

        for name in (
            "report-trial-balance",
            "report-balance-sheet",
            "report-daily",
        ):

            with self.subTest(report=name):

                response = self.client.get(
                    self.report_url(name),
                    {"currency_code": "AFN"},
                )

                self.assertEqual(
                    response.status_code,
                    200,
                    response.data,
                )

                date_field = (
                    "report_date"
                    if name == "report-daily"
                    else "as_of"
                )

                self.assertEqual(
                    response.data[date_field],
                    self.today.isoformat(),
                )

        response = self.client.get(
            self.report_url("report-profit-and-loss"),
            {
                "date_from":
                    self.today.isoformat(),
            },
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertEqual(
            response.data["date_to"],
            self.today.isoformat(),
        )


    def test_currencies_remain_separate(self):

        for name in self.report_names:

            filters = self.report_filters(name)

            filters.pop("currency_code")

            response = self.client.get(
                self.report_url(name),
                filters,
            )

            self.assertEqual(
                response.status_code,
                200,
            )

            self.assertEqual(
                response.data["currency_count"],
                2,
            )

            currencies = {
                row["currency"]
                for row in response.data["currencies"]
            }

            self.assertEqual(
                currencies,
                {"AFN", "USD"},
            )

            self.assertIsNone(
                response.data["currency_code"],
            )


    def test_include_empty_parameter(self):

        default = self.get_report(
            "report-trial-balance",
        )

        complete = self.get_report(
            "report-trial-balance",
            include_empty="true",
        )

        self.assertEqual(
            default.status_code,
            200,
        )

        self.assertEqual(
            complete.status_code,
            200,
        )

        self.assertFalse(
            default.data["include_empty"],
        )

        self.assertTrue(
            complete.data["include_empty"],
        )

        self.assertGreater(
            complete.data["currencies"][0]["account_count"],
            default.data["currencies"][0]["account_count"],
        )


    def test_unknown_currency_is_rejected(self):

        for name in self.report_names:

            with self.subTest(report=name):

                response = self.get_report(
                    name,
                    currency_code="ZZZ",
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_invalid_currency_format_is_rejected(self):

        for currency in (
            "afn",
            "AFNN",
            "123",
            " AFN ",
        ):

            response = self.get_report(
                "report-trial-balance",
                currency_code=currency,
            )

            self.assertEqual(
                response.status_code,
                400,
            )


    def test_invalid_report_dates_are_rejected(self):

        parameters = {
            "report-trial-balance": "as_of",
            "report-profit-and-loss": "date_from",
            "report-balance-sheet": "as_of",
            "report-daily": "report_date",
        }

        for name, field in parameters.items():

            with self.subTest(report=name):

                response = self.get_report(
                    name,
                    **{field: "invalid-date"},
                )

                self.assertEqual(
                    response.status_code,
                    400,
                )


    def test_future_report_dates_are_rejected(self):

        future = (
            self.today + timedelta(days=1)
        ).isoformat()

        parameters = {
            "report-trial-balance": "as_of",
            "report-profit-and-loss": "date_to",
            "report-balance-sheet": "as_of",
            "report-daily": "report_date",
        }

        for name, field in parameters.items():

            response = self.get_report(
                name,
                **{field: future},
            )

            self.assertEqual(
                response.status_code,
                400,
            )


    def test_profit_loss_requires_start_date(self):

        response = self.client.get(
            self.report_url(
                "report-profit-and-loss",
            ),
            {
                "currency_code": "AFN",
            },
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertIn(
            "date_from",
            response.data,
        )


    def test_inverted_report_period_is_rejected(self):

        response = self.get_report(
            "report-profit-and-loss",
            date_from=self.today.isoformat(),
            date_to=self.yesterday.isoformat(),
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_unknown_parameters_are_rejected(self):

        for name in self.report_names:

            response = self.get_report(
                name,
                unsupported_parameter="test",
            )

            self.assertEqual(
                response.status_code,
                400,
            )

            self.assertIn(
                "unsupported_parameter",
                response.data,
            )


    def test_repeated_parameters_are_rejected(self):

        url = self.report_url(
            "report-trial-balance",
        )

        response = self.client.get(
            url + "?currency_code=AFN&currency_code=USD",
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertIn(
            "currency_code",
            response.data,
        )


    def test_invalid_boolean_is_rejected(self):

        response = self.get_report(
            "report-trial-balance",
            include_empty="not-a-boolean",
        )

        self.assertEqual(
            response.status_code,
            400,
        )


    def test_financial_responses_disable_http_caching(self):

        for name in self.report_names:

            response = self.get_report(name)

            self.assertEqual(
                response.status_code,
                200,
            )

            self.assertIn(
                "no-store",
                response["Cache-Control"],
            )


    def test_report_endpoints_reject_write_methods(self):

        before_entries = (
            JournalEntry.objects.count()
        )

        before_lines = (
            JournalEntryLine.objects.count()
        )

        for name in self.report_names:

            for method in (
                self.client.post,
                self.client.put,
                self.client.patch,
                self.client.delete,
            ):

                response = method(
                    self.report_url(name),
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


    def test_get_requests_do_not_create_records(self):

        before_entries = (
            JournalEntry.objects.count()
        )

        before_lines = (
            JournalEntryLine.objects.count()
        )

        for name in self.report_names:

            response = self.get_report(name)

            self.assertEqual(
                response.status_code,
                200,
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
            "apps.accounting.report_views.get_trial_balance",
            side_effect=error,
        ):

            response = self.get_report(
                "report-trial-balance",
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

        with patch(
            "apps.accounting.report_views.get_balance_sheet",
            side_effect=OperationalError(
                "PRIVATE DATABASE INFORMATION",
            ),
        ):

            response = self.get_report(
                "report-balance-sheet",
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

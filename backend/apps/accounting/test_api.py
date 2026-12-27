from decimal import Decimal
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from apps.currencies.models import Currency

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
    JournalSequence,
)

from apps.accounting.services.posting import (
    post_journal_entry,
)

from apps.accounting.services.balances import (
    get_account_balance,
)


User = get_user_model()


class AccountingAPIFixtures(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.owner = User.objects.create_user(
            username="api_owner",
            password="TestPassword123!",
            role="owner",
        )

        cls.manager = User.objects.create_user(
            username="api_manager",
            password="TestPassword123!",
            role="manager",
        )

        cls.accountant = User.objects.create_user(
            username="api_accountant",
            password="TestPassword123!",
            role="accountant",
        )

        cls.cashier = User.objects.create_user(
            username="api_cashier",
            password="TestPassword123!",
            role="cashier",
        )

        cls.viewer = User.objects.create_user(
            username="api_viewer",
            password="TestPassword123!",
            role="viewer",
        )

        cls.inactive_user = User.objects.create_user(
            username="api_inactive",
            password="TestPassword123!",
            role="owner",
            is_active=False,
        )

        cls.afn, _ = Currency.objects.get_or_create(
            code="AFN",
            defaults={
                "name_en": "Afghani",
                "name_fa": "AFN",
                "symbol": "AFN",
                "decimal_places": 2,
                "is_active": True,
            },
        )

        cls.usd, _ = Currency.objects.get_or_create(
            code="USD",
            defaults={
                "name_en": "US Dollar",
                "name_fa": "USD",
                "symbol": "$",
                "decimal_places": 2,
                "is_active": True,
            },
        )

        cls.cash = Account.objects.create(
            code="API-CASH-AFN",
            name_en="API Cash AFN",
            name_fa="API Cash AFN",
            account_type=Account.AccountType.ASSET,
            currency=cls.afn,
            is_postable=True,
            is_active=True,
        )

        cls.capital = Account.objects.create(
            code="API-CAPITAL-AFN",
            name_en="API Capital AFN",
            name_fa="API Capital AFN",
            account_type=Account.AccountType.EQUITY,
            currency=cls.afn,
            is_postable=True,
            is_active=True,
        )

        cls.usd_cash = Account.objects.create(
            code="API-CASH-USD",
            name_en="API Cash USD",
            name_fa="API Cash USD",
            account_type=Account.AccountType.ASSET,
            currency=cls.usd,
            is_postable=True,
            is_active=True,
        )

        cls.inactive_account = Account.objects.create(
            code="API-INACTIVE-AFN",
            name_en="API Inactive Account",
            name_fa="API Inactive Account",
            account_type=Account.AccountType.ASSET,
            currency=cls.afn,
            is_postable=True,
            is_active=False,
        )

        cls.group_account = Account.objects.create(
            code="API-ASSETS",
            name_en="API Assets",
            name_fa="API Assets",
            account_type=Account.AccountType.ASSET,
            is_postable=False,
            is_active=True,
        )

    def setUp(self):

        self.client.force_authenticate(
            user=self.owner,
        )

        self.accounts_url = reverse(
            "accounting:account-list",
        )

        self.balances_url = reverse(
            "accounting:balance-list",
        )

        self.journals_url = reverse(
            "accounting:journal-list-create",
        )

    def make_payload(
        self,
        reference="API-TEST-001",
        amount="1000.00",
    ):

        return {
            "entry_date": timezone.localdate().isoformat(),
            "description": "API journal test",
            "source_type": "manual",
            "source_reference": reference,
            "lines": [
                {
                    "account_id": self.cash.pk,
                    "debit": amount,
                    "credit": "0",
                    "description": "Cash debit",
                },
                {
                    "account_id": self.capital.pk,
                    "debit": "0",
                    "credit": amount,
                    "description": "Capital credit",
                },
            ],
        }


class AccountingAPIFixtureTests(
    AccountingAPIFixtures
):

    def test_fixture_setup(self):

        self.assertEqual(
            self.owner.role,
            "owner",
        )

        self.assertEqual(
            self.cash.currency.code,
            "AFN",
        )

        self.assertTrue(
            self.cash.is_postable,
        )

        self.assertFalse(
            self.inactive_account.is_active,
        )

        self.assertFalse(
            self.group_account.is_postable,
        )

    def test_authenticated_owner_can_access_accounts(self):

        response = self.client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )


class AccountingAPIPermissionTests(
    AccountingAPIFixtures
):

    def get_read_urls(self):

        return [
            self.accounts_url,

            reverse(
                "accounting:account-detail",
                kwargs={"pk": self.cash.pk},
            ),

            reverse(
                "accounting:account-balance",
                kwargs={"pk": self.cash.pk},
            ),

            self.balances_url,

            self.journals_url,
        ]

    def assert_read_access(self, user, expected_status):

        self.client.force_authenticate(
            user=user,
        )

        for url in self.get_read_urls():

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    expected_status,
                )

    def assert_write_denied(self, user):

        self.client.force_authenticate(
            user=user,
        )

        before_entries = JournalEntry.objects.count()
        before_lines = JournalEntryLine.objects.count()
        before_sequences = list(
            JournalSequence.objects.values_list(
                "year",
                "last_number",
            ).order_by("year")
        )

        response = self.client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            JournalEntry.objects.count(),
            before_entries,
        )

        self.assertEqual(
            JournalEntryLine.objects.count(),
            before_lines,
        )

        self.assertEqual(
            list(
                JournalSequence.objects.values_list(
                    "year",
                    "last_number",
                ).order_by("year")
            ),
            before_sequences,
        )

    def test_owner_can_read_accounting(self):

        self.assert_read_access(
            self.owner,
            status.HTTP_200_OK,
        )

    def test_manager_can_read_accounting(self):

        self.assert_read_access(
            self.manager,
            status.HTTP_200_OK,
        )

    def test_accountant_can_read_accounting(self):

        self.assert_read_access(
            self.accountant,
            status.HTTP_200_OK,
        )

    def test_cashier_cannot_read_accounting(self):

        self.assert_read_access(
            self.cashier,
            status.HTTP_403_FORBIDDEN,
        )

    def test_viewer_cannot_read_accounting(self):

        self.assert_read_access(
            self.viewer,
            status.HTTP_403_FORBIDDEN,
        )

    def test_inactive_user_cannot_read_accounting(self):

        self.assert_read_access(
            self.inactive_user,
            status.HTTP_403_FORBIDDEN,
        )

    def test_anonymous_user_cannot_read_accounting(self):

        self.assert_read_access(
            None,
            status.HTTP_403_FORBIDDEN,
        )

    def test_cashier_cannot_post_journal(self):

        self.assert_write_denied(
            self.cashier,
        )

    def test_viewer_cannot_post_journal(self):

        self.assert_write_denied(
            self.viewer,
        )

    def test_inactive_user_cannot_post_journal(self):

        self.assert_write_denied(
            self.inactive_user,
        )

    def test_anonymous_user_cannot_post_journal(self):

        self.assert_write_denied(None)

    def test_authorized_roles_can_post_journals(self):

        for user in (
            self.owner,
            self.manager,
            self.accountant,
        ):

            with self.subTest(role=user.role):

                self.client.force_authenticate(
                    user=user,
                )

                response = self.client.post(
                    self.journals_url,
                    self.make_payload(
                        reference=f"ROLE-{user.role}",
                    ),
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                    response.data,
                )

                entry = JournalEntry.objects.get(
                    pk=response.data["id"],
                )

                self.assertEqual(
                    entry.created_by_id,
                    user.pk,
                )

                self.assertEqual(
                    entry.posted_by_id,
                    user.pk,
                )

                self.assertEqual(
                    entry.status,
                    JournalEntry.Status.POSTED,
                )

    def test_unauthorized_roles_cannot_reverse_journal(self):

        response = self.client.post(
            self.journals_url,
            self.make_payload(
                reference="REVERSE-PERMISSION",
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        entry_id = response.data["id"]

        url = reverse(
            "accounting:journal-reverse",
            kwargs={"pk": entry_id},
        )

        before_entries = JournalEntry.objects.count()

        for user in (
            self.cashier,
            self.viewer,
            self.inactive_user,
            None,
        ):

            with self.subTest(user=user):

                self.client.force_authenticate(
                    user=user,
                )

                response = self.client.post(
                    url,
                    {"reason": "Permission test"},
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )

                entry = JournalEntry.objects.get(
                    pk=entry_id,
                )

                self.assertEqual(
                    entry.status,
                    JournalEntry.Status.POSTED,
                )

                self.assertEqual(
                    JournalEntry.objects.count(),
                    before_entries,
                )


class AccountAPITests(AccountingAPIFixtures):

    def test_account_list_returns_paginated_results(self):

        response = self.client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("count", response.data)
        self.assertIn("next", response.data)
        self.assertIn("previous", response.data)
        self.assertIn("results", response.data)

        self.assertEqual(
            response.data["count"],
            Account.objects.count(),
        )

        self.assertLessEqual(
            len(response.data["results"]),
            25,
        )

    def test_account_detail_returns_correct_data(self):

        url = reverse(
            "accounting:account-detail",
            kwargs={"pk": self.cash.pk},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.cash.pk,
        )

        self.assertEqual(
            response.data["code"],
            self.cash.code,
        )

        self.assertEqual(
            response.data["currency_code"],
            "AFN",
        )

        self.assertEqual(
            response.data["normal_balance"],
            "debit",
        )

        self.assertTrue(
            response.data["is_postable"],
        )

    def test_equity_account_has_credit_normal_balance(self):

        url = reverse(
            "accounting:account-detail",
            kwargs={"pk": self.capital.pk},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["normal_balance"],
            "credit",
        )

    def test_group_account_can_have_null_currency(self):

        url = reverse(
            "accounting:account-detail",
            kwargs={"pk": self.group_account.pk},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIsNone(
            response.data["currency"],
        )

        self.assertIsNone(
            response.data["currency_code"],
        )

        self.assertFalse(
            response.data["is_postable"],
        )

    def test_missing_account_returns_404(self):

        missing_id = (
            Account.objects.order_by("-pk")
            .first().pk + 100000
        )

        url = reverse(
            "accounting:account-detail",
            kwargs={"pk": missing_id},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_search_by_account_code(self):

        response = self.client.get(
            self.accounts_url,
            {"search": self.cash.code},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            1,
        )

        self.assertEqual(
            response.data["results"][0]["id"],
            self.cash.pk,
        )

    def test_search_by_account_name(self):

        response = self.client.get(
            self.accounts_url,
            {"search": "API Cash AFN"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        ids = [
            item["id"]
            for item in response.data["results"]
        ]

        self.assertIn(self.cash.pk, ids)

        self.assertNotIn(
            self.capital.pk,
            ids,
        )

    def test_filter_by_account_type(self):

        response = self.client.get(
            self.accounts_url,
            {"account_type": "asset"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertGreater(
            response.data["count"],
            0,
        )

        self.assertEqual(
            response.data["count"],
            Account.objects.filter(
                account_type="asset",
            ).count(),
        )

        for item in response.data["results"]:

            self.assertEqual(
                item["account_type"],
                "asset",
            )

    def test_filter_by_currency(self):

        response = self.client.get(
            self.accounts_url,
            {"currency": self.afn.pk},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertGreater(
            response.data["count"],
            0,
        )

        self.assertEqual(
            response.data["count"],
            Account.objects.filter(
                currency=self.afn,
            ).count(),
        )

        for item in response.data["results"]:

            self.assertEqual(
                item["currency_code"],
                "AFN",
            )

    def test_filter_active_accounts(self):

        response = self.client.get(
            self.accounts_url,
            {"is_active": "true"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            Account.objects.filter(
                is_active=True,
            ).count(),
        )

        for item in response.data["results"]:

            self.assertTrue(
                item["is_active"],
            )

    def test_filter_inactive_accounts(self):

        response = self.client.get(
            self.accounts_url,
            {"is_active": "false"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        ids = [
            item["id"]
            for item in response.data["results"]
        ]

        self.assertIn(
            self.inactive_account.pk,
            ids,
        )

        for item in response.data["results"]:

            self.assertFalse(
                item["is_active"],
            )

    def test_filter_postable_accounts(self):

        response = self.client.get(
            self.accounts_url,
            {"is_postable": "true"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            Account.objects.filter(
                is_postable=True,
            ).count(),
        )

        for item in response.data["results"]:

            self.assertTrue(
                item["is_postable"],
            )

    def test_filter_non_postable_accounts(self):

        response = self.client.get(
            self.accounts_url,
            {"is_postable": "false"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["count"],
            Account.objects.filter(
                is_postable=False,
            ).count(),
        )

        for item in response.data["results"]:

            self.assertFalse(
                item["is_postable"],
            )

    def test_ordering_by_code_ascending(self):

        response = self.client.get(
            self.accounts_url,
            {"ordering": "code"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        codes = [
            item["code"]
            for item in response.data["results"]
        ]

        expected = list(
            Account.objects.order_by("code")
            .values_list("code", flat=True)[:25]
        )

        self.assertEqual(codes, expected)

    def test_ordering_by_code_descending(self):

        response = self.client.get(
            self.accounts_url,
            {"ordering": "-code"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        codes = [
            item["code"]
            for item in response.data["results"]
        ]

        expected = list(
            Account.objects.order_by("-code")
            .values_list("code", flat=True)[:25]
        )

        self.assertEqual(codes, expected)

    def test_combined_account_filters(self):

        response = self.client.get(
            self.accounts_url,
            {
                "currency": self.afn.pk,
                "account_type": "asset",
                "is_active": "true",
                "is_postable": "true",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertGreater(
            response.data["count"],
            0,
        )

        for item in response.data["results"]:

            self.assertEqual(
                item["currency_code"],
                "AFN",
            )

            self.assertEqual(
                item["account_type"],
                "asset",
            )

            self.assertTrue(
                item["is_active"],
            )

            self.assertTrue(
                item["is_postable"],
            )

    def test_invalid_account_type_returns_400(self):

        response = self.client.get(
            self.accounts_url,
            {"account_type": "invalid"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_account_creation_is_not_allowed(self):

        before = Account.objects.count()

        response = self.client.post(
            self.accounts_url,
            {
                "code": "UNAUTHORIZED-ACCOUNT",
                "name_en": "Unauthorized Account",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.assertEqual(
            Account.objects.count(),
            before,
        )

    def test_account_update_is_not_allowed(self):

        url = reverse(
            "accounting:account-detail",
            kwargs={"pk": self.cash.pk},
        )

        original_name = self.cash.name_en

        for method in (
            self.client.put,
            self.client.patch,
        ):

            response = method(
                url,
                {"name_en": "Modified Account"},
                format="json",
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_405_METHOD_NOT_ALLOWED,
            )

        self.cash.refresh_from_db()

        self.assertEqual(
            self.cash.name_en,
            original_name,
        )

    def test_account_deletion_is_not_allowed(self):

        url = reverse(
            "accounting:account-detail",
            kwargs={"pk": self.cash.pk},
        )

        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        self.assertTrue(
            Account.objects.filter(
                pk=self.cash.pk,
            ).exists(),
        )


class BalanceAPITests(AccountingAPIFixtures):

    def get_balance_url(self, account):

        return reverse(
            "accounting:account-balance",
            kwargs={"pk": account.pk},
        )

    def create_posted_entry(
        self,
        reference="BALANCE-001",
        amount="1000.00",
        entry_date=None,
        reverse_sides=False,
    ):

        if entry_date is None:
            entry_date = timezone.localdate()

        debit_account = self.cash
        credit_account = self.capital

        if reverse_sides:
            debit_account = self.capital
            credit_account = self.cash

        return post_journal_entry(
            user=self.owner,
            entry_date=entry_date,
            description="Balance API test",
            source_type="manual",
            source_reference=reference,
            lines=[
                {
                    "account_id": debit_account.pk,
                    "debit": amount,
                    "credit": "0",
                },
                {
                    "account_id": credit_account.pk,
                    "debit": "0",
                    "credit": amount,
                },
            ],
        )

    def test_empty_account_has_zero_balance(self):

        response = self.client.get(
            self.get_balance_url(self.cash),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["total_debit"],
            "0.000000",
        )

        self.assertEqual(
            response.data["total_credit"],
            "0.000000",
        )

        self.assertEqual(
            response.data["balance"],
            "0.000000",
        )

    def test_asset_account_balance(self):

        self.create_posted_entry()

        response = self.client.get(
            self.get_balance_url(self.cash),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["total_debit"],
            "1000.000000",
        )

        self.assertEqual(
            response.data["total_credit"],
            "0.000000",
        )

        self.assertEqual(
            response.data["balance"],
            "1000.000000",
        )

    def test_equity_account_balance(self):

        self.create_posted_entry()

        response = self.client.get(
            self.get_balance_url(self.capital),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["normal_balance"],
            "credit",
        )

        self.assertEqual(
            response.data["total_credit"],
            "1000.000000",
        )

        self.assertEqual(
            response.data["balance"],
            "1000.000000",
        )

    def test_multiple_entries_are_aggregated(self):

        self.create_posted_entry(
            reference="AGG-001",
            amount="1000.00",
        )

        self.create_posted_entry(
            reference="AGG-002",
            amount="500.00",
        )

        self.create_posted_entry(
            reference="AGG-003",
            amount="300.00",
            reverse_sides=True,
        )

        response = self.client.get(
            self.get_balance_url(self.cash),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["total_debit"],
            "1500.000000",
        )

        self.assertEqual(
            response.data["total_credit"],
            "300.000000",
        )

        self.assertEqual(
            response.data["balance"],
            "1200.000000",
        )

    def test_negative_balance_is_preserved(self):

        self.create_posted_entry(
            amount="250.00",
            reverse_sides=True,
        )

        response = self.client.get(
            self.get_balance_url(self.cash),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["balance"],
            "-250.000000",
        )

    def test_decimal_precision_is_preserved(self):

        self.create_posted_entry(
            reference="DECIMAL-001",
            amount="0.10",
        )

        self.create_posted_entry(
            reference="DECIMAL-002",
            amount="0.20",
        )

        response = self.client.get(
            self.get_balance_url(self.cash),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIsInstance(
            response.data["balance"],
            str,
        )

        self.assertEqual(
            response.data["balance"],
            "0.300000",
        )

    def test_historical_balance(self):

        yesterday = (
            timezone.localdate()
            - timedelta(days=1)
        )

        self.create_posted_entry(
            reference="HISTORY-001",
            amount="1000.00",
            entry_date=yesterday,
        )

        self.create_posted_entry(
            reference="HISTORY-002",
            amount="500.00",
        )

        response = self.client.get(
            self.get_balance_url(self.cash),
            {"as_of": yesterday.isoformat()},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["balance"],
            "1000.000000",
        )

        self.assertEqual(
            response.data["as_of"],
            yesterday.isoformat(),
        )

    def test_draft_entries_are_excluded(self):

        draft = JournalEntry.objects.create(
            entry_number="API-DRAFT-BALANCE",
            entry_date=timezone.localdate(),
            description="Draft balance test",
            source_type="manual",
            source_reference="DRAFT-BALANCE-001",
            status=JournalEntry.Status.DRAFT,
            created_by=self.owner,
        )

        JournalEntryLine.objects.create(
            journal_entry=draft,
            account=self.cash,
            line_number=1,
            debit=Decimal("500"),
            credit=Decimal("0"),
        )

        JournalEntryLine.objects.create(
            journal_entry=draft,
            account=self.capital,
            line_number=2,
            debit=Decimal("0"),
            credit=Decimal("500"),
        )

        response = self.client.get(
            self.get_balance_url(self.cash),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["balance"],
            "0.000000",
        )

    def test_missing_account_returns_404(self):

        missing_id = (
            Account.objects.order_by("-pk")
            .first().pk + 100000
        )

        url = reverse(
            "accounting:account-balance",
            kwargs={"pk": missing_id},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_non_postable_account_returns_400(self):

        response = self.client.get(
            self.get_balance_url(
                self.group_account,
            ),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_inactive_account_balance_is_accessible(self):

        response = self.client.get(
            self.get_balance_url(
                self.inactive_account,
            ),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["balance"],
            "0.000000",
        )

    def test_balance_list_returns_active_postable_accounts(self):

        response = self.client.get(
            self.balances_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        ids = {
            item["account_id"]
            for item in response.data
        }

        expected = set(
            Account.objects.filter(
                is_active=True,
                is_postable=True,
                currency__isnull=False,
            ).values_list("pk", flat=True)
        )

        self.assertEqual(ids, expected)

        self.assertNotIn(
            self.inactive_account.pk,
            ids,
        )

        self.assertNotIn(
            self.group_account.pk,
            ids,
        )

    def test_balance_list_currency_filter(self):

        response = self.client.get(
            self.balances_url,
            {"currency_code": "AFN"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        ids = {
            item["account_id"]
            for item in response.data
        }

        self.assertIn(self.cash.pk, ids)
        self.assertNotIn(self.usd_cash.pk, ids)

        for item in response.data:

            self.assertEqual(
                item["currency"],
                "AFN",
            )

    def test_balance_list_can_include_inactive_accounts(self):

        response = self.client.get(
            self.balances_url,
            {"include_inactive": "true"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        ids = {
            item["account_id"]
            for item in response.data
        }

        self.assertIn(
            self.inactive_account.pk,
            ids,
        )

        self.assertNotIn(
            self.group_account.pk,
            ids,
        )

    def test_balance_list_historical_filter(self):

        yesterday = (
            timezone.localdate()
            - timedelta(days=1)
        )

        self.create_posted_entry(
            reference="LIST-HISTORY-001",
            amount="700.00",
            entry_date=yesterday,
        )

        self.create_posted_entry(
            reference="LIST-HISTORY-002",
            amount="300.00",
        )

        response = self.client.get(
            self.balances_url,
            {
                "as_of": yesterday.isoformat(),
                "currency_code": "AFN",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        balances = {
            item["account_id"]: item
            for item in response.data
        }

        self.assertEqual(
            balances[self.cash.pk]["balance"],
            "700.000000",
        )

    def test_invalid_balance_date_returns_400(self):

        for url in (
            self.balances_url,
            self.get_balance_url(self.cash),
        ):

            with self.subTest(url=url):

                response = self.client.get(
                    url,
                    {"as_of": "invalid-date"},
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_invalid_currency_code_returns_400(self):

        for code in ("afn", "AFNN", "123"):

            with self.subTest(code=code):

                response = self.client.get(
                    self.balances_url,
                    {"currency_code": code},
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_invalid_include_inactive_returns_400(self):

        response = self.client.get(
            self.balances_url,
            {"include_inactive": "invalid"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_balance_api_matches_service_result(self):

        self.create_posted_entry(
            amount="1234.56",
        )

        response = self.client.get(
            self.get_balance_url(self.cash),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        expected = get_account_balance(
            account_id=self.cash.pk,
        )

        self.assertEqual(
            Decimal(response.data["balance"]),
            expected,
        )

    def test_balance_endpoints_are_read_only(self):

        for url in (
            self.balances_url,
            self.get_balance_url(self.cash),
        ):

            with self.subTest(url=url):

                response = self.client.post(
                    url,
                    {"balance": "999999"},
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_405_METHOD_NOT_ALLOWED,
                )


class JournalReadAPITests(AccountingAPIFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.today = timezone.localdate()
        cls.yesterday = cls.today - timedelta(days=1)

        cls.first_entry = post_journal_entry(
            user=cls.owner,
            entry_date=cls.yesterday,
            description="Opening cash capital",
            source_type="opening",
            source_reference="READ-OPENING-001",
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
            user=cls.manager,
            entry_date=cls.today,
            description="Manual cash adjustment",
            source_type="manual",
            source_reference="READ-MANUAL-001",
            lines=[
                {
                    "account_id": cls.cash.pk,
                    "debit": "500.00",
                    "credit": "0",
                },
                {
                    "account_id": cls.capital.pk,
                    "debit": "0",
                    "credit": "500.00",
                },
            ],
        )

        cls.draft_entry = JournalEntry.objects.create(
            entry_number="API-READ-DRAFT",
            entry_date=cls.today,
            description="Unposted journal draft",
            source_type="manual",
            source_reference="READ-DRAFT-001",
            status=JournalEntry.Status.DRAFT,
            created_by=cls.accountant,
        )

    def get_detail_url(self, entry):

        return reverse(
            "accounting:journal-detail",
            kwargs={"pk": entry.pk},
        )

    def get_result_ids(self, response):

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        return {
            item["id"]
            for item in response.data["results"]
        }

    def test_journal_list_is_paginated(self):

        response = self.client.get(
            self.journals_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("count", response.data)
        self.assertIn("next", response.data)
        self.assertIn("previous", response.data)
        self.assertIn("results", response.data)

        self.assertEqual(
            response.data["count"],
            JournalEntry.objects.count(),
        )

    def test_journal_list_contains_expected_entries(self):

        response = self.client.get(
            self.journals_url,
        )

        ids = self.get_result_ids(response)

        self.assertIn(self.first_entry.pk, ids)
        self.assertIn(self.second_entry.pk, ids)
        self.assertIn(self.draft_entry.pk, ids)

    def test_journal_list_does_not_include_lines(self):

        response = self.client.get(
            self.journals_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        for item in response.data["results"]:

            self.assertNotIn("lines", item)

    def test_journal_detail_returns_correct_entry(self):

        response = self.client.get(
            self.get_detail_url(self.first_entry),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.first_entry.pk,
        )

        self.assertEqual(
            response.data["entry_number"],
            self.first_entry.entry_number,
        )

        self.assertEqual(
            response.data["source_type"],
            "opening",
        )

        self.assertEqual(
            response.data["status"],
            "posted",
        )

    def test_journal_detail_includes_lines(self):

        response = self.client.get(
            self.get_detail_url(self.first_entry),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        lines = response.data["lines"]

        self.assertEqual(len(lines), 2)

        self.assertEqual(
            lines[0]["line_number"],
            1,
        )

        self.assertEqual(
            lines[1]["line_number"],
            2,
        )

        self.assertEqual(
            lines[0]["account"],
            self.cash.pk,
        )

        self.assertEqual(
            lines[1]["account"],
            self.capital.pk,
        )

    def test_journal_line_amounts_are_decimal_strings(self):

        response = self.client.get(
            self.get_detail_url(self.first_entry),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        lines = response.data["lines"]

        self.assertEqual(
            lines[0]["debit"],
            "1000.000000",
        )

        self.assertEqual(
            lines[0]["credit"],
            "0.000000",
        )

        self.assertEqual(
            lines[1]["debit"],
            "0.000000",
        )

        self.assertEqual(
            lines[1]["credit"],
            "1000.000000",
        )

    def test_journal_line_account_metadata(self):

        response = self.client.get(
            self.get_detail_url(self.first_entry),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        line = response.data["lines"][0]

        self.assertEqual(
            line["account_code"],
            self.cash.code,
        )

        self.assertEqual(
            line["account_name"],
            self.cash.name_en,
        )

        self.assertEqual(
            line["currency_code"],
            "AFN",
        )

    def test_journal_user_metadata(self):

        response = self.client.get(
            self.get_detail_url(self.second_entry),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["created_by"],
            self.manager.pk,
        )

        self.assertEqual(
            response.data["created_by_username"],
            self.manager.username,
        )

        self.assertEqual(
            response.data["posted_by"],
            self.manager.pk,
        )

        self.assertEqual(
            response.data["posted_by_username"],
            self.manager.username,
        )

        self.assertIsNotNone(
            response.data["posted_at"],
        )

    def test_draft_detail_has_null_posting_metadata(self):

        response = self.client.get(
            self.get_detail_url(self.draft_entry),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["status"],
            "draft",
        )

        self.assertIsNone(response.data["posted_by"])
        self.assertIsNone(response.data["posted_by_username"])
        self.assertIsNone(response.data["posted_at"])
        self.assertEqual(response.data["lines"], [])

    def test_missing_journal_returns_404(self):

        missing_id = (
            JournalEntry.objects.order_by("-pk")
            .first().pk + 100000
        )

        url = reverse(
            "accounting:journal-detail",
            kwargs={"pk": missing_id},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_filter_posted_journals(self):

        response = self.client.get(
            self.journals_url,
            {"status": "posted"},
        )

        ids = self.get_result_ids(response)

        self.assertEqual(
            ids,
            {
                self.first_entry.pk,
                self.second_entry.pk,
            },
        )

    def test_filter_draft_journals(self):

        response = self.client.get(
            self.journals_url,
            {"status": "draft"},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.draft_entry.pk},
        )

    def test_filter_by_source_type(self):

        response = self.client.get(
            self.journals_url,
            {"source_type": "opening"},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.first_entry.pk},
        )

    def test_filter_by_source_reference(self):

        response = self.client.get(
            self.journals_url,
            {"source_reference": "READ-MANUAL-001"},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.second_entry.pk},
        )

    def test_filter_by_created_by(self):

        response = self.client.get(
            self.journals_url,
            {"created_by": self.manager.pk},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.second_entry.pk},
        )

    def test_filter_by_posted_by(self):

        response = self.client.get(
            self.journals_url,
            {"posted_by": self.owner.pk},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.first_entry.pk},
        )

    def test_filter_by_account(self):

        response = self.client.get(
            self.journals_url,
            {"account": self.cash.pk},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {
                self.first_entry.pk,
                self.second_entry.pk,
            },
        )

        self.assertEqual(
            response.data["count"],
            2,
        )

    def test_filter_by_unrelated_account(self):

        response = self.client.get(
            self.journals_url,
            {"account": self.usd_cash.pk},
        )

        self.assertEqual(
            self.get_result_ids(response),
            set(),
        )

    def test_filter_by_date_from(self):

        response = self.client.get(
            self.journals_url,
            {"date_from": self.today.isoformat()},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {
                self.second_entry.pk,
                self.draft_entry.pk,
            },
        )

    def test_filter_by_date_to(self):

        response = self.client.get(
            self.journals_url,
            {"date_to": self.yesterday.isoformat()},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.first_entry.pk},
        )

    def test_combined_date_and_status_filters(self):

        response = self.client.get(
            self.journals_url,
            {
                "date_from": self.today.isoformat(),
                "date_to": self.today.isoformat(),
                "status": "posted",
            },
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.second_entry.pk},
        )

    def test_search_by_entry_number(self):

        response = self.client.get(
            self.journals_url,
            {"search": self.first_entry.entry_number},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.first_entry.pk},
        )

    def test_search_by_description(self):

        response = self.client.get(
            self.journals_url,
            {"search": "Manual cash adjustment"},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.second_entry.pk},
        )

    def test_search_by_source_reference(self):

        response = self.client.get(
            self.journals_url,
            {"search": "READ-DRAFT-001"},
        )

        self.assertEqual(
            self.get_result_ids(response),
            {self.draft_entry.pk},
        )

    def test_default_journal_ordering(self):

        response = self.client.get(
            self.journals_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        ids = [
            item["id"]
            for item in response.data["results"]
        ]

        self.assertEqual(
            ids,
            [
                self.draft_entry.pk,
                self.second_entry.pk,
                self.first_entry.pk,
            ],
        )

    def test_ordering_by_entry_date_ascending(self):

        response = self.client.get(
            self.journals_url,
            {"ordering": "entry_date,id"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        ids = [
            item["id"]
            for item in response.data["results"]
        ]

        self.assertEqual(
            ids,
            [
                self.first_entry.pk,
                self.second_entry.pk,
                self.draft_entry.pk,
            ],
        )

    def test_invalid_journal_filters_return_400(self):

        filters = [
            {"status": "invalid"},
            {"source_type": "invalid"},
            {"date_from": "invalid-date"},
            {"date_to": "invalid-date"},
            {"account": "invalid-account"},
        ]

        for query in filters:

            with self.subTest(query=query):

                response = self.client.get(
                    self.journals_url,
                    query,
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_unauthorized_users_cannot_read_journal_detail(self):

        url = self.get_detail_url(
            self.first_entry,
        )

        for user in (
            self.cashier,
            self.viewer,
            self.inactive_user,
            None,
        ):

            with self.subTest(user=user):

                self.client.force_authenticate(
                    user=user,
                )

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN,
                )

    def test_journal_update_is_not_allowed(self):

        url = self.get_detail_url(
            self.first_entry,
        )

        original_description = (
            self.first_entry.description
        )

        for method in (
            self.client.put,
            self.client.patch,
        ):

            response = method(
                url,
                {"description": "Modified journal"},
                format="json",
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_405_METHOD_NOT_ALLOWED,
            )

        self.first_entry.refresh_from_db()

        self.assertEqual(
            self.first_entry.description,
            original_description,
        )

    def test_journal_deletion_is_not_allowed(self):

        for entry in (
            self.first_entry,
            self.draft_entry,
        ):

            with self.subTest(entry=entry.pk):

                response = self.client.delete(
                    self.get_detail_url(entry),
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_405_METHOD_NOT_ALLOWED,
                )

                self.assertTrue(
                    JournalEntry.objects.filter(
                        pk=entry.pk,
                    ).exists(),
                )


class JournalPostingAPITests(AccountingAPIFixtures):

    def post_payload(self, payload):

        return self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

    def ledger_snapshot(self):

        return {
            "entries": JournalEntry.objects.count(),
            "lines": JournalEntryLine.objects.count(),
            "sequences": list(
                JournalSequence.objects.order_by(
                    "year"
                ).values_list(
                    "year",
                    "last_number",
                )
            ),
            "cash_balance": get_account_balance(
                account_id=self.cash.pk,
            ),
            "capital_balance": get_account_balance(
                account_id=self.capital.pk,
            ),
        }

    def assert_rejected(self, payload):

        before = self.ledger_snapshot()

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

        return response

    def test_valid_journal_is_posted(self):

        response = self.post_payload(
            self.make_payload(),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        entry = JournalEntry.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            entry.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            entry.source_reference,
            "API-TEST-001",
        )

        self.assertEqual(
            entry.lines.count(),
            2,
        )

    def test_posting_returns_complete_journal(self):

        response = self.post_payload(
            self.make_payload(),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertIn("entry_number", response.data)
        self.assertIn("posted_at", response.data)
        self.assertIn("lines", response.data)

        self.assertEqual(
            len(response.data["lines"]),
            2,
        )

        self.assertEqual(
            response.data["status"],
            "posted",
        )

    def test_posting_assigns_authenticated_user(self):

        response = self.post_payload(
            self.make_payload(),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["created_by"],
            self.owner.pk,
        )

        self.assertEqual(
            response.data["posted_by"],
            self.owner.pk,
        )

    def test_posting_updates_account_balances(self):

        response = self.post_payload(
            self.make_payload(
                amount="1500.25",
            ),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            get_account_balance(
                account_id=self.cash.pk,
            ),
            Decimal("1500.25"),
        )

        self.assertEqual(
            get_account_balance(
                account_id=self.capital.pk,
            ),
            Decimal("1500.25"),
        )

    def test_posting_preserves_decimal_amounts(self):

        response = self.post_payload(
            self.make_payload(
                amount="1234.56",
            ),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        lines = response.data["lines"]

        self.assertEqual(
            lines[0]["debit"],
            "1234.560000",
        )

        self.assertEqual(
            lines[1]["credit"],
            "1234.560000",
        )

    def test_posting_generates_journal_number(self):

        response = self.post_payload(
            self.make_payload(),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        year = timezone.localdate().year

        self.assertTrue(
            response.data["entry_number"].startswith(
                f"JE-{year}-"
            )
        )

        self.assertTrue(
            JournalSequence.objects.filter(
                year=year,
                last_number__gte=1,
            ).exists()
        )

    def test_opening_journal_is_allowed(self):

        payload = self.make_payload()

        payload["source_type"] = "opening"

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["source_type"],
            "opening",
        )

    def test_default_source_type_is_manual(self):

        payload = self.make_payload()

        del payload["source_type"]

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["source_type"],
            "manual",
        )

    def test_default_entry_date_is_today(self):

        payload = self.make_payload()

        del payload["entry_date"]

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["entry_date"],
            timezone.localdate().isoformat(),
        )

    def test_historical_entry_date_is_allowed(self):

        payload = self.make_payload()

        yesterday = (
            timezone.localdate()
            - timedelta(days=1)
        )

        payload["entry_date"] = yesterday.isoformat()

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["entry_date"],
            yesterday.isoformat(),
        )

    def test_unbalanced_journal_is_rejected(self):

        payload = self.make_payload()

        payload["lines"][1]["credit"] = "900.00"

        self.assert_rejected(payload)

    def test_empty_lines_are_rejected(self):

        payload = self.make_payload()

        payload["lines"] = []

        self.assert_rejected(payload)

    def test_single_line_is_rejected(self):

        payload = self.make_payload()

        payload["lines"] = payload["lines"][:1]

        self.assert_rejected(payload)

    def test_both_debit_and_credit_are_rejected(self):

        payload = self.make_payload()

        payload["lines"][0]["credit"] = "100.00"

        self.assert_rejected(payload)

    def test_zero_amount_line_is_rejected(self):

        payload = self.make_payload()

        payload["lines"][0]["debit"] = "0"

        self.assert_rejected(payload)

    def test_negative_amount_is_rejected(self):

        payload = self.make_payload()

        payload["lines"][0]["debit"] = "-100.00"

        self.assert_rejected(payload)

    def test_json_numeric_amount_is_rejected(self):

        for amount in (1000, 1000.25, True):

            with self.subTest(amount=amount):

                payload = self.make_payload()

                payload["lines"][0]["debit"] = amount

                self.assert_rejected(payload)

    def test_currency_precision_violation_is_rejected(self):

        payload = self.make_payload(
            amount="100.001",
        )

        self.assert_rejected(payload)

    def test_non_finite_amounts_are_rejected(self):

        for amount in (
            "NaN",
            "Infinity",
            "-Infinity",
        ):

            with self.subTest(amount=amount):

                payload = self.make_payload(
                    amount=amount,
                )

                self.assert_rejected(payload)

    def test_missing_account_is_rejected(self):

        payload = self.make_payload()

        missing_id = (
            Account.objects.order_by("-pk")
            .first().pk + 100000
        )

        payload["lines"][0]["account_id"] = missing_id

        self.assert_rejected(payload)

    def test_inactive_account_is_rejected(self):

        payload = self.make_payload()

        payload["lines"][0]["account_id"] = (
            self.inactive_account.pk
        )

        self.assert_rejected(payload)

    def test_non_postable_account_is_rejected(self):

        payload = self.make_payload()

        payload["lines"][0]["account_id"] = (
            self.group_account.pk
        )

        self.assert_rejected(payload)

    def test_cross_currency_imbalance_is_rejected(self):

        payload = self.make_payload()

        payload["lines"][0]["account_id"] = (
            self.usd_cash.pk
        )

        self.assert_rejected(payload)

    def test_future_entry_date_is_rejected(self):

        payload = self.make_payload()

        tomorrow = (
            timezone.localdate()
            + timedelta(days=1)
        )

        payload["entry_date"] = tomorrow.isoformat()

        self.assert_rejected(payload)

    def test_invalid_entry_date_is_rejected(self):

        payload = self.make_payload()

        payload["entry_date"] = "invalid-date"

        self.assert_rejected(payload)

    def test_blank_description_is_rejected(self):

        payload = self.make_payload()

        payload["description"] = "   "

        self.assert_rejected(payload)

    def test_missing_source_reference_is_rejected(self):

        payload = self.make_payload()

        del payload["source_reference"]

        self.assert_rejected(payload)

    def test_blank_source_reference_is_rejected(self):

        payload = self.make_payload()

        payload["source_reference"] = "   "

        self.assert_rejected(payload)

    def test_internal_source_types_are_rejected(self):

        for source_type in (
            "exchange",
            "remittance",
            "treasury",
            "customer",
            "partner",
            "expense",
            "settlement",
            "reversal",
            "invalid",
        ):

            with self.subTest(source_type=source_type):

                payload = self.make_payload()

                payload["source_type"] = source_type

                self.assert_rejected(payload)

    def test_missing_description_is_rejected(self):

        payload = self.make_payload()

        del payload["description"]

        self.assert_rejected(payload)

    def test_missing_lines_field_is_rejected(self):

        payload = self.make_payload()

        del payload["lines"]

        self.assert_rejected(payload)

    def test_missing_account_id_is_rejected(self):

        payload = self.make_payload()

        del payload["lines"][0]["account_id"]

        self.assert_rejected(payload)

    def test_overlong_description_is_rejected(self):

        payload = self.make_payload()

        payload["description"] = "A" * 1001

        self.assert_rejected(payload)

    def test_overlong_source_reference_is_rejected(self):

        payload = self.make_payload()

        payload["source_reference"] = "A" * 101

        self.assert_rejected(payload)

    def test_overlong_line_description_is_rejected(self):

        payload = self.make_payload()

        payload["lines"][0]["description"] = "A" * 256

        self.assert_rejected(payload)


class JournalIdempotencyAPITests(
    AccountingAPIFixtures
):

    def post_payload(self, payload):

        return self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

    def ledger_snapshot(self):

        return {
            "entries": JournalEntry.objects.count(),
            "lines": JournalEntryLine.objects.count(),
            "sequences": list(
                JournalSequence.objects.order_by(
                    "year"
                ).values_list(
                    "year",
                    "last_number",
                )
            ),
            "cash_balance": get_account_balance(
                account_id=self.cash.pk,
            ),
            "capital_balance": get_account_balance(
                account_id=self.capital.pk,
            ),
        }

    def create_original(self, payload=None):

        if payload is None:
            payload = self.make_payload()

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        return response.data

    def assert_conflict(self, payload):

        before = self.ledger_snapshot()

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
            response.data,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_identical_retry_returns_existing_entry(self):

        payload = self.make_payload()

        first = self.create_original(payload)

        before = self.ledger_snapshot()

        second = self.post_payload(payload)

        self.assertEqual(
            second.status_code,
            status.HTTP_200_OK,
            second.data,
        )

        self.assertEqual(
            first["id"],
            second.data["id"],
        )

        self.assertEqual(
            first["entry_number"],
            second.data["entry_number"],
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_multiple_retries_do_not_duplicate_journal(self):

        payload = self.make_payload()

        first = self.create_original(payload)

        before = self.ledger_snapshot()

        for attempt in range(5):

            with self.subTest(attempt=attempt):

                response = self.post_payload(payload)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                    response.data,
                )

                self.assertEqual(
                    response.data["id"],
                    first["id"],
                )

                self.assertEqual(
                    self.ledger_snapshot(),
                    before,
                )

    def test_retry_does_not_duplicate_balance(self):

        payload = self.make_payload(
            amount="10000.00",
        )

        self.create_original(payload)

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            get_account_balance(
                account_id=self.cash.pk,
            ),
            Decimal("10000.00"),
        )

        self.assertEqual(
            get_account_balance(
                account_id=self.capital.pk,
            ),
            Decimal("10000.00"),
        )

    def test_retry_does_not_consume_journal_number(self):

        payload = self.make_payload()

        self.create_original(payload)

        year = timezone.localdate().year

        before = JournalSequence.objects.get(
            year=year,
        ).last_number

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        after = JournalSequence.objects.get(
            year=year,
        ).last_number

        self.assertEqual(before, after)

    def test_same_reference_different_amount_conflicts(self):

        self.create_original()

        payload = self.make_payload(
            amount="2000.00",
        )

        self.assert_conflict(payload)

    def test_same_reference_different_description_conflicts(self):

        self.create_original()

        payload = self.make_payload()

        payload["description"] = (
            "Different journal description"
        )

        self.assert_conflict(payload)

    def test_same_reference_different_date_conflicts(self):

        self.create_original()

        payload = self.make_payload()

        payload["entry_date"] = (
            timezone.localdate()
            - timedelta(days=1)
        ).isoformat()

        self.assert_conflict(payload)

    def test_same_reference_different_user_conflicts(self):

        self.create_original()

        self.client.force_authenticate(
            user=self.manager,
        )

        self.assert_conflict(
            self.make_payload(),
        )

    def test_same_reference_different_accounts_conflicts(self):

        self.create_original()

        another_account = Account.objects.create(
            code="API-OTHER-CASH-AFN",
            name_en="Other Cash AFN",
            name_fa="Other Cash AFN",
            account_type=Account.AccountType.ASSET,
            currency=self.afn,
            is_postable=True,
            is_active=True,
        )

        payload = self.make_payload()

        payload["lines"][0]["account_id"] = (
            another_account.pk
        )

        self.assert_conflict(payload)

    def test_same_reference_different_line_description_conflicts(self):

        self.create_original()

        payload = self.make_payload()

        payload["lines"][0]["description"] = (
            "Different line description"
        )

        self.assert_conflict(payload)

    def test_same_reference_different_line_order_conflicts(self):

        self.create_original()

        payload = self.make_payload()

        payload["lines"].reverse()

        self.assert_conflict(payload)

    def test_different_references_create_separate_entries(self):

        first = self.create_original(
            self.make_payload(
                reference="IDEM-001",
            )
        )

        second = self.create_original(
            self.make_payload(
                reference="IDEM-002",
            )
        )

        self.assertNotEqual(
            first["id"],
            second["id"],
        )

        self.assertNotEqual(
            first["entry_number"],
            second["entry_number"],
        )

        self.assertEqual(
            get_account_balance(
                account_id=self.cash.pk,
            ),
            Decimal("2000.00"),
        )

    def test_same_reference_different_source_type_is_allowed(self):

        payload = self.make_payload()

        first = self.create_original(payload)

        payload["source_type"] = "opening"

        second = self.create_original(payload)

        self.assertNotEqual(
            first["id"],
            second["id"],
        )

        self.assertEqual(
            second["source_type"],
            "opening",
        )

        self.assertEqual(
            get_account_balance(
                account_id=self.cash.pk,
            ),
            Decimal("2000.00"),
        )

    def test_equivalent_decimal_amounts_are_idempotent(self):

        first = self.create_original(
            self.make_payload(
                amount="1000.00",
            )
        )

        before = self.ledger_snapshot()

        response = self.post_payload(
            self.make_payload(
                amount="1000.000000",
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["id"],
            first["id"],
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_trimmed_reference_is_idempotent(self):

        first = self.create_original()

        before = self.ledger_snapshot()

        payload = self.make_payload(
            reference="  API-TEST-001  ",
        )

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["id"],
            first["id"],
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_existing_draft_reference_conflicts(self):

        JournalEntry.objects.create(
            entry_number="API-IDEM-DRAFT",
            entry_date=timezone.localdate(),
            description="Existing draft",
            source_type="manual",
            source_reference="API-TEST-001",
            status=JournalEntry.Status.DRAFT,
            created_by=self.owner,
        )

        self.assert_conflict(
            self.make_payload(),
        )

    def test_failed_request_does_not_reserve_reference(self):

        payload = self.make_payload()

        payload["lines"][1]["credit"] = "500.00"

        before = self.ledger_snapshot()

        response = self.post_payload(payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

        valid_payload = self.make_payload()

        response = self.post_payload(valid_payload)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["source_reference"],
            "API-TEST-001",
        )


class JournalReversalAPITests(AccountingAPIFixtures):

    def create_original(
        self,
        reference="REVERSAL-API-001",
        amount="1000.00",
        entry_date=None,
    ):

        payload = self.make_payload(
            reference=reference,
            amount=amount,
        )

        if entry_date is not None:
            payload["entry_date"] = entry_date.isoformat()

        response = self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        return JournalEntry.objects.get(
            pk=response.data["id"],
        )

    def get_reversal_url(self, entry):

        return reverse(
            "accounting:journal-reverse",
            kwargs={"pk": entry.pk},
        )

    def reverse_entry(self, entry, payload=None):

        if payload is None:
            payload = {
                "reason": "Incorrect journal entry",
            }

        return self.client.post(
            self.get_reversal_url(entry),
            payload,
            format="json",
        )

    def ledger_snapshot(self):

        return {
            "entries": JournalEntry.objects.count(),

            "lines": JournalEntryLine.objects.count(),

            "statuses": list(
                JournalEntry.objects.order_by(
                    "pk"
                ).values_list(
                    "pk",
                    "status",
                )
            ),

            "sequences": list(
                JournalSequence.objects.order_by(
                    "year"
                ).values_list(
                    "year",
                    "last_number",
                )
            ),

            "cash_balance": get_account_balance(
                account_id=self.cash.pk,
            ),

            "capital_balance": get_account_balance(
                account_id=self.capital.pk,
            ),
        }

    def assert_reversal_rejected(
        self,
        entry,
        payload,
        expected_status=status.HTTP_400_BAD_REQUEST,
    ):

        before = self.ledger_snapshot()

        response = self.reverse_entry(
            entry,
            payload,
        )

        self.assertEqual(
            response.status_code,
            expected_status,
            response.data,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def create_module_journal(self, source_type):

        return post_journal_entry(
            user=self.owner,
            description="Module journal audit fixture",
            source_type=source_type,
            source_reference=f"M17-F01-{source_type}",
            lines=[
                {
                    "account_id": self.cash.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "1000.00",
                },
            ],
        )

    def test_module_journal_reversal_api_is_rejected(self):

        # Treasury requires a linked cash transaction.
        # Its reversal protection is tested separately.
        excluded = {"manual", "opening", "reversal", "treasury"}

        for source_type in JournalEntry.SourceType.values:

            if source_type in excluded:
                continue

            with self.subTest(source_type=source_type):

                original = self.create_module_journal(source_type)

                self.assert_reversal_rejected(
                    original,
                    {"reason": "Direct module reversal"},
                )

                original.refresh_from_db()

                self.assertEqual(
                    original.status,
                    JournalEntry.Status.POSTED,
                )

    def test_module_journal_reversal_service_is_rejected(self):

        from apps.accounting.services.reversal import reverse_journal_entry
        from apps.accounting.services.exceptions import InvalidReversalError

        # Treasury requires a linked cash transaction.
        # Its reversal protection is tested separately.
        excluded = {"manual", "opening", "reversal", "treasury"}

        for source_type in JournalEntry.SourceType.values:

            if source_type in excluded:
                continue

            with self.subTest(source_type=source_type):

                original = self.create_module_journal(source_type)
                before = self.ledger_snapshot()

                with self.assertRaises(InvalidReversalError):

                    reverse_journal_entry(
                        user=self.owner,
                        entry_id=original.pk,
                        reason="Direct module reversal",
                    )

                self.assertEqual(
                    self.ledger_snapshot(),
                    before,
                )

    def test_valid_reversal_returns_201(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertNotEqual(
            response.data["id"],
            original.pk,
        )

    def test_original_status_becomes_reversed(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        original.refresh_from_db()

        self.assertEqual(
            original.status,
            JournalEntry.Status.REVERSED,
        )

    def test_reversal_journal_is_posted(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        reversal = JournalEntry.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            reversal.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(
            reversal.source_type,
            JournalEntry.SourceType.REVERSAL,
        )

    def test_reversal_is_linked_to_original(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            response.data["reversal_of"],
            original.pk,
        )

        self.assertEqual(
            response.data["source_reference"],
            f"REV-{original.pk}",
        )

    def test_reversal_swaps_debit_and_credit(self):

        original = self.create_original(
            amount="1234.56",
        )

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        lines = response.data["lines"]

        self.assertEqual(len(lines), 2)

        self.assertEqual(
            lines[0]["account"],
            self.cash.pk,
        )

        self.assertEqual(
            lines[0]["debit"],
            "0.000000",
        )

        self.assertEqual(
            lines[0]["credit"],
            "1234.560000",
        )

        self.assertEqual(
            lines[1]["account"],
            self.capital.pk,
        )

        self.assertEqual(
            lines[1]["debit"],
            "1234.560000",
        )

        self.assertEqual(
            lines[1]["credit"],
            "0.000000",
        )

    def test_reversal_restores_account_balances(self):

        original = self.create_original(
            amount="10000.00",
        )

        self.assertEqual(
            get_account_balance(
                account_id=self.cash.pk,
            ),
            Decimal("10000.00"),
        )

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        for account in (
            self.cash,
            self.capital,
        ):

            self.assertEqual(
                get_account_balance(
                    account_id=account.pk,
                ),
                Decimal("0"),
            )

    def test_reversal_preserves_original_lines(self):

        original = self.create_original()

        before = list(
            original.lines.order_by(
                "line_number"
            ).values_list(
                "pk",
                "account_id",
                "line_number",
                "debit",
                "credit",
                "description",
            )
        )

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        after = list(
            original.lines.order_by(
                "line_number"
            ).values_list(
                "pk",
                "account_id",
                "line_number",
                "debit",
                "credit",
                "description",
            )
        )

        self.assertEqual(before, after)

    def test_reversal_has_unique_journal_number(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertNotEqual(
            response.data["entry_number"],
            original.entry_number,
        )

    def test_reversal_consumes_one_journal_number(self):

        original = self.create_original()

        year = timezone.localdate().year

        before = JournalSequence.objects.get(
            year=year,
        ).last_number

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        after = JournalSequence.objects.get(
            year=year,
        ).last_number

        self.assertEqual(after, before + 1)

    def test_reversal_records_authenticated_user(self):

        original = self.create_original()

        self.client.force_authenticate(
            user=self.accountant,
        )

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            response.data["created_by"],
            self.accountant.pk,
        )

        self.assertEqual(
            response.data["posted_by"],
            self.accountant.pk,
        )

        self.assertIsNotNone(
            response.data["posted_at"],
        )

    def test_reversal_reason_is_preserved(self):

        original = self.create_original()

        response = self.reverse_entry(
            original,
            {
                "reason": "Incorrect opening balance",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertIn(
            "Incorrect opening balance",
            response.data["description"],
        )

        self.assertIn(
            original.entry_number,
            response.data["description"],
        )

    def test_default_reversal_date_is_today(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            response.data["entry_date"],
            timezone.localdate().isoformat(),
        )

    def test_explicit_reversal_date_is_allowed(self):

        yesterday = (
            timezone.localdate()
            - timedelta(days=1)
        )

        original = self.create_original(
            entry_date=yesterday,
        )

        response = self.reverse_entry(
            original,
            {
                "reason": "Historical correction",
                "reversal_date": yesterday.isoformat(),
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            response.data["entry_date"],
            yesterday.isoformat(),
        )

    def test_historical_balance_survives_later_reversal(self):

        yesterday = (
            timezone.localdate()
            - timedelta(days=1)
        )

        original = self.create_original(
            amount="2500.00",
            entry_date=yesterday,
        )

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        url = reverse(
            "accounting:account-balance",
            kwargs={"pk": self.cash.pk},
        )

        historical = self.client.get(
            url,
            {"as_of": yesterday.isoformat()},
        )

        current = self.client.get(url)

        self.assertEqual(
            historical.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            current.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            historical.data["balance"],
            "2500.000000",
        )

        self.assertEqual(
            current.data["balance"],
            "0.000000",
        )

    def test_duplicate_reversal_returns_409(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assert_reversal_rejected(
            original,
            {"reason": "Duplicate reversal"},
            status.HTTP_409_CONFLICT,
        )

    def test_reversal_of_reversal_is_rejected(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        reversal = JournalEntry.objects.get(
            pk=response.data["id"],
        )

        self.assert_reversal_rejected(
            reversal,
            {"reason": "Reverse reversal"},
        )

    def test_draft_journal_cannot_be_reversed(self):

        draft = JournalEntry.objects.create(
            entry_number="API-REVERSAL-DRAFT",
            entry_date=timezone.localdate(),
            description="Draft journal",
            source_type="manual",
            source_reference="REV-DRAFT-001",
            status=JournalEntry.Status.DRAFT,
            created_by=self.owner,
        )

        self.assert_reversal_rejected(
            draft,
            {"reason": "Reverse draft"},
        )

    def test_missing_journal_returns_404(self):

        original = self.create_original()

        missing_id = (
            JournalEntry.objects.order_by("-pk")
            .first().pk + 100000
        )

        url = reverse(
            "accounting:journal-reverse",
            kwargs={"pk": missing_id},
        )

        before = self.ledger_snapshot()

        response = self.client.post(
            url,
            {"reason": "Missing journal"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_missing_reversal_reason_is_rejected(self):

        original = self.create_original()

        self.assert_reversal_rejected(
            original,
            {},
        )

    def test_blank_reversal_reason_is_rejected(self):

        original = self.create_original()

        self.assert_reversal_rejected(
            original,
            {"reason": "   "},
        )

    def test_overlong_reversal_reason_is_rejected(self):

        original = self.create_original()

        self.assert_reversal_rejected(
            original,
            {"reason": "A" * 1001},
        )

    def test_future_reversal_date_is_rejected(self):

        original = self.create_original()

        tomorrow = (
            timezone.localdate()
            + timedelta(days=1)
        )

        self.assert_reversal_rejected(
            original,
            {
                "reason": "Future reversal",
                "reversal_date": tomorrow.isoformat(),
            },
        )

    def test_reversal_date_before_original_is_rejected(self):

        original = self.create_original()

        yesterday = (
            timezone.localdate()
            - timedelta(days=1)
        )

        self.assert_reversal_rejected(
            original,
            {
                "reason": "Invalid reversal date",
                "reversal_date": yesterday.isoformat(),
            },
        )

    def test_invalid_reversal_date_is_rejected(self):

        original = self.create_original()

        self.assert_reversal_rejected(
            original,
            {
                "reason": "Invalid date",
                "reversal_date": "invalid-date",
            },
        )

    def test_authorized_roles_can_reverse_journals(self):

        for user in (
            self.owner,
            self.manager,
            self.accountant,
        ):

            with self.subTest(role=user.role):

                self.client.force_authenticate(
                    user=self.owner,
                )

                original = self.create_original(
                    reference=f"REV-ROLE-{user.role}",
                )

                self.client.force_authenticate(
                    user=user,
                )

                response = self.reverse_entry(
                    original,
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_201_CREATED,
                    response.data,
                )

                self.assertEqual(
                    response.data["posted_by"],
                    user.pk,
                )

    def test_unauthorized_roles_cannot_reverse(self):

        original = self.create_original()

        for user in (
            self.cashier,
            self.viewer,
            self.inactive_user,
            None,
        ):

            with self.subTest(user=user):

                self.client.force_authenticate(
                    user=user,
                )

                self.assert_reversal_rejected(
                    original,
                    {"reason": "Unauthorized reversal"},
                    status.HTTP_403_FORBIDDEN,
                )

    def test_inactive_account_can_be_reversed(self):

        original = self.create_original()

        self.cash.is_active = False

        self.cash.save(
            update_fields=["is_active"],
        )

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            get_account_balance(
                account_id=self.cash.pk,
            ),
            Decimal("0"),
        )

    def test_reversed_journal_can_be_filtered(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        result = self.client.get(
            self.journals_url,
            {"status": "reversed"},
        )

        self.assertEqual(
            result.status_code,
            status.HTTP_200_OK,
        )

        ids = {
            item["id"]
            for item in result.data["results"]
        }

        self.assertEqual(ids, {original.pk})

    def test_filter_by_reversal_of(self):

        original = self.create_original()

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        reversal_id = response.data["id"]

        result = self.client.get(
            self.journals_url,
            {"reversal_of": original.pk},
        )

        self.assertEqual(
            result.status_code,
            status.HTTP_200_OK,
        )

        ids = {
            item["id"]
            for item in result.data["results"]
        }

        self.assertEqual(ids, {reversal_id})

    def test_original_posting_retry_after_reversal_conflicts(self):

        original = self.create_original(
            reference="API-TEST-001",
        )

        response = self.reverse_entry(original)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        before = self.ledger_snapshot()

        retry = self.client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
        )

        self.assertEqual(
            retry.status_code,
            status.HTTP_409_CONFLICT,
            retry.data,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )


from rest_framework.test import APIClient


class AccountingSecurityAPITests(AccountingAPIFixtures):

    def ledger_snapshot(self):

        return {
            "entries": list(
                JournalEntry.objects.order_by(
                    "pk"
                ).values()
            ),

            "lines": list(
                JournalEntryLine.objects.order_by(
                    "pk"
                ).values()
            ),

            "sequences": list(
                JournalSequence.objects.order_by(
                    "pk"
                ).values()
            ),

            "cash_balance": get_account_balance(
                account_id=self.cash.pk,
            ),

            "capital_balance": get_account_balance(
                account_id=self.capital.pk,
            ),
        }

    def assert_invalid_payload(self, payload):

        before = self.ledger_snapshot()

        response = self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def get_session_client(self, user):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        logged_in = client.login(
            username=user.username,
            password="TestPassword123!",
        )

        self.assertTrue(logged_in)

        return client

    def get_csrf_token(self, client):

        response = client.get(
            "/api/auth/csrf/",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn(
            "csrftoken",
            client.cookies,
        )

        return client.cookies[
            "csrftoken"
        ].value

    def test_real_session_owner_can_read(self):

        client = self.get_session_client(
            self.owner,
        )

        response = client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_real_session_manager_can_read(self):

        client = self.get_session_client(
            self.manager,
        )

        response = client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_real_session_cashier_is_denied(self):

        client = self.get_session_client(
            self.cashier,
        )

        response = client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_real_session_viewer_is_denied(self):

        client = self.get_session_client(
            self.viewer,
        )

        response = client.get(
            self.journals_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_anonymous_session_is_denied(self):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        response = client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_inactive_user_cannot_login(self):

        client = APIClient(
            enforce_csrf_checks=True,
        )

        logged_in = client.login(
            username=self.inactive_user.username,
            password="TestPassword123!",
        )

        self.assertFalse(logged_in)

    def test_session_loses_access_after_deactivation(self):

        client = self.get_session_client(
            self.owner,
        )

        self.owner.is_active = False

        self.owner.save(
            update_fields=["is_active"],
        )

        response = client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_session_loses_access_after_role_change(self):

        client = self.get_session_client(
            self.manager,
        )

        self.manager.role = "viewer"

        self.manager.save(
            update_fields=["role"],
        )

        response = client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_post_without_csrf_is_rejected(self):

        client = self.get_session_client(
            self.owner,
        )

        before = self.ledger_snapshot()

        response = client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_post_with_invalid_csrf_is_rejected(self):

        client = self.get_session_client(
            self.owner,
        )

        self.get_csrf_token(client)

        before = self.ledger_snapshot()

        response = client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
            HTTP_X_CSRFTOKEN="invalid-token",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_post_with_valid_csrf_is_allowed(self):

        client = self.get_session_client(
            self.owner,
        )

        token = self.get_csrf_token(client)

        response = client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["posted_by"],
            self.owner.pk,
        )

    def test_valid_csrf_does_not_bypass_permissions(self):

        client = self.get_session_client(
            self.cashier,
        )

        token = self.get_csrf_token(client)

        before = self.ledger_snapshot()

        response = client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_reversal_without_csrf_is_rejected(self):

        original = self.client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
        )

        self.assertEqual(
            original.status_code,
            status.HTTP_200_OK,
            original.data,
        )

        client = self.get_session_client(
            self.owner,
        )

        url = reverse(
            "accounting:journal-reverse",
            kwargs={"pk": original.data["id"]},
        )

        before = self.ledger_snapshot()

        response = client.post(
            url,
            {"reason": "Security test"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_reversal_with_valid_csrf_is_allowed(self):

        original = self.client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
        )

        self.assertEqual(
            original.status_code,
            status.HTTP_200_OK,
            original.data,
        )

        client = self.get_session_client(
            self.owner,
        )

        token = self.get_csrf_token(client)

        url = reverse(
            "accounting:journal-reverse",
            kwargs={"pk": original.data["id"]},
        )

        response = client.post(
            url,
            {"reason": "Valid CSRF reversal"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_client_cannot_override_posting_user(self):

        payload = self.make_payload()

        payload["created_by"] = self.manager.pk
        payload["posted_by"] = self.cashier.pk

        response = self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["created_by"],
            self.owner.pk,
        )

        self.assertEqual(
            response.data["posted_by"],
            self.owner.pk,
        )

    def test_client_cannot_override_journal_number(self):

        payload = self.make_payload()

        payload["entry_number"] = "FAKE-JOURNAL"

        response = self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertNotEqual(
            response.data["entry_number"],
            "FAKE-JOURNAL",
        )

    def test_client_cannot_override_journal_status(self):

        payload = self.make_payload()

        payload["status"] = "reversed"

        response = self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertEqual(
            response.data["status"],
            "posted",
        )

    def test_client_cannot_override_reversal_link(self):

        payload = self.make_payload()

        payload["reversal_of"] = 999999

        response = self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertIsNone(
            response.data["reversal_of"],
        )

    def test_client_cannot_override_line_numbers(self):

        payload = self.make_payload()

        payload["lines"][0]["line_number"] = 999
        payload["lines"][1]["line_number"] = 999

        response = self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        numbers = [
            line["line_number"]
            for line in response.data["lines"]
        ]

        self.assertEqual(numbers, [1, 2])

    def test_null_financial_amount_is_rejected(self):

        payload = self.make_payload()

        payload["lines"][0]["debit"] = None

        self.assert_invalid_payload(payload)

    def test_invalid_account_ids_are_rejected(self):

        for value in (
            0,
            -1,
            True,
            None,
            "invalid",
        ):

            with self.subTest(value=value):

                payload = self.make_payload()

                payload["lines"][0]["account_id"] = value

                self.assert_invalid_payload(payload)

    def test_excessive_amount_is_rejected(self):

        payload = self.make_payload(
            amount="1000000000000000000.00",
        )

        self.assert_invalid_payload(payload)

    def test_excessive_decimal_places_are_rejected(self):

        payload = self.make_payload(
            amount="1.1234567",
        )

        self.assert_invalid_payload(payload)

    def test_excessive_number_of_lines_is_rejected(self):

        payload = self.make_payload()

        payload["lines"] = (
            payload["lines"] * 501
        )

        self.assert_invalid_payload(payload)

    def test_invalid_lines_structure_is_rejected(self):

        for value in (
            None,
            "invalid",
            {},
            [None, None],
        ):

            with self.subTest(value=value):

                payload = self.make_payload()

                payload["lines"] = value

                self.assert_invalid_payload(payload)

    def test_malformed_json_is_rejected(self):

        before = self.ledger_snapshot()

        response = self.client.post(
            self.journals_url,
            '{"description": ',
            content_type="application/json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_untrusted_origin_is_rejected(self):

        client = self.get_session_client(
            self.owner,
        )

        token = self.get_csrf_token(client)

        before = self.ledger_snapshot()

        response = client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
            HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN="https://untrusted.example",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.assertEqual(
            self.ledger_snapshot(),
            before,
        )

    def test_accounting_access_is_denied_after_logout(self):

        client = self.get_session_client(
            self.owner,
        )

        client.logout()

        response = client.get(
            self.accounts_url,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )


from unittest.mock import patch
from django.db import DatabaseError, OperationalError


class AccountingDatabaseErrorAPITests(AccountingAPIFixtures):

    def ledger_snapshot(self):

        return (
            list(JournalEntry.objects.order_by("pk").values()),
            list(JournalEntryLine.objects.order_by("pk").values()),
            list(JournalSequence.objects.order_by("pk").values()),
        )

    def make_database_error(self, sqlstate=None):

        cause = Exception("Private database information")
        cause.sqlstate = sqlstate

        error = OperationalError(
            "Internal database details must not be exposed."
        )

        error.__cause__ = cause

        return error

    def post_with_error(self, error):

        before = self.ledger_snapshot()

        with patch(
            "apps.accounting.views.post_journal_entry",
            side_effect=error,
        ):

            response = self.client.post(
                self.journals_url,
                self.make_payload(),
                format="json",
            )

        self.assertEqual(before, self.ledger_snapshot())

        return response

    def reverse_with_error(self, error):

        entry = post_journal_entry(
            user=self.owner,
            description="Database error reversal test",
            source_reference="DB-ERROR-001",
            lines=[
                {
                    "account_id": self.cash.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "1000.00",
                },
            ],
        )

        url = reverse(
            "accounting:journal-reverse",
            kwargs={"pk": entry.pk},
        )

        before = self.ledger_snapshot()

        with patch(
            "apps.accounting.views.reverse_journal_entry",
            side_effect=error,
        ):

            response = self.client.post(
                url,
                {"reason": "Database error test"},
                format="json",
            )

        self.assertEqual(before, self.ledger_snapshot())

        entry.refresh_from_db()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.POSTED,
        )

        return response

    def test_posting_deadlock_returns_503(self):

        response = self.post_with_error(
            self.make_database_error("40P01")
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.data["code"],
            "database_conflict",
        )

    def test_posting_lock_timeout_returns_503(self):

        response = self.post_with_error(
            self.make_database_error("55P03")
        )

        self.assertEqual(response.status_code, 503)

    def test_serialization_failure_returns_503(self):

        response = self.post_with_error(
            self.make_database_error("40001")
        )

        self.assertEqual(response.status_code, 503)

    def test_unexpected_posting_error_returns_500(self):

        with self.assertLogs(
            "apps.accounting.views",
            level="ERROR",
        ):

            response = self.post_with_error(
                DatabaseError("Unexpected database failure")
            )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.data["code"],
            "database_error",
        )

    def test_reversal_deadlock_returns_503(self):

        response = self.reverse_with_error(
            self.make_database_error("40P01")
        )

        self.assertEqual(response.status_code, 503)

    def test_unexpected_reversal_error_returns_500(self):

        with self.assertLogs(
            "apps.accounting.views",
            level="ERROR",
        ):

            response = self.reverse_with_error(
                DatabaseError("Unexpected reversal failure")
            )

        self.assertEqual(response.status_code, 500)

    def test_database_details_are_not_exposed(self):

        with self.assertLogs(
            "apps.accounting.views",
            level="ERROR",
        ):

            response = self.post_with_error(
                self.make_database_error("XX000")
            )

        self.assertEqual(response.status_code, 500)

        self.assertNotIn(
            "Private database information",
            str(response.data),
        )

        self.assertNotIn(
            "Internal database details",
            str(response.data),
        )

        self.assertNotIn(
            "XX000",
            str(response.data),
        )

    def test_retry_after_header(self):

        response = self.post_with_error(
            self.make_database_error("40P01")
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response["Retry-After"], "1")



class StrictValidationAPITests(AccountingAPIFixtures):

    def assert_rejected(self, payload):

        before = (
            JournalEntry.objects.count(),
            JournalEntryLine.objects.count(),
            JournalSequence.objects.count(),
        )

        response = self.client.post(
            self.journals_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        after = (
            JournalEntry.objects.count(),
            JournalEntryLine.objects.count(),
            JournalSequence.objects.count(),
        )

        self.assertEqual(before, after)

    def test_scientific_notation_rejected(self):

        payload = self.make_payload()
        payload["lines"][0]["debit"] = "1e3"

        self.assert_rejected(payload)

    def test_invalid_decimal_formats_rejected(self):

        for value in ["+1000", "1,000", " 1000 ", "1000."]:

            with self.subTest(value=value):

                payload = self.make_payload()
                payload["lines"][0]["debit"] = value

                self.assert_rejected(payload)

    def test_float_account_id_rejected(self):

        payload = self.make_payload()
        payload["lines"][0]["account_id"] = float(self.cash.pk)

        self.assert_rejected(payload)

    def test_string_account_id_rejected(self):

        payload = self.make_payload()
        payload["lines"][0]["account_id"] = str(self.cash.pk)

        self.assert_rejected(payload)

    def test_numeric_description_rejected(self):

        payload = self.make_payload()
        payload["description"] = 12345

        self.assert_rejected(payload)

    def test_numeric_source_reference_rejected(self):

        payload = self.make_payload()
        payload["source_reference"] = 12345

        self.assert_rejected(payload)

    def test_numeric_line_description_rejected(self):

        payload = self.make_payload()
        payload["lines"][0]["description"] = 12345

        self.assert_rejected(payload)

    def test_numeric_reversal_reason_rejected(self):

        response = self.client.post(
            self.journals_url,
            self.make_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        entry = JournalEntry.objects.get(
            pk=response.data["id"]
        )

        url = reverse(
            "accounting:journal-reverse",
            kwargs={"pk": entry.pk},
        )

        response = self.client.post(
            url,
            {"reason": 12345},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        entry.refresh_from_db()

        self.assertEqual(
            entry.status,
            JournalEntry.Status.POSTED,
        )

        self.assertEqual(JournalEntry.objects.count(), 1)
        self.assertEqual(JournalEntryLine.objects.count(), 2)



class JournalDateRangeAPITests(AccountingAPIFixtures):

    def test_invalid_date_range_rejected(self):

        response = self.client.get(
            self.journals_url,
            {
                "date_from": "2026-11-20",
                "date_to": "2026-11-10",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("date_to", response.data)

    def test_equal_dates_accepted(self):

        today = timezone.localdate().isoformat()

        response = self.client.get(
            self.journals_url,
            {
                "date_from": today,
                "date_to": today,
            },
        )

        self.assertEqual(response.status_code, 200)

    def test_start_date_only_accepted(self):

        response = self.client.get(
            self.journals_url,
            {
                "date_from": "2026-01-01",
            },
        )

        self.assertEqual(response.status_code, 200)

    def test_end_date_only_accepted(self):

        response = self.client.get(
            self.journals_url,
            {
                "date_to": timezone.localdate().isoformat(),
            },
        )

        self.assertEqual(response.status_code, 200)



class StableOrderingAPITests(AccountingAPIFixtures):

    def create_journals(self):

        ids = []

        for index in range(3):

            response = self.client.post(
                self.journals_url,
                self.make_payload(
                    reference=f"ORDER-TEST-{index}"
                ),
                format="json",
            )

            self.assertEqual(response.status_code, 200)
            ids.append(response.data["id"])

        return ids

    def test_journal_date_ascending_tie_breaker(self):

        ids = self.create_journals()

        response = self.client.get(
            self.journals_url,
            {"ordering": "entry_date"},
        )

        self.assertEqual(response.status_code, 200)

        actual = [
            item["id"]
            for item in response.data["results"]
        ]

        self.assertEqual(actual, sorted(ids))

    def test_journal_date_descending_tie_breaker(self):

        ids = self.create_journals()

        response = self.client.get(
            self.journals_url,
            {"ordering": "-entry_date"},
        )

        self.assertEqual(response.status_code, 200)

        actual = [
            item["id"]
            for item in response.data["results"]
        ]

        self.assertEqual(
            actual,
            sorted(ids, reverse=True),
        )

    def test_explicit_secondary_ordering_preserved(self):

        ids = self.create_journals()

        response = self.client.get(
            self.journals_url,
            {"ordering": "entry_date,-id"},
        )

        self.assertEqual(response.status_code, 200)

        actual = [
            item["id"]
            for item in response.data["results"]
        ]

        self.assertEqual(
            actual,
            sorted(ids, reverse=True),
        )

    def test_account_name_ordering_tie_breaker(self):

        accounts = []

        for index in range(3):

            account = Account.objects.create(
                code=f"ORDER-ACCOUNT-{index}",
                name_en="Stable Ordering Test",
                name_fa="Stable Ordering Test",
                account_type=Account.AccountType.ASSET,
                currency=self.afn,
                is_postable=True,
                is_active=True,
            )

            accounts.append(account.pk)

        for ordering, reverse_order in [
            ("name_en", False),
            ("-name_en", True),
        ]:

            with self.subTest(ordering=ordering):

                response = self.client.get(
                    self.accounts_url,
                    {
                        "search": "Stable Ordering Test",
                        "ordering": ordering,
                    },
                )

                self.assertEqual(
                    response.status_code,
                    200,
                )

                actual = [
                    item["id"]
                    for item in response.data["results"]
                ]

                self.assertEqual(
                    actual,
                    sorted(
                        accounts,
                        reverse=reverse_order,
                    ),
                )



class BalanceQueryOptimizationTests(AccountingAPIFixtures):

    def test_valid_account_balance_uses_one_query(self):

        url = reverse(
            "accounting:account-balance",
            kwargs={"pk": self.cash.pk},
        )

        with self.assertNumQueries(1):

            response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

    def test_missing_account_uses_one_query(self):

        missing_id = (
            Account.objects.order_by("-pk").first().pk + 1
        )

        url = reverse(
            "accounting:account-balance",
            kwargs={"pk": missing_id},
        )

        with self.assertNumQueries(1):

            response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_non_postable_account_uses_one_query(self):

        url = reverse(
            "accounting:account-balance",
            kwargs={"pk": self.group_account.pk},
        )

        with self.assertNumQueries(1):

            response = self.client.get(url)

        self.assertEqual(response.status_code, 400)

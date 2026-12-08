from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from rest_framework.test import APIClient

from apps.accounting.models import Account
from apps.currencies.models import Currency
from apps.partners.models import Partner, PartnerAccount


class PartnerAPITests(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.owner = User.objects.create_user(
            username="partner_test_owner",
            password="TestPassword123!",
            role="owner",
        )

        cls.manager = User.objects.create_user(
            username="partner_test_manager",
            password="TestPassword123!",
            role="manager",
        )

        cls.accountant = User.objects.create_user(
            username="partner_test_accountant",
            password="TestPassword123!",
            role="accountant",
        )

        cls.cashier = User.objects.create_user(
            username="partner_test_cashier",
            password="TestPassword123!",
            role="cashier",
        )

        cls.viewer = User.objects.create_user(
            username="partner_test_viewer",
            password="TestPassword123!",
            role="viewer",
        )

        call_command("seed_currencies", verbosity=0)
        call_command("seed_accounts", verbosity=0)

        cls.afn = Currency.objects.get(code="AFN")
        cls.usd = Currency.objects.get(code="USD")

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.owner)

    def create_partner(self, code="P0001"):

        response = self.client.post(
            "/api/partners/",
            {
                "code": code,
                "name": "Demo Exchange",
                "province": "Kabul",
                "city": "Kabul",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code, 201, response.data
        )

        return response.data["id"]

    def create_account(self, partner_id, currency=None):

        currency = currency or self.afn

        response = self.client.post(
            "/api/partners/accounts/",
            {
                "partner_id": partner_id,
                "currency_id": currency.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code, 201, response.data
        )

        return response.data["id"]

    def test_create_partner(self):

        partner_id = self.create_partner()

        partner = Partner.objects.get(pk=partner_id)

        self.assertEqual(partner.code, "P0001")
        self.assertEqual(partner.created_by, self.owner)

    def test_duplicate_partner(self):

        self.create_partner()

        response = self.client.post(
            "/api/partners/",
            {
                "code": "P0001",
                "name": "Duplicate",
                "province": "Kabul",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(Partner.objects.count(), 1)

    def test_partner_list_and_search(self):

        self.create_partner("P0001")
        self.create_partner("P0002")

        response = self.client.get(
            "/api/partners/",
            {"search": "P0001"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_partner_detail_and_update(self):

        partner_id = self.create_partner()

        url = f"/api/partners/{partner_id}/"

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        response = self.client.patch(
            url,
            {"name": "Updated Demo Exchange"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Partner.objects.get(pk=partner_id).name,
            "Updated Demo Exchange",
        )

    def test_partner_code_cannot_be_updated(self):

        partner_id = self.create_partner()

        response = self.client.patch(
            f"/api/partners/{partner_id}/",
            {"code": "NEWCODE"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            Partner.objects.get(pk=partner_id).code,
            "P0001",
        )

    def test_create_multiple_currency_accounts(self):

        partner_id = self.create_partner()

        initial_count = Account.objects.count()

        self.create_account(partner_id, self.afn)
        self.create_account(partner_id, self.usd)

        self.assertEqual(
            PartnerAccount.objects.count(), 2
        )

        self.assertEqual(
            Account.objects.count(),
            initial_count + 4,
        )

    def test_duplicate_currency_account(self):

        partner_id = self.create_partner()

        self.create_account(partner_id)

        initial_count = Account.objects.count()

        response = self.client.post(
            "/api/partners/accounts/",
            {
                "partner_id": partner_id,
                "currency_id": self.afn.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 409)

        self.assertEqual(
            Account.objects.count(), initial_count
        )

    def test_account_detail_and_list(self):

        partner_id = self.create_partner()
        account_id = self.create_account(partner_id)

        response = self.client.get(
            f"/api/partners/accounts/{account_id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["currency"], "AFN")

        response = self.client.get(
            "/api/partners/accounts/",
            {"partner_id": partner_id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_initial_balance(self):

        partner_id = self.create_partner()
        account_id = self.create_account(partner_id)

        response = self.client.get(
            f"/api/partners/accounts/{account_id}/balance/"
        )

        self.assertEqual(response.status_code, 200)

        for field in (
            "receivable",
            "payable",
            "net_balance",
        ):
            self.assertEqual(
                Decimal(response.data[field]),
                Decimal("0"),
            )

        self.assertEqual(
            response.data["balance_type"],
            "balanced",
        )

    def test_empty_statement(self):

        partner_id = self.create_partner()
        account_id = self.create_account(partner_id)

        response = self.client.get(
            f"/api/partners/accounts/{account_id}/statement/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_manager_permissions(self):

        self.client.force_authenticate(
            user=self.manager
        )

        partner_id = self.create_partner()
        self.create_account(partner_id)

    def test_accountant_read_only(self):

        partner_id = self.create_partner()
        account_id = self.create_account(partner_id)

        self.client.force_authenticate(
            user=self.accountant
        )

        for url in (
            "/api/partners/",
            f"/api/partners/{partner_id}/",
            "/api/partners/accounts/",
            f"/api/partners/accounts/{account_id}/balance/",
            f"/api/partners/accounts/{account_id}/statement/",
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/partners/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        response = self.client.patch(
            f"/api/partners/{partner_id}/",
            {"name": "Forbidden Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        response = self.client.post(
            "/api/partners/accounts/",
            {
                "partner_id": partner_id,
                "currency_id": self.usd.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_cashier_and_viewer_denied(self):

        for user in (self.cashier, self.viewer):

            self.client.force_authenticate(user=user)

            response = self.client.get("/api/partners/")

            self.assertEqual(response.status_code, 403)

    def test_invalid_input(self):

        response = self.client.post(
            "/api/partners/",
            {
                "code": "INVALID CODE",
                "name": "",
                "province": "",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_partner(self):

        response = self.client.get(
            "/api/partners/999999/"
        )

        self.assertEqual(response.status_code, 404)

    def test_direct_partner_posting_is_blocked(self):

        from uuid import uuid4

        from django.db import IntegrityError, transaction

        from apps.accounting.models import JournalEntry
        from apps.accounting.services.posting import post_journal_entry
        from apps.partners.services.balances import get_partner_account_balance

        partner_id = self.create_partner()
        account_id = self.create_account(partner_id)

        mapping = PartnerAccount.objects.get(pk=account_id)

        capital = Account.objects.get(code="3100-AFN")
        expense = Account.objects.get(code="5100-AFN")

        initial_count = JournalEntry.objects.count()

        cases = (
            (
                "receivable",
                mapping.receivable_account,
                capital,
            ),
            (
                "payable",
                expense,
                mapping.payable_account,
            ),
        )

        for label, debit_account, credit_account in cases:

            with self.subTest(account_type=label):

                with self.assertRaisesMessage(
                    IntegrityError,
                    "Managed partner accounts require an authorized partner operation.",
                ):
                    with transaction.atomic():

                        post_journal_entry(
                            user=self.owner,
                            description="Unauthorized partner posting test",
                            source_type=JournalEntry.SourceType.MANUAL,
                            source_reference=str(uuid4()),
                            lines=[
                                {
                                    "account_id": debit_account.pk,
                                    "debit": Decimal("1000"),
                                },
                                {
                                    "account_id": credit_account.pk,
                                    "credit": Decimal("1000"),
                                },
                            ],
                        )

                self.assertEqual(
                    JournalEntry.objects.count(),
                    initial_count,
                )

                balance = get_partner_account_balance(
                    partner_account_id=mapping.pk,
                )

                self.assertEqual(
                    balance["receivable"],
                    Decimal("0"),
                )

                self.assertEqual(
                    balance["payable"],
                    Decimal("0"),
                )

                self.assertEqual(
                    balance["net_balance"],
                    Decimal("0"),
                )

                self.assertEqual(
                    balance["balance_type"],
                    "balanced",
                )

from datetime import timedelta
from decimal import Decimal
from io import StringIO
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TransactionTestCase
from django.utils import timezone

from apps.accounting.models import Account

from apps.currencies.models import Currency, ExchangeRate

from apps.customers.services.management import create_customer
from apps.customers.services.accounts import create_customer_account

from apps.customers.services.transactions import (
    record_customer_transaction,
    reverse_customer_transaction,
)

from apps.partners.services.management import create_partner
from apps.partners.services.accounts import create_partner_account

from apps.exchange.services.transactions import execute_exchange

from apps.remittances.models import CommissionRule

from apps.remittances.services.transactions import (
    register_remittance,
    confirm_outgoing_remittance,
    cancel_remittance,
)

from apps.treasury.models import (
    CashRegister,
    CashRegisterAccount,
    CashSession,
    CashCount,
)

from apps.treasury.services.transactions import cash_in

from apps.dashboard.services import (
    get_financial_summary,
    get_exchange_activity,
    get_remittance_activity,
    get_treasury_summary,
    get_customer_summary,
    get_partner_summary,
    get_recent_exchange_activity,
    get_recent_remittance_activity,
    get_recent_treasury_activity,
)


D = Decimal


class DashboardTransactionTests(TransactionTestCase):

    def setUp(self):

        self.today = timezone.localdate()
        self.yesterday = self.today - timedelta(days=1)

        self.owner = get_user_model().objects.create_user(
            username="dashboard-integration-owner",
            role="owner",
        )

        self.afn = Currency.objects.create(
            code="AFN",
            name_en="Afghan Afghani",
            name_fa="Afghani",
            decimal_places=2,
        )

        self.usd = Currency.objects.create(
            code="USD",
            name_en="US Dollar",
            name_fa="Dollar",
            decimal_places=2,
        )

        call_command(
            "seed_accounts",
            stdout=StringIO(),
        )

        self.register = CashRegister.objects.create(
            code="DASH-REG",
            name_en="Dashboard Register",
            name_fa="Dashboard Register",
        )

        self.afn_mapping = CashRegisterAccount.objects.create(
            register=self.register,
            currency=self.afn,
            account=Account.objects.get(code="1100-AFN"),
        )

        self.usd_mapping = CashRegisterAccount.objects.create(
            register=self.register,
            currency=self.usd,
            account=Account.objects.get(code="1100-USD"),
        )

        self.session = CashSession.objects.create(
            register=self.register,
            business_date=self.today,
            status=CashSession.Status.OPEN,
            opened_by=self.owner,
        )

        for mapping in (
            self.afn_mapping,
            self.usd_mapping,
        ):

            CashCount.objects.create(
                session=self.session,
                register_account=mapping,
                count_type="opening",
                expected_amount=D("0"),
                counted_amount=D("0"),
                counted_by=self.owner,
            )

        self.capital = Account.objects.get(
            code="3100-AFN",
        )

        self.fund_register("100000")

        self.rate = ExchangeRate.objects.create(
            base_currency=self.usd,
            quote_currency=self.afn,
            unit_quantity=1,
            buy_rate=D("65"),
            sell_rate=D("66"),
            effective_at=timezone.now(),
            created_by=self.owner,
        )

        self.customer = create_customer(
            user=self.owner,
            code="CUS0001",
            name="Dashboard Test Customer",
        )

        self.customer_account = create_customer_account(
            user=self.owner,
            customer_id=self.customer.pk,
            currency_id=self.afn.pk,
        )

        self.partner = create_partner(
            user=self.owner,
            code="TEST01",
            name="Dashboard Test Partner",
            province="Kabul",
        )

        self.partner_account = create_partner_account(
            user=self.owner,
            partner_id=self.partner.pk,
            currency_id=self.afn.pk,
        )

        for direction in ("incoming", "outgoing"):

            CommissionRule.objects.create(
                currency=self.afn,
                direction=direction,
                minimum_amount=D("0"),
                maximum_amount=None,
                commission_amount=D("1000"),
                created_by=self.owner,
            )

    def fund_register(self, amount):

        return cash_in(
            user=self.owner,
            reference=uuid4(),
            session_id=self.session.pk,
            register_account_id=self.afn_mapping.pk,
            counterpart_account_id=self.capital.pk,
            amount=D(amount),
            description="Dashboard test funding",
        )

    def exchange(self, transaction_type, amount):

        return execute_exchange(
            user=self.owner,
            reference=uuid4(),
            transaction_type=transaction_type,
            session_id=self.session.pk,
            exchange_rate_id=self.rate.pk,
            base_amount=D(amount),
        )

    def remittance(self, direction="outgoing", **overrides):

        data = {
            "user": self.owner,
            "reference": uuid4(),
            "direction": direction,
            "partner_account_id": self.partner_account.pk,
            "sender_name": "Test Sender",
            "receiver_name": "Test Receiver",
            "amount": D("10000"),
            "commission_mode": "automatic",
            "commission_method": "added",
            "session_id": (
                self.session.pk
                if direction == "outgoing"
                else None
            ),
            "external_reference": (
                f"REMOTE-{uuid4().hex[:12]}"
                if direction == "incoming"
                else ""
            ),
        }

        data.update(overrides)

        return register_remittance(**data)

    def customer_transaction(
        self,
        operation,
        amount,
        **overrides,
    ):

        data = {
            "user": self.owner,
            "reference": uuid4(),
            "customer_account_id": self.customer_account.pk,
            "operation": operation,
            "amount": D(amount),
            "session_id": self.session.pk,
        }

        data.update(overrides)

        return record_customer_transaction(**data)

    def currency_summary(self, service, currency="AFN"):

        report = service(
            business_date=self.today,
        )

        return next(
            row
            for row in report["currencies"]
            if row["currency"] == currency
        )

    def test_exchange_groups_buy_and_sell_transactions(self):

        self.exchange("buy", "100")
        self.exchange("buy", "20")
        self.exchange("sell", "50")

        result = get_exchange_activity(
            business_date=self.today,
        )

        self.assertEqual(result["transaction_count"], 3)
        self.assertEqual(result["buy_count"], 2)
        self.assertEqual(result["sell_count"], 1)

        rows = {
            row["transaction_type"]: row
            for row in result["currency_pairs"]
        }

        self.assertEqual(rows["buy"]["base_currency"], "USD")
        self.assertEqual(rows["buy"]["quote_currency"], "AFN")
        self.assertEqual(rows["buy"]["transaction_count"], 2)
        self.assertEqual(rows["buy"]["total_base_amount"], D("120"))
        self.assertEqual(rows["buy"]["total_quote_amount"], D("7800"))

        self.assertEqual(rows["sell"]["transaction_count"], 1)
        self.assertEqual(rows["sell"]["total_base_amount"], D("50"))
        self.assertEqual(rows["sell"]["total_quote_amount"], D("3300"))

    def test_exchange_recent_activity_and_date_cutoff(self):

        first = self.exchange("buy", "100")
        second = self.exchange("sell", "50")

        recent = get_recent_exchange_activity(
            business_date=self.today,
        )

        self.assertEqual(
            [row["id"] for row in recent],
            [second.pk, first.pk],
        )

        self.assertEqual(
            get_recent_exchange_activity(
                business_date=self.yesterday,
            ),
            [],
        )

        self.assertEqual(
            get_exchange_activity(
                business_date=self.yesterday,
            )["transaction_count"],
            0,
        )

    def test_remittance_status_and_outstanding_summary(self):

        outgoing = self.remittance("outgoing")

        confirm_outgoing_remittance(
            user=self.owner,
            remittance_id=outgoing.pk,
            confirmation="Partner confirmed payout",
        )

        incoming = self.remittance("incoming")

        cancel_remittance(
            user=self.owner,
            reference=uuid4(),
            remittance_id=incoming.pk,
            reason="Test cancellation",
        )

        self.remittance("incoming")

        result = get_remittance_activity(
            business_date=self.today,
        )

        self.assertEqual(
            result["daily_registration_count"],
            3,
        )

        self.assertEqual(
            result["outstanding_count"],
            1,
        )

        statuses = {
            (row["direction"], row["status"])
            for row in result["daily_activity"]
        }

        self.assertEqual(
            statuses,
            {
                ("outgoing", "paid"),
                ("incoming", "cancelled"),
                ("incoming", "pending"),
            },
        )

        outstanding = result["outstanding"][0]

        self.assertEqual(outstanding["currency"], "AFN")
        self.assertEqual(outstanding["direction"], "incoming")
        self.assertEqual(outstanding["total_amount"], D("10000"))

    def test_recent_remittances_exclude_personal_information(self):

        transaction = self.remittance()

        recent = get_recent_remittance_activity(
            business_date=self.today,
        )

        self.assertEqual(recent[0]["id"], transaction.pk)

        for field in (
            "sender_name",
            "sender_phone",
            "receiver_name",
            "receiver_phone",
            "notes",
        ):

            self.assertNotIn(field, recent[0])

        self.assertEqual(
            get_recent_remittance_activity(
                business_date=self.yesterday,
            ),
            [],
        )

    def test_customer_receivables_and_deposits_remain_separate(self):

        self.customer_transaction("deposit", "10000")

        loan = self.customer_transaction(
            "loan",
            "5000",
        )

        self.customer_transaction(
            "repayment",
            "2000",
            loan_id=loan.pk,
        )

        result = self.currency_summary(
            get_customer_summary,
        )

        self.assertEqual(result["total_payable"], D("10000"))
        self.assertEqual(result["total_receivable"], D("3000"))
        self.assertEqual(result["net_balance"], D("-7000"))

    def test_customer_reversal_updates_dashboard_balance(self):

        deposit = self.customer_transaction(
            "deposit",
            "1000",
        )

        reverse_customer_transaction(
            user=self.owner,
            reference=uuid4(),
            transaction_id=deposit.pk,
            session_id=self.session.pk,
            reason="Dashboard deposit correction",
        )

        result = self.currency_summary(
            get_customer_summary,
        )

        self.assertEqual(result["total_payable"], D("0"))
        self.assertEqual(result["net_balance"], D("0"))

    def test_partner_receivable_and_payable_balances(self):

        self.remittance("outgoing")

        self.remittance(
            "incoming",
            commission_method="deducted",
        )

        result = self.currency_summary(
            get_partner_summary,
        )

        self.assertEqual(result["total_receivable"], D("9500"))
        self.assertEqual(result["total_payable"], D("10500"))
        self.assertEqual(result["net_balance"], D("-1000"))

    def test_treasury_balances_match_financial_summary(self):

        self.exchange("buy", "100")

        afn = self.currency_summary(
            get_treasury_summary,
            "AFN",
        )

        usd = self.currency_summary(
            get_treasury_summary,
            "USD",
        )

        self.assertEqual(afn["balance"], D("93500"))
        self.assertEqual(usd["balance"], D("100"))

        for code in ("AFN", "USD"):

            treasury = self.currency_summary(
                get_treasury_summary,
                code,
            )

            finance = self.currency_summary(
                get_financial_summary,
                code,
            )

            self.assertEqual(
                treasury["balance"],
                finance["closing_cash"],
            )

    def test_treasury_session_counts_and_date_cutoff(self):

        result = get_treasury_summary(
            business_date=self.today,
        )

        self.assertEqual(result["open_session_count"], 1)
        self.assertEqual(result["today_open_session_count"], 1)
        self.assertEqual(result["today_closed_session_count"], 0)
        self.assertEqual(result["earlier_open_session_count"], 0)

        historical = get_treasury_summary(
            business_date=self.yesterday,
        )

        self.assertEqual(
            historical["open_session_count"],
            0,
        )

        for row in historical["currencies"]:

            self.assertEqual(
                row["balance"],
                D("0"),
            )

    def test_recent_treasury_activity_is_limited_and_ordered(self):

        transactions = []

        for index in range(12):

            transaction = self.fund_register(
                str(index + 1),
            )

            transactions.append(transaction)

        result = get_recent_treasury_activity(
            business_date=self.today,
        )

        self.assertEqual(len(result), 10)

        self.assertEqual(
            [row["id"] for row in result],
            [
                transaction.pk
                for transaction in reversed(transactions[-10:])
            ],
        )

        self.assertEqual(
            get_recent_treasury_activity(
                business_date=self.yesterday,
            ),
            [],
        )

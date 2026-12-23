from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounting.models import Account
from apps.currencies.models import Currency


ROOT_ACCOUNTS = [
    ("1000", "Assets", "دارایی‌ها", "asset"),
    ("2000", "Liabilities", "بدهی‌ها", "liability"),
    ("3000", "Equity", "سرمایه", "equity"),
    ("4000", "Revenue", "عواید", "revenue"),
    ("5000", "Expenses", "مصارف", "expense"),
]


ACCOUNT_GROUPS = [
    ("1100", "Cash", "خزانه", "1000"),
    ("1200", "Partner Receivables", "طلب از صرافان", "1000"),
    ("1300", "Customer Receivables", "طلب از مشتریان", "1000"),
    ("1400", "FX Clearing", "حساب واسط اسعار", "1000"),
    ("1500", "Remittance Clearing", "حساب واسط حواله", "1000"),

    ("2100", "Customer Deposits", "امانت مشتریان", "2000"),
    ("2200", "Partner Payables", "بدهی به صرافان", "2000"),
    ("2300", "Remittance Payables", "حواله‌های پرداختنی", "2000"),

    ("3100", "Owner Capital", "سرمایه مالک", "3000"),
    ("3200", "Retained Earnings", "مفاد انباشته", "3000"),

    ("4100", "Commission Income", "عواید کمیشن", "4000"),
    ("4200", "Exchange Gain", "مفاد تبادله اسعار", "4000"),
    ("4300", "Other Income", "سایر عواید", "4000"),

    ("5100", "Operating Expenses", "مصارف عملیاتی", "5000"),
    ("5200", "Commission Expenses", "مصارف کمیشن", "5000"),
    ("5300", "Exchange Loss", "ضرر تبادله اسعار", "5000"),
]


class Command(BaseCommand):

    help = "Seed the default ExchangeWise chart of accounts."

    @transaction.atomic
    def handle(self, *args, **options):

        currencies = list(
            Currency.objects.filter(
                is_active=True
            ).order_by("code")
        )

        if not currencies:
            raise CommandError(
                "No active currencies found. Run seed_currencies first."
            )

        created_count = 0
        existing_count = 0

        def ensure_account(code, **defaults):

            nonlocal created_count, existing_count

            account, created = Account.objects.get_or_create(
                code=code,
                defaults=defaults,
            )

            if created:
                created_count += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created: {account.code} - {account.name_en}"
                    )
                )

            else:
                for field in (
                    "account_type",
                    "currency_id",
                    "parent_id",
                    "is_postable",
                    "is_system",
                ):
                    if getattr(account, field) != defaults[field]:
                        raise CommandError(
                            f"Account configuration conflict: {code} ({field})"
                        )

                existing_count += 1

            return account

        roots = {}

        for code, name_en, name_fa, account_type in ROOT_ACCOUNTS:

            roots[code] = ensure_account(
                code,
                name_en=name_en,
                name_fa=name_fa,
                account_type=account_type,
                currency_id=None,
                parent_id=None,
                is_postable=False,
                is_system=True,
                is_active=True,
            )

        for code, name_en, name_fa, parent_code in ACCOUNT_GROUPS:

            parent = roots[parent_code]

            group = ensure_account(
                code,
                name_en=name_en,
                name_fa=name_fa,
                account_type=parent.account_type,
                currency_id=None,
                parent_id=parent.id,
                is_postable=False,
                is_system=True,
                is_active=True,
            )

            for currency in currencies:

                ensure_account(
                    f"{code}-{currency.code}",
                    name_en=f"{name_en} - {currency.code}",
                    name_fa=f"{name_fa} - {currency.name_fa}",
                    account_type=group.account_type,
                    currency_id=currency.id,
                    parent_id=group.id,
                    is_postable=True,
                    is_system=True,
                    is_active=True,
                )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "Chart of accounts seeding completed."
            )
        )

        self.stdout.write(
            f"Created accounts: {created_count}"
        )

        self.stdout.write(
            f"Existing accounts: {existing_count}"
        )

        self.stdout.write(
            f"Total accounts: {Account.objects.count()}"
        )

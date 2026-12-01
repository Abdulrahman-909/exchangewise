
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.currencies.models import Currency


class Command(BaseCommand):

    help = "Populate the database with initial supported currencies."

    @transaction.atomic
    def handle(self, *args, **options):

        currencies = [
            {
                "code": "AFN",
                "name_en": "Afghan Afghani",
                "name_fa": "افغانی",
                "symbol": "؋",
                "decimal_places": 2,
                "is_active": True,
            },
            {
                "code": "USD",
                "name_en": "US Dollar",
                "name_fa": "دالر امریکایی",
                "symbol": "$",
                "decimal_places": 2,
                "is_active": True,
            },
            {
                "code": "PKR",
                "name_en": "Pakistani Rupee",
                "name_fa": "کلدار پاکستانی",
                "symbol": "Rs",
                "decimal_places": 2,
                "is_active": True,
            },
            {
                "code": "EUR",
                "name_en": "Euro",
                "name_fa": "یورو",
                "symbol": "€",
                "decimal_places": 2,
                "is_active": True,
            },
        ]

        created_count = 0
        existing_count = 0

        for data in currencies:

            currency, created = Currency.objects.get_or_create(
                code=data["code"],
                defaults=data,
            )

            if created:
                created_count += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created: {currency.code}"
                    )
                )

            else:
                existing_count += 1

                self.stdout.write(
                    f"Already exists: {currency.code}"
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Completed: {created_count} created, "
                f"{existing_count} already existed."
            )
        )

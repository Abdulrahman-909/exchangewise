from django.conf import settings
from django.db import models
from django.db.models import Q


class Partner(models.Model):

    code = models.CharField(
        max_length=12,
        unique=True,
    )

    name = models.CharField(
        max_length=150,
    )

    contact_person = models.CharField(
        max_length=150,
        blank=True,
        default="",
    )

    province = models.CharField(
        max_length=100,
    )

    city = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    phone = models.CharField(
        max_length=30,
        blank=True,
        default="",
    )

    address = models.TextField(
        blank=True,
        default="",
    )

    notes = models.TextField(
        blank=True,
        default="",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_partners",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["code"]

        constraints = [
            models.CheckConstraint(
                condition=Q(code__regex=r"^[A-Z0-9]{1,12}$"),
                name="partner_valid_code",
            ),
            models.CheckConstraint(
                condition=~Q(name=""),
                name="partner_nonempty_name",
            ),
            models.CheckConstraint(
                condition=~Q(province=""),
                name="partner_nonempty_province",
            ),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"


class PartnerAccount(models.Model):

    partner = models.ForeignKey(
        Partner,
        on_delete=models.PROTECT,
        related_name="accounts",
    )

    currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="partner_accounts",
    )

    receivable_account = models.OneToOneField(
        "accounting.Account",
        on_delete=models.PROTECT,
        related_name="partner_receivable",
    )

    payable_account = models.OneToOneField(
        "accounting.Account",
        on_delete=models.PROTECT,
        related_name="partner_payable",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_partner_accounts",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["partner_id", "currency_id"]

        constraints = [
            models.UniqueConstraint(
                fields=["partner", "currency"],
                name="partner_unique_currency_account",
            ),
            models.CheckConstraint(
                condition=~Q(
                    receivable_account=models.F(
                        "payable_account"
                    )
                ),
                name="partner_distinct_ledger_accounts",
            ),
        ]

    def __str__(self):
        return (
            f"{self.partner.code} - "
            f"{self.currency.code}"
        )

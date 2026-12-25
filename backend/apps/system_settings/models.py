from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class SystemSettings(models.Model):

    SINGLETON_ID = 1

    id = models.PositiveSmallIntegerField(
        primary_key=True,
        default=SINGLETON_ID,
        editable=False,
    )

    office_name = models.CharField(
        max_length=150,
        default="ExchangeWise",
    )

    office_name_fa = models.CharField(
        max_length=150,
        blank=True,
        default="",
    )

    address = models.CharField(
        max_length=500,
        blank=True,
        default="",
    )

    phone_number = models.CharField(
        max_length=50,
        blank=True,
        default="",
    )

    email = models.EmailField(
        max_length=254,
        blank=True,
        default="",
    )

    receipt_footer = models.CharField(
        max_length=500,
        blank=True,
        default="",
    )

    default_currency = models.ForeignKey(
        "currencies.Currency",
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
    )

    revision = models.PositiveBigIntegerField(
        default=0,
        editable=False,
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
        editable=False,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        verbose_name = "System Settings"

        verbose_name_plural = "System Settings"

        constraints = [

            models.CheckConstraint(
                condition=models.Q(id=1),
                name="system_settings_singleton_id",
            ),

            models.CheckConstraint(
                condition=models.Q(revision__gte=0),
                name="system_settings_valid_revision",
            ),
        ]

    def clean(self):

        super().clean()

        if self.office_name is not None:

            self.office_name = self.office_name.strip()

        if not self.office_name:

            raise ValidationError({
                "office_name": "Office name cannot be empty.",
            })

        if self.pk != self.SINGLETON_ID:

            raise ValidationError({
                "id": "Only one system settings record is permitted.",
            })

    def __str__(self):

        return self.office_name


from django.contrib import admin

from .models import Currency, ExchangeRate


@admin.register(Currency)
class CurrencyAdmin(admin.ModelAdmin):

    list_display = (
        "code",
        "name_en",
        "name_fa",
        "symbol",
        "decimal_places",
        "is_active",
        "updated_at",
    )

    list_filter = (
        "is_active",
        "decimal_places",
    )

    search_fields = (
        "code",
        "name_en",
        "name_fa",
    )

    ordering = ("code",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    list_per_page = 25

    fieldsets = (
        (
            "Currency Information",
            {
                "fields": (
                    "code",
                    "name_en",
                    "name_fa",
                    "symbol",
                ),
            },
        ),
        (
            "Configuration",
            {
                "fields": (
                    "decimal_places",
                    "is_active",
                ),
            },
        ),
        (
            "System Information",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    def get_readonly_fields(self, request, obj=None):

        if obj:
            return self.readonly_fields + (
                "code",
                "decimal_places",
            )

        return self.readonly_fields

    def has_delete_permission(self, request, obj=None):

        return False


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):

    list_display = (
        "base_currency",
        "quote_currency",
        "unit_quantity",
        "buy_rate",
        "sell_rate",
        "effective_at",
        "created_by",
    )

    list_filter = (
        "base_currency",
        "quote_currency",
        "effective_at",
    )

    search_fields = (
        "base_currency__code",
        "quote_currency__code",
        "created_by__username",
        "notes",
    )

    ordering = (
        "-effective_at",
        "-id",
    )

    readonly_fields = (
        "created_by",
        "created_at",
    )

    list_select_related = (
        "base_currency",
        "quote_currency",
        "created_by",
    )

    date_hierarchy = "effective_at"

    list_per_page = 25

    fieldsets = (
        (
            "Currency Pair",
            {
                "fields": (
                    "base_currency",
                    "quote_currency",
                    "unit_quantity",
                ),
            },
        ),
        (
            "Exchange Rates",
            {
                "fields": (
                    "buy_rate",
                    "sell_rate",
                    "effective_at",
                ),
            },
        ),
        (
            "Additional Information",
            {
                "fields": (
                    "notes",
                    "created_by",
                    "created_at",
                ),
            },
        ),
    )

    def save_model(self, request, obj, form, change):

        if not change:
            obj.created_by = request.user

        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):

        if obj is not None:
            return False

        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):

        return False


from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        "username",
        "first_name",
        "last_name",
        "role",
        "is_active",
        "is_staff",
    )

    list_filter = (
        "role",
        "is_active",
        "is_staff",
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            "ExchangeWise Information",
            {
                "fields": (
                    "role",
                    "phone_number",
                ),
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "ExchangeWise Information",
            {
                "fields": (
                    "role",
                    "phone_number",
                ),
            },
        ),
    )


admin.site.site_header = "ExchangeWise Administration"
admin.site.site_title = "ExchangeWise Admin"
admin.site.index_title = "ExchangeWise Management"

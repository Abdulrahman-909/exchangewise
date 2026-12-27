
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db import transaction

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    def save_model(self, request, obj, form, change):

        with transaction.atomic():

            if change:

                previous = (
                    User.objects.select_for_update()
                    .get(pk=obj.pk)
                )

                security_fields = (
                    "role",
                    "is_active",
                    "is_staff",
                    "is_superuser",
                )

                changed_fields = (
                    set(form.changed_data)
                    if form is not None
                    else None
                )

                if changed_fields is not None:

                    for field in security_fields:

                        if field not in changed_fields:

                            setattr(
                                obj,
                                field,
                                getattr(previous, field),
                            )

                security_changed = any(
                    getattr(previous, field) != getattr(obj, field)
                    for field in security_fields
                )

                if changed_fields is not None:

                    security_changed |= bool(
                        changed_fields.intersection(
                            {"groups", "user_permissions"}
                        )
                    )

                obj.session_revision = previous.session_revision

                if security_changed:
                    obj.session_revision += 1

                # Password changes use the dedicated admin password form.
                obj.password = previous.password

            super().save_model(
                request,
                obj,
                form,
                change,
            )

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

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.currencies.models import Currency
from apps.system_settings.models import SystemSettings


User = get_user_model()


TEXT_FIELDS = frozenset({
    "office_name",
    "office_name_fa",
    "address",
    "phone_number",
    "email",
    "receipt_footer",
})


EDITABLE_FIELDS = TEXT_FIELDS | {
    "default_currency_id",
}


MAX_REVISION = 9223372036854775807


class SettingsConflictError(Exception):

    def __init__(self, current_revision):

        self.current_revision = current_revision

        super().__init__(
            "Settings have changed since they were loaded. "
            "Refresh the configuration before saving again."
        )


def get_system_settings():

    configuration = (
        SystemSettings.objects
        .select_related(
            "default_currency",
            "updated_by",
        )
        .filter(
            pk=SystemSettings.SINGLETON_ID,
        )
        .first()
    )

    if configuration is not None:

        return configuration

    # Reading a fresh installation must not write to the database.

    return SystemSettings()


def _validate_changes(changes):

    if not isinstance(changes, dict):

        raise ValidationError(
            "Settings changes must be an object."
        )

    if not changes:

        raise ValidationError(
            "Provide at least one settings field."
        )

    unknown_fields = set(changes) - EDITABLE_FIELDS

    if unknown_fields:

        raise ValidationError({
            "non_field_errors": [
                "Unsupported settings fields: "
                + ", ".join(
                    sorted(
                        str(field)
                        for field in unknown_fields
                    )
                ),
            ],
        })

    normalized = {}

    for field, value in changes.items():

        if field in TEXT_FIELDS:

            if not isinstance(value, str):

                raise ValidationError({
                    field: "A text value is required.",
                })

            normalized[field] = value.strip()

        elif field == "default_currency_id":

            if value is not None and (
                type(value) is not int
                or value <= 0
                or value > MAX_REVISION
            ):

                raise ValidationError({
                    field: "Select a valid currency.",
                })

            normalized[field] = value

    return normalized


def _validate_revision(expected_revision):

    if (
        type(expected_revision) is not int
        or expected_revision < 0
        or expected_revision > MAX_REVISION
    ):

        raise ValidationError({
            "expected_revision": "A valid settings revision is required.",
        })


@transaction.atomic
def update_system_settings(
    *,
    actor_id,
    expected_revision,
    changes,
):

    # Recheck the actor using the current database state.
    # The authorization decision must not rely on a stale user object.

    actor = (
        User.objects
        .select_for_update()
        .filter(pk=actor_id)
        .first()
    )

    if (
        actor is None
        or not actor.is_active
        or actor.role != User.Role.OWNER
    ):

        raise PermissionDenied(
            "Only an active owner may update system settings."
        )

    _validate_revision(expected_revision)

    changes = _validate_changes(changes)

    configuration, created = (
        SystemSettings.objects
        .select_for_update()
        .get_or_create(
            pk=SystemSettings.SINGLETON_ID,
        )
    )

    if configuration.revision != expected_revision:

        raise SettingsConflictError(
            current_revision=configuration.revision,
        )

    changed_fields = []

    for field, value in changes.items():

        if getattr(configuration, field) == value:

            continue

        if (
            field == "default_currency_id"
            and value is not None
        ):

            currency = (
                Currency.objects
                .select_for_update()
                .filter(
                    pk=value,
                    is_active=True,
                )
                .first()
            )

            if currency is None:

                raise ValidationError({
                    field: (
                        "Select an existing active currency."
                    ),
                })

        setattr(
            configuration,
            field,
            value,
        )

        changed_fields.append(field)

    # Identical updates do not change an existing revision or timestamp.

    if not created and not changed_fields:

        return configuration

    if configuration.revision >= MAX_REVISION:

        raise ValidationError(
            "The settings revision limit has been reached."
        )

    configuration.revision += 1

    configuration.updated_by = actor

    configuration.full_clean()

    configuration.save()

    return configuration

from django.db import connection

from apps.partners.models import Partner

from apps.remittances.models import RemittanceSequence

from .exceptions import (
    RemittanceValidationError,
    RemittanceNotFoundError,
    RemittanceConflictError,
)


MAX_SEQUENCE = 9223372036854775807


def next_remittance_number(*, partner_id, direction):

    if not connection.in_atomic_block:
        raise RuntimeError(
            "Number allocation requires an atomic transaction."
        )

    if type(partner_id) is not int or partner_id <= 0:
        raise RemittanceValidationError(
            "Invalid partner identifier."
        )

    if direction not in {"incoming", "outgoing"}:
        raise RemittanceValidationError(
            "Invalid remittance direction."
        )

    partner = (
        Partner.objects.select_for_update()
        .filter(pk=partner_id)
        .first()
    )

    if partner is None:
        raise RemittanceNotFoundError(
            "Partner does not exist."
        )

    if not partner.is_active:
        raise RemittanceValidationError(
            "Partner is inactive."
        )

    sequence, _ = (
        RemittanceSequence.objects.get_or_create(
            partner=partner,
            direction=direction,
            defaults={"last_number": 0},
        )
    )

    sequence = (
        RemittanceSequence.objects.select_for_update()
        .get(pk=sequence.pk)
    )

    if sequence.last_number >= MAX_SEQUENCE:
        raise RemittanceConflictError(
            "Remittance sequence exhausted."
        )

    sequence.last_number += 1

    sequence.save(
        update_fields=[
            "last_number",
            "updated_at",
        ]
    )

    return sequence.last_number

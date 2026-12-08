import re

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.partners.models import Partner

from .exceptions import (
    PartnerPermissionError,
    PartnerValidationError,
    PartnerConflictError,
)


def validate_management_user(user):

    if (
        user is None
        or not user.is_authenticated
        or not user.pk
    ):
        raise PartnerPermissionError(
            "Authentication is required."
        )

    User = get_user_model()

    current_user = (
        User.objects.select_for_update()
        .filter(pk=user.pk)
        .first()
    )

    if (
        current_user is None
        or not current_user.is_active
        or current_user.role not in {"owner", "manager"}
    ):
        raise PartnerPermissionError(
            "Partner management permission is required."
        )

    return current_user


def validate_text(value, field, max_length, required=False):

    if not isinstance(value, str):
        raise PartnerValidationError(
            f"{field} must be text."
        )

    value = value.strip()

    if required and not value:
        raise PartnerValidationError(
            f"{field} is required."
        )

    if len(value) > max_length or "\x00" in value:
        raise PartnerValidationError(
            f"Invalid {field}."
        )

    return value


@transaction.atomic
def create_partner(
    *,
    user,
    code,
    name,
    province,
    contact_person="",
    city="",
    phone="",
    address="",
    notes="",
):

    user = validate_management_user(user)

    code = validate_text(code, "Code", 12, True).upper()

    if re.fullmatch(r"[A-Z0-9]{1,12}", code) is None:
        raise PartnerValidationError(
            "Invalid partner code."
        )

    data = {
        "code": code,
        "name": validate_text(name, "Name", 150, True),
        "province": validate_text(
            province, "Province", 100, True
        ),
        "contact_person": validate_text(
            contact_person, "Contact person", 150
        ),
        "city": validate_text(city, "City", 100),
        "phone": validate_text(phone, "Phone", 30),
        "address": validate_text(address, "Address", 1000),
        "notes": validate_text(notes, "Notes", 2000),
        "created_by": user,
    }

    try:
        with transaction.atomic():
            return Partner.objects.create(**data)

    except IntegrityError:
        if Partner.objects.filter(code=code).exists():
            raise PartnerConflictError(
                "Partner code already exists."
            )
        raise


@transaction.atomic
def update_partner(*, user, partner_id, **changes):

    from .exceptions import PartnerNotFoundError

    user = validate_management_user(user)

    if type(partner_id) is not int or partner_id <= 0:
        raise PartnerValidationError("Invalid partner ID.")

    partner = (
        Partner.objects.select_for_update()
        .filter(pk=partner_id)
        .first()
    )

    if partner is None:
        raise PartnerNotFoundError(
            "Partner does not exist."
        )

    limits = {
        "name": 150,
        "province": 100,
        "contact_person": 150,
        "city": 100,
        "phone": 30,
        "address": 1000,
        "notes": 2000,
    }

    if not changes or set(changes) - set(limits):
        raise PartnerValidationError(
            "Invalid partner update fields."
        )

    for field, value in changes.items():

        value = validate_text(
            value,
            field,
            limits[field],
            required=field in {"name", "province"},
        )

        setattr(partner, field, value)

    partner.save(
        update_fields=[*changes.keys(), "updated_at"]
    )

    return partner

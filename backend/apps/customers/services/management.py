import re

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from apps.customers.models import Customer

from .exceptions import (
    CustomerPermissionError,
    CustomerValidationError,
    CustomerConflictError,
)


def validate_management_user(user):

    if (
        user is None
        or not user.is_authenticated
        or not user.pk
    ):
        raise CustomerPermissionError(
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
        raise CustomerPermissionError(
            "Customer management permission is required."
        )

    return current_user


def validate_text(value, field, max_length, required=False):

    if not isinstance(value, str):
        raise CustomerValidationError(
            f"{field} must be text."
        )

    value = value.strip()

    if required and not value:
        raise CustomerValidationError(
            f"{field} is required."
        )

    if len(value) > max_length or "\x00" in value:
        raise CustomerValidationError(
            f"Invalid {field}."
        )

    return value


@transaction.atomic
def create_customer(
    *,
    user,
    code,
    name,
    province="",
    city="",
    phone="",
    address="",
    notes="",
):

    user = validate_management_user(user)

    code = validate_text(code, "Code", 12, True).upper()

    if re.fullmatch(r"[A-Z0-9]{1,12}", code) is None:
        raise CustomerValidationError(
            "Invalid customer code."
        )

    data = {
        "code": code,
        "name": validate_text(name, "Name", 150, True),
        "province": validate_text(
            province, "Province", 100
        ),
        "city": validate_text(city, "City", 100),
        "phone": validate_text(phone, "Phone", 30),
        "address": validate_text(address, "Address", 1000),
        "notes": validate_text(notes, "Notes", 2000),
        "created_by": user,
    }

    try:
        with transaction.atomic():
            return Customer.objects.create(**data)

    except IntegrityError:
        if Customer.objects.filter(code=code).exists():
            raise CustomerConflictError(
                "Customer code already exists."
            )
        raise


@transaction.atomic
def update_customer(*, user, customer_id, **changes):

    from .exceptions import CustomerNotFoundError

    user = validate_management_user(user)

    if type(customer_id) is not int or customer_id <= 0:
        raise CustomerValidationError("Invalid customer ID.")

    customer = (
        Customer.objects.select_for_update()
        .filter(pk=customer_id)
        .first()
    )

    if customer is None:
        raise CustomerNotFoundError(
            "Customer does not exist."
        )

    limits = {
        "name": 150,
        "province": 100,
        "city": 100,
        "phone": 30,
        "address": 1000,
        "notes": 2000,
    }

    if not changes or set(changes) - set(limits):
        raise CustomerValidationError(
            "Invalid customer update fields."
        )

    for field, value in changes.items():

        value = validate_text(
            value,
            field,
            limits[field],
            required=field == "name",
        )

        setattr(customer, field, value)

    customer.save(
        update_fields=[*changes.keys(), "updated_at"]
    )

    return customer

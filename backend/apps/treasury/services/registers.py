from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from ..models import CashRegister

from .exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    CashRegisterNotFoundError,
    InvalidCashRegisterError,
)

from .validators import (
    validate_management_user,
    validate_view_user,
    validate_positive_id,
    validate_text,
)


User = get_user_model()


def lock_management_user(user):

    validate_management_user(user)

    try:

        locked_user = (
            User.objects
            .select_for_update()
            .get(pk=user.pk)
        )

    except User.DoesNotExist:

        raise TreasuryPermissionError(
            "The user does not exist."
        )

    return validate_management_user(locked_user)


def validate_register_code(code):

    code = validate_text(
        code,
        field_name="Register code",
        max_length=30,
    ).upper()

    if len(code) > 30:

        raise InvalidCashRegisterError(
            "Register code cannot exceed 30 characters."
        )

    if not all(
        char in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
        for char in code
    ):

        raise InvalidCashRegisterError(
            "Register code contains invalid characters."
        )

    return code


@transaction.atomic
def create_cash_register(
    *,
    user,
    code,
    name_en,
    name_fa,
    description="",
):

    lock_management_user(user)

    code = validate_register_code(code)

    name_en = validate_text(
        name_en,
        field_name="English name",
        max_length=150,
    )

    name_fa = validate_text(
        name_fa,
        field_name="Dari name",
        max_length=150,
    )

    description = validate_text(
        description,
        field_name="Description",
        max_length=1000,
        required=False,
    )

    if CashRegister.objects.filter(
        code__iexact=code,
    ).exists():

        raise InvalidCashRegisterError(
            "Register code already exists."
        )

    try:

        with transaction.atomic():

            return CashRegister.objects.create(
                code=code,
                name_en=name_en,
                name_fa=name_fa,
                description=description,
                is_active=True,
            )

    except IntegrityError:

        if CashRegister.objects.filter(
            code__iexact=code,
        ).exists():

            raise InvalidCashRegisterError(
                "Register code already exists."
            )

        raise


def get_cash_register(
    *,
    user,
    register_id,
):

    validate_view_user(user)

    register_id = validate_positive_id(
        register_id,
        field_name="Register ID",
    )

    try:

        return CashRegister.objects.get(
            pk=register_id,
        )

    except CashRegister.DoesNotExist:

        raise CashRegisterNotFoundError(
            "Cash register does not exist."
        )


def list_cash_registers(
    *,
    user,
    include_inactive=False,
):

    validate_view_user(user)

    if type(include_inactive) is not bool:

        raise TreasuryValidationError(
            "include_inactive must be a boolean."
        )

    queryset = CashRegister.objects.all()

    if not include_inactive:

        queryset = queryset.filter(
            is_active=True,
        )

    return list(
        queryset.order_by("code", "pk")
    )


@transaction.atomic
def update_cash_register(
    *,
    user,
    register_id,
    name_en=None,
    name_fa=None,
    description=None,
):

    lock_management_user(user)

    register_id = validate_positive_id(
        register_id,
        field_name="Register ID",
    )

    try:

        register = (
            CashRegister.objects
            .select_for_update()
            .get(pk=register_id)
        )

    except CashRegister.DoesNotExist:

        raise CashRegisterNotFoundError(
            "Cash register does not exist."
        )

    changed_fields = []

    if name_en is not None:

        name_en = validate_text(
            name_en,
            field_name="English name",
            max_length=150,
        )

        if register.name_en != name_en:

            register.name_en = name_en
            changed_fields.append("name_en")

    if name_fa is not None:

        name_fa = validate_text(
            name_fa,
            field_name="Dari name",
            max_length=150,
        )

        if register.name_fa != name_fa:

            register.name_fa = name_fa
            changed_fields.append("name_fa")

    if description is not None:

        description = validate_text(
            description,
            field_name="Description",
            max_length=1000,
            required=False,
        )

        if register.description != description:

            register.description = description
            changed_fields.append("description")

    if changed_fields:

        register.save(
            update_fields=[
                *changed_fields,
                "updated_at",
            ]
        )

    return register

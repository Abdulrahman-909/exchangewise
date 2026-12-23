import re

from django.db import IntegrityError, transaction

from apps.expenses.models import IncomeExpenseCategory

from .exceptions import (
    ExpenseValidationError,
    ExpenseNotFoundError,
    ExpenseConflictError,
)

from .validators import (
    lock_manager,
    positive_id,
    validate_text,
)


def validate_category_code(code):

    code = validate_text(
        code,
        "Category code",
        20,
    ).upper()

    if not re.fullmatch(
        r"[A-Z0-9][A-Z0-9_-]{0,19}",
        code,
    ):

        raise ExpenseValidationError(
            "Category code contains invalid characters."
        )

    return code


@transaction.atomic
def create_category(
    *,
    user,
    code,
    name_en,
    kind,
    name_fa="",
    description="",
):

    user = lock_manager(user)

    code = validate_category_code(code)

    name_en = validate_text(
        name_en,
        "English name",
        150,
    )

    name_fa = validate_text(
        name_fa,
        "Dari name",
        150,
        required=False,
    )

    description = validate_text(
        description,
        "Description",
        1000,
        required=False,
    )

    if kind not in IncomeExpenseCategory.Kind.values:

        raise ExpenseValidationError(
            "Category kind must be income or expense."
        )

    if IncomeExpenseCategory.objects.filter(
        code=code,
    ).exists():

        raise ExpenseConflictError(
            "A category with this code already exists."
        )

    try:

        with transaction.atomic():

            return IncomeExpenseCategory.objects.create(

                code=code,

                name_en=name_en,

                name_fa=name_fa,

                kind=kind,

                description=description,

                created_by=user,
            )

    except IntegrityError as exc:

        cause = exc.__cause__

        if getattr(cause, "sqlstate", None) == "23505":

            raise ExpenseConflictError(
                "A category with this code already exists."
            ) from exc

        raise


@transaction.atomic
def update_category(
    *,
    user,
    category_id,
    **changes,
):

    lock_manager(user)

    category_id = positive_id(
        category_id,
        "Category ID",
    )

    allowed_fields = {
        "name_en",
        "name_fa",
        "description",
        "is_active",
    }

    if set(changes) - allowed_fields:

        raise ExpenseValidationError(
            "Category code and kind cannot be changed."
        )

    category = (
        IncomeExpenseCategory.objects
        .select_for_update()
        .filter(pk=category_id)
        .first()
    )

    if category is None:

        raise ExpenseNotFoundError(
            "Income or expense category does not exist."
        )

    text_fields = {

        "name_en": ("English name", 150, True),

        "name_fa": ("Dari name", 150, False),

        "description": ("Description", 1000, False),
    }

    for field, value in changes.items():

        if field == "is_active":

            if type(value) is not bool:

                raise ExpenseValidationError(
                    "Active status must be a boolean."
                )

        else:

            label, max_length, required = text_fields[field]

            value = validate_text(

                value,

                label,

                max_length,

                required=required,
            )

        setattr(
            category,
            field,
            value,
        )

    if changes:

        category.save(
            update_fields=[
                *changes.keys(),
                "updated_at",
            ]
        )

    return category

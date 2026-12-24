from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction


User = get_user_model()


def _require_owner(user):

    if (
        user is None
        or not user.is_active
        or user.role != User.Role.OWNER
    ):

        raise PermissionDenied(
            "Only active owners can manage system users."
        )

    return user


def _lock_owner(actor_id):

    actor = (
        User.objects.select_for_update()
        .filter(pk=actor_id)
        .first()
    )

    return _require_owner(actor)


def _lock_owner_and_target(actor_id, user_id):

    users = {
        user.pk: user

        for user in (
            User.objects.select_for_update()
            .filter(pk__in=[actor_id, user_id])
            .order_by("pk")
        )
    }

    actor = _require_owner(
        users.get(actor_id)
    )

    target = users.get(user_id)

    if target is None:

        raise User.DoesNotExist(
            "User not found."
        )

    return actor, target


def _require_manageable_target(target):

    if target.is_staff or target.is_superuser:

        raise PermissionDenied(
            "Django administrative accounts must be managed "
            "through the administrative interface."
        )


def _validate_text(
    value,
    field,
    max_length,
    *,
    required=False,
):

    if not isinstance(value, str):

        raise ValidationError({
            field: "This field must be text.",
        })

    value = value.strip()

    if required and not value:

        raise ValidationError({
            field: "This field is required.",
        })

    if len(value) > max_length:

        raise ValidationError({
            field: (
                f"Ensure this value has at most "
                f"{max_length} characters."
            ),
        })

    return value


def _validate_role(role):

    if (
        not isinstance(role, str)
        or role not in User.Role.values
    ):

        raise ValidationError({
            "role": "Invalid user role.",
        })

    return role


def _validate_new_password(password, user):

    if (
        not isinstance(password, str)
        or not password
        or len(password) > 256
    ):

        raise ValidationError({
            "password": "Provide a valid password of at most 256 characters.",
        })

    try:

        validate_password(
            password,
            user=user,
        )

    except ValidationError as error:

        raise ValidationError({
            "password": error.messages,
        }) from error


@transaction.atomic
def create_managed_user(
    *,
    actor_id,
    username,
    password,
    role=User.Role.VIEWER,
    first_name="",
    last_name="",
    email="",
    phone_number="",
):

    _lock_owner(actor_id)

    username = User.normalize_username(
        _validate_text(
            username,
            "username",
            150,
            required=True,
        ),
    )

    user = User(

        username=username,

        first_name=_validate_text(
            first_name,
            "first_name",
            150,
        ),

        last_name=_validate_text(
            last_name,
            "last_name",
            150,
        ),

        email=User.objects.normalize_email(
            _validate_text(
                email,
                "email",
                254,
            )
        ),

        phone_number=_validate_text(
            phone_number,
            "phone_number",
            30,
        ),

        role=_validate_role(role),

        is_active=True,

        is_staff=False,

        is_superuser=False,
    )

    user.full_clean(
        exclude=["password"],
    )

    _validate_new_password(
        password,
        user,
    )

    user.set_password(password)

    try:

        with transaction.atomic():

            user.save(force_insert=True)

    except IntegrityError as error:

        if User.objects.filter(
            username=user.username,
        ).exists():

            raise ValidationError({
                "username": "A user with this username already exists.",
            }) from error

        raise

    return user


@transaction.atomic
def update_managed_user_profile(
    *,
    actor_id,
    user_id,
    changes,
):

    _, user = _lock_owner_and_target(
        actor_id,
        user_id,
    )

    _require_manageable_target(user)

    if not isinstance(changes, dict):

        raise ValidationError(
            "Profile changes must be a dictionary."
        )

    field_lengths = {
        "first_name": 150,
        "last_name": 150,
        "email": 254,
        "phone_number": 30,
    }

    unknown_fields = (
        set(changes) - set(field_lengths)
    )

    if unknown_fields:

        raise ValidationError({
            "fields": "Unsupported profile fields: "
            + ", ".join(
                sorted(map(str, unknown_fields))
            ),
        })

    updated_fields = []

    for field, value in changes.items():

        value = _validate_text(
            value,
            field,
            field_lengths[field],
        )

        if field == "email":

            value = User.objects.normalize_email(
                value,
            )

        if getattr(user, field) != value:

            setattr(
                user,
                field,
                value,
            )

            updated_fields.append(field)

    if updated_fields:

        user.full_clean(
            exclude=["password"],
        )

        user.save(
            update_fields=[
                *updated_fields,
                "updated_at",
            ],
        )

    return user


@transaction.atomic
def change_managed_user_role(
    *,
    actor_id,
    user_id,
    role,
):

    actor, user = _lock_owner_and_target(
        actor_id,
        user_id,
    )

    _require_manageable_target(user)

    role = _validate_role(role)

    if actor.pk == user.pk:

        raise PermissionDenied(
            "You cannot change your own role."
        )

    if user.role == role:

        return user

    user.role = role

    user.session_revision += 1

    user.full_clean(
        exclude=["password"],
    )

    user.save(
        update_fields=[
            "role",
            "session_revision",
            "updated_at",
        ],
    )

    return user


@transaction.atomic
def set_managed_user_active(
    *,
    actor_id,
    user_id,
    is_active,
):

    actor, user = _lock_owner_and_target(
        actor_id,
        user_id,
    )

    _require_manageable_target(user)

    if type(is_active) is not bool:

        raise ValidationError({
            "is_active": "A boolean value is required.",
        })

    if actor.pk == user.pk and not is_active:

        raise PermissionDenied(
            "You cannot deactivate your own account."
        )

    if user.is_active == is_active:

        return user

    user.is_active = is_active

    user.session_revision += 1

    user.save(
        update_fields=[
            "is_active",
            "session_revision",
            "updated_at",
        ],
    )

    return user


def _save_new_password(user, new_password):

    _validate_new_password(
        new_password,
        user,
    )

    if user.check_password(new_password):

        raise ValidationError({
            "password": (
                "The new password must differ "
                "from the current password."
            ),
        })

    user.set_password(new_password)

    user.session_revision += 1

    user.save(
        update_fields=[
            "password",
            "session_revision",
            "updated_at",
        ],
    )

    return user


@transaction.atomic
def reset_managed_user_password(
    *,
    actor_id,
    user_id,
    new_password,
):

    actor, user = _lock_owner_and_target(
        actor_id,
        user_id,
    )

    _require_manageable_target(user)

    if actor.pk == user.pk:

        raise PermissionDenied(
            "Use the change password operation "
            "to change your own password."
        )

    return _save_new_password(
        user,
        new_password,
    )


@transaction.atomic
def change_own_password(
    *,
    actor_id,
    current_password,
    new_password,
):

    user = (
        User.objects.select_for_update()
        .filter(pk=actor_id)
        .first()
    )

    if user is None or not user.is_active:

        raise PermissionDenied(
            "An active user account is required."
        )

    if (
        not isinstance(current_password, str)
        or not current_password
        or len(current_password) > 4096
    ):

        raise ValidationError({
            "current_password": (
                "Provide your current password."
            ),
        })

    if not user.check_password(
        current_password,
    ):

        raise ValidationError({
            "current_password": (
                "The current password is incorrect."
            ),
        })

    return _save_new_password(
        user,
        new_password,
    )


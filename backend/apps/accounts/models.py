
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.crypto import salted_hmac


class User(AbstractUser):

    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        MANAGER = "manager", "Manager"
        ACCOUNTANT = "accountant", "Accountant"
        CASHIER = "cashier", "Cashier"
        VIEWER = "viewer", "Viewer"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.VIEWER,
        db_index=True,
    )

    phone_number = models.CharField(
        max_length=30,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )


    session_revision = models.PositiveBigIntegerField(
        default=0,
        editable=False,
    )

    def _get_session_auth_hash(self, secret=None):

        base_hash = super()._get_session_auth_hash(
            secret=secret,
        )

        if self.session_revision == 0:

            return base_hash

        return salted_hmac(
            "apps.accounts.User.session_revision",
            f"{base_hash}:{self.session_revision}",
            secret=secret,
            algorithm="sha256",
        ).hexdigest()

    def __str__(self):
        return self.get_full_name() or self.username

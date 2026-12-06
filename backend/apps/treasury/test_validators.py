from datetime import datetime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from .test_models import TreasuryFixtures

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    InvalidCashAmountError,
    InvalidCashRegisterError,
    InactiveCashRegisterError,
    InvalidRegisterAccountError,
    InvalidCashSessionError,
    SessionNotOpenError,
)

from .services.validators import (
    validate_management_user,
    validate_operation_user,
    validate_view_user,
    validate_positive_id,
    validate_business_date,
    validate_text,
    validate_cash_amount,
    validate_active_register,
    validate_active_register_account,
    validate_open_session,
)


User = get_user_model()


class TreasuryUserValidatorTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.manager = User.objects.create_user(
            username="treasury_manager",
            role=User.Role.MANAGER,
        )

        cls.accountant = User.objects.create_user(
            username="treasury_accountant",
            role=User.Role.ACCOUNTANT,
        )

        cls.cashier = User.objects.create_user(
            username="treasury_cashier",
            role=User.Role.CASHIER,
        )

    def test_owner_management_allowed(self):

        self.assertEqual(
            validate_management_user(self.owner),
            self.owner,
        )

    def test_manager_management_allowed(self):

        self.assertEqual(
            validate_management_user(self.manager),
            self.manager,
        )

    def test_cashier_management_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            validate_management_user(self.cashier)

    def test_accountant_management_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            validate_management_user(self.accountant)

    def test_operation_roles_allowed(self):

        for user in (
            self.owner,
            self.manager,
            self.cashier,
        ):

            with self.subTest(role=user.role):

                self.assertEqual(
                    validate_operation_user(user),
                    user,
                )

    def test_accountant_operation_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            validate_operation_user(self.accountant)

    def test_all_view_roles_allowed(self):

        for user in (
            self.owner,
            self.manager,
            self.accountant,
            self.cashier,
        ):

            with self.subTest(role=user.role):

                self.assertEqual(
                    validate_view_user(user),
                    user,
                )

    def test_anonymous_user_rejected(self):

        with self.assertRaises(TreasuryPermissionError):

            validate_view_user(AnonymousUser())

    def test_inactive_user_rejected(self):

        self.owner.is_active = False

        with self.assertRaises(TreasuryPermissionError):

            validate_management_user(self.owner)

    def test_unsaved_user_rejected(self):

        user = User(
            username="unsaved_user",
            role=User.Role.OWNER,
        )

        with self.assertRaises(TreasuryPermissionError):

            validate_management_user(user)


class TreasuryInputValidatorTests(TreasuryFixtures):

    def test_valid_positive_id(self):

        self.assertEqual(
            validate_positive_id(1),
            1,
        )

    def test_invalid_ids_rejected(self):

        for value in (
            None,
            True,
            False,
            0,
            -1,
            "1",
            1.5,
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    TreasuryValidationError
                ):

                    validate_positive_id(value)

    def test_default_business_date(self):

        self.assertEqual(
            validate_business_date(),
            timezone.localdate(),
        )

    def test_past_business_date_allowed(self):

        yesterday = (
            timezone.localdate()
            - timedelta(days=1)
        )

        self.assertEqual(
            validate_business_date(yesterday),
            yesterday,
        )

    def test_future_business_date_rejected(self):

        tomorrow = (
            timezone.localdate()
            + timedelta(days=1)
        )

        with self.assertRaises(
            TreasuryValidationError
        ):

            validate_business_date(tomorrow)

    def test_invalid_business_date_rejected(self):

        for value in (
            "2026-01-01",
            123,
            datetime.now(),
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    TreasuryValidationError
                ):

                    validate_business_date(value)

    def test_text_is_trimmed(self):

        self.assertEqual(
            validate_text(
                "  Main Register  ",
                field_name="Name",
                max_length=150,
            ),
            "Main Register",
        )

    def test_empty_required_text_rejected(self):

        with self.assertRaises(
            TreasuryValidationError
        ):

            validate_text(
                "   ",
                field_name="Name",
                max_length=150,
            )

    def test_optional_empty_text_allowed(self):

        self.assertEqual(
            validate_text(
                "",
                field_name="Notes",
                max_length=1000,
                required=False,
            ),
            "",
        )

    def test_long_text_rejected(self):

        with self.assertRaises(
            TreasuryValidationError
        ):

            validate_text(
                "A" * 151,
                field_name="Name",
                max_length=150,
            )

    def test_non_string_text_rejected(self):

        with self.assertRaises(
            TreasuryValidationError
        ):

            validate_text(
                123,
                field_name="Name",
                max_length=150,
            )


class TreasuryAmountValidatorTests(TreasuryFixtures):

    def test_valid_cash_amount(self):

        self.assertEqual(
            validate_cash_amount(
                "1000.25",
                self.afn,
            ),
            Decimal("1000.25"),
        )

    def test_zero_amount_rejected(self):

        with self.assertRaises(
            InvalidCashAmountError
        ):

            validate_cash_amount(
                "0",
                self.afn,
            )

    def test_zero_amount_allowed_when_requested(self):

        self.assertEqual(
            validate_cash_amount(
                "0",
                self.afn,
                allow_zero=True,
            ),
            Decimal("0"),
        )

    def test_negative_amount_rejected(self):

        with self.assertRaises(
            InvalidCashAmountError
        ):

            validate_cash_amount(
                "-100",
                self.afn,
            )

    def test_invalid_precision_rejected(self):

        with self.assertRaises(
            InvalidCashAmountError
        ):

            validate_cash_amount(
                "100.001",
                self.afn,
            )

    def test_nonfinite_amounts_rejected(self):

        for value in (
            "NaN",
            "Infinity",
            "-Infinity",
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidCashAmountError
                ):

                    validate_cash_amount(
                        value,
                        self.afn,
                    )

    def test_float_and_boolean_rejected(self):

        for value in (
            100.25,
            True,
            False,
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    InvalidCashAmountError
                ):

                    validate_cash_amount(
                        value,
                        self.afn,
                    )

    def test_inactive_currency_rejected(self):

        self.afn.is_active = False

        with self.assertRaises(
            InvalidCashAmountError
        ):

            validate_cash_amount(
                "100",
                self.afn,
            )


class TreasuryObjectValidatorTests(TreasuryFixtures):

    def test_valid_register_allowed(self):

        self.assertEqual(
            validate_active_register(self.register),
            self.register,
        )

    def test_missing_register_rejected(self):

        with self.assertRaises(
            InvalidCashRegisterError
        ):

            validate_active_register(None)

    def test_inactive_register_rejected(self):

        self.register.is_active = False

        with self.assertRaises(
            InactiveCashRegisterError
        ):

            validate_active_register(self.register)

    def test_valid_register_account_allowed(self):

        self.assertEqual(
            validate_active_register_account(
                self.register_account
            ),
            self.register_account,
        )

    def test_inactive_mapping_rejected(self):

        self.register_account.is_active = False

        with self.assertRaises(
            InvalidRegisterAccountError
        ):

            validate_active_register_account(
                self.register_account
            )

    def test_inactive_ledger_account_rejected(self):

        self.register_account.account.is_active = False

        with self.assertRaises(
            InvalidRegisterAccountError
        ):

            validate_active_register_account(
                self.register_account
            )

    def test_nonpostable_ledger_account_rejected(self):

        self.register_account.account.is_postable = False

        with self.assertRaises(
            InvalidRegisterAccountError
        ):

            validate_active_register_account(
                self.register_account
            )

    def test_nonasset_ledger_account_rejected(self):

        self.register_account.account.account_type = "equity"

        with self.assertRaises(
            InvalidRegisterAccountError
        ):

            validate_active_register_account(
                self.register_account
            )

    def test_mapping_currency_mismatch_rejected(self):

        self.register_account.account.currency_id = self.usd.pk

        with self.assertRaises(
            InvalidRegisterAccountError
        ):

            validate_active_register_account(
                self.register_account
            )

    def test_inactive_mapping_currency_rejected(self):

        self.register_account.currency.is_active = False

        with self.assertRaises(
            InvalidRegisterAccountError
        ):

            validate_active_register_account(
                self.register_account
            )

    def test_valid_open_session_allowed(self):

        self.assertEqual(
            validate_open_session(
                self.session,
                register_id=self.register.pk,
                business_date=self.today,
            ),
            self.session,
        )

    def test_closed_session_rejected(self):

        self.session.status = "closed"

        with self.assertRaises(
            SessionNotOpenError
        ):

            validate_open_session(self.session)

    def test_session_register_mismatch_rejected(self):

        with self.assertRaises(
            InvalidCashSessionError
        ):

            validate_open_session(
                self.session,
                register_id=self.second_register.pk,
            )

    def test_session_date_mismatch_rejected(self):

        with self.assertRaises(
            InvalidCashSessionError
        ):

            validate_open_session(
                self.session,
                business_date=(
                    self.today
                    - timedelta(days=1)
                ),
            )

    def test_missing_session_rejected(self):

        with self.assertRaises(
            InvalidCashSessionError
        ):

            validate_open_session(None)

    def test_inactive_session_register_rejected(self):

        self.session.register.is_active = False

        with self.assertRaises(
            InactiveCashRegisterError
        ):

            validate_open_session(self.session)

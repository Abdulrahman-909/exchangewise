from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

from .models import CashRegister
from .test_models import TreasuryFixtures

from .services.registers import (
    create_cash_register,
    get_cash_register,
    list_cash_registers,
    update_cash_register,
)

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    CashRegisterNotFoundError,
    InvalidCashRegisterError,
)


User = get_user_model()


class CashRegisterServiceTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.manager = User.objects.create_user(
            username="register_manager",
            role=User.Role.MANAGER,
        )

        cls.cashier = User.objects.create_user(
            username="register_cashier",
            role=User.Role.CASHIER,
        )

        cls.accountant = User.objects.create_user(
            username="register_accountant",
            role=User.Role.ACCOUNTANT,
        )

    def create_register(self, **overrides):

        data = {
            "user": self.owner,
            "code": "TEST-NEW",
            "name_en": "New Register",
            "name_fa": "New Register Dari",
            "description": "Test register",
        }

        data.update(overrides)

        return create_cash_register(**data)

    def test_owner_can_create_register(self):

        register = self.create_register()

        self.assertIsNotNone(register.pk)
        self.assertEqual(register.code, "TEST-NEW")
        self.assertTrue(register.is_active)

        self.assertTrue(
            CashRegister.objects.filter(
                pk=register.pk,
            ).exists()
        )

    def test_manager_can_create_register(self):

        register = self.create_register(
            user=self.manager,
        )

        self.assertIsNotNone(register.pk)

    def test_cashier_cannot_create_register(self):

        with self.assertRaises(TreasuryPermissionError):

            self.create_register(
                user=self.cashier,
            )

    def test_accountant_cannot_create_register(self):

        with self.assertRaises(TreasuryPermissionError):

            self.create_register(
                user=self.accountant,
            )

    def test_anonymous_user_cannot_create_register(self):

        with self.assertRaises(TreasuryPermissionError):

            self.create_register(
                user=AnonymousUser(),
            )

    def test_inactive_user_cannot_create_register(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(
            is_active=False,
        )

        with self.assertRaises(TreasuryPermissionError):

            self.create_register(
                user=self.manager,
            )

    def test_changed_user_role_is_rechecked(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(
            role=User.Role.CASHIER,
        )

        with self.assertRaises(TreasuryPermissionError):

            self.create_register(
                user=self.manager,
            )

    def test_register_code_is_normalized(self):

        register = self.create_register(
            code="  new-cash_01  ",
        )

        self.assertEqual(
            register.code,
            "NEW-CASH_01",
        )

    def test_duplicate_register_code_rejected(self):

        with self.assertRaisesMessage(
            InvalidCashRegisterError,
            "Register code already exists.",
        ):

            self.create_register(code="MAIN")

    def test_case_insensitive_duplicate_rejected(self):

        with self.assertRaises(
            InvalidCashRegisterError
        ):

            self.create_register(code="main")

    def test_invalid_register_codes_rejected(self):

        for code in (
            "",
            " ",
            "CASH 01",
            "CASH@01",
            "CASH/01",
            "A" * 31,
            None,
            123,
        ):

            with self.subTest(code=code):

                with self.assertRaises(
                    TreasuryValidationError
                ):

                    self.create_register(code=code)

    def test_invalid_names_rejected(self):

        for field in ("name_en", "name_fa"):

            for value in ("", " ", None, "A" * 151):

                with self.subTest(
                    field=field,
                    value=value,
                ):

                    with self.assertRaises(
                        TreasuryValidationError
                    ):

                        self.create_register(
                            **{field: value}
                        )

    def test_description_length_rejected(self):

        with self.assertRaises(
            TreasuryValidationError
        ):

            self.create_register(
                description="A" * 1001,
            )

    def test_register_text_is_trimmed(self):

        register = self.create_register(
            name_en="  New Register  ",
            name_fa="  Dari Register  ",
            description="  Notes  ",
        )

        self.assertEqual(
            register.name_en,
            "New Register",
        )

        self.assertEqual(
            register.name_fa,
            "Dari Register",
        )

        self.assertEqual(
            register.description,
            "Notes",
        )

    def test_get_register_allowed_for_all_roles(self):

        for user in (
            self.owner,
            self.manager,
            self.accountant,
            self.cashier,
        ):

            with self.subTest(role=user.role):

                result = get_cash_register(
                    user=user,
                    register_id=self.register.pk,
                )

                self.assertEqual(
                    result.pk,
                    self.register.pk,
                )

    def test_missing_register_rejected(self):

        missing_id = (
            CashRegister.objects
            .order_by("-pk")
            .first()
            .pk + 1
        )

        with self.assertRaises(
            CashRegisterNotFoundError
        ):

            get_cash_register(
                user=self.owner,
                register_id=missing_id,
            )

    def test_invalid_register_id_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(value=value):

                with self.assertRaises(
                    TreasuryValidationError
                ):

                    get_cash_register(
                        user=self.owner,
                        register_id=value,
                    )

    def test_list_registers_excludes_inactive(self):

        CashRegister.objects.filter(
            pk=self.second_register.pk,
        ).update(is_active=False)

        result = list_cash_registers(
            user=self.owner,
        )

        ids = [item.pk for item in result]

        self.assertIn(
            self.register.pk,
            ids,
        )

        self.assertNotIn(
            self.second_register.pk,
            ids,
        )

    def test_list_registers_includes_inactive(self):

        CashRegister.objects.filter(
            pk=self.second_register.pk,
        ).update(is_active=False)

        result = list_cash_registers(
            user=self.owner,
            include_inactive=True,
        )

        ids = [item.pk for item in result]

        self.assertIn(self.register.pk, ids)
        self.assertIn(self.second_register.pk, ids)

    def test_register_list_is_ordered(self):

        self.create_register(code="AAA")

        result = list_cash_registers(
            user=self.owner,
        )

        codes = [item.code for item in result]

        self.assertEqual(codes, sorted(codes))

    def test_invalid_include_inactive_rejected(self):

        for value in ("true", 1, None):

            with self.subTest(value=value):

                with self.assertRaises(
                    TreasuryValidationError
                ):

                    list_cash_registers(
                        user=self.owner,
                        include_inactive=value,
                    )

    def test_owner_can_update_register(self):

        result = update_cash_register(
            user=self.owner,
            register_id=self.register.pk,
            name_en="Updated Register",
            name_fa="Updated Dari Name",
            description="Updated description",
        )

        result.refresh_from_db()

        self.assertEqual(
            result.name_en,
            "Updated Register",
        )

        self.assertEqual(
            result.name_fa,
            "Updated Dari Name",
        )

        self.assertEqual(
            result.description,
            "Updated description",
        )

        self.assertEqual(result.code, "MAIN")

    def test_manager_can_update_register(self):

        result = update_cash_register(
            user=self.manager,
            register_id=self.register.pk,
            name_en="Manager Updated",
        )

        self.assertEqual(
            result.name_en,
            "Manager Updated",
        )

    def test_unauthorized_update_rejected(self):

        for user in (
            self.cashier,
            self.accountant,
            AnonymousUser(),
        ):

            with self.subTest(user=user):

                with self.assertRaises(
                    TreasuryPermissionError
                ):

                    update_cash_register(
                        user=user,
                        register_id=self.register.pk,
                        name_en="Unauthorized",
                    )

        self.register.refresh_from_db()

        self.assertEqual(
            self.register.name_en,
            "Main Register",
        )

    def test_invalid_update_preserves_original_data(self):

        original_name = self.register.name_en
        original_description = self.register.description

        with self.assertRaises(
            TreasuryValidationError
        ):

            update_cash_register(
                user=self.owner,
                register_id=self.register.pk,
                name_en="New Name",
                description="A" * 1001,
            )

        self.register.refresh_from_db()

        self.assertEqual(
            self.register.name_en,
            original_name,
        )

        self.assertEqual(
            self.register.description,
            original_description,
        )

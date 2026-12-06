from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

from apps.accounting.models import Account
from apps.accounting.services.posting import post_journal_entry
from apps.accounting.services.reversal import reverse_journal_entry

from .models import CashRegister, CashRegisterAccount
from .test_models import TreasuryFixtures

from .services.register_accounts import (
    create_register_account,
    get_register_account,
    list_register_accounts,
)

from .services.exceptions import (
    TreasuryPermissionError,
    TreasuryValidationError,
    CashRegisterNotFoundError,
    RegisterAccountNotFoundError,
    InvalidRegisterAccountError,
    InactiveCashRegisterError,
)


User = get_user_model()


class RegisterAccountServiceTests(TreasuryFixtures):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.manager = User.objects.create_user(
            username="mapping_manager",
            password="test-password",
            role="manager",
        )

        cls.cashier = User.objects.create_user(
            username="mapping_cashier",
            password="test-password",
            role="cashier",
        )

        cls.accountant = User.objects.create_user(
            username="mapping_accountant",
            password="test-password",
            role="accountant",
        )

        cls.configuration_register = CashRegister.objects.create(
            code="MAPPING-SERVICE",
            name_en="Mapping Service Register",
            name_fa="Mapping Service Register",
        )

        cls.new_account = Account.objects.create(
            code="TEST-MAPPING-AFN",
            name_en="Mapping Account",
            name_fa="Mapping Account",
            account_type="asset",
            currency=cls.afn,
            is_postable=True,
        )

    def create_mapping(self, **overrides):

        data = {
            "user": self.owner,
            "register_id": self.configuration_register.pk,
            "currency_id": self.afn.pk,
            "account_id": self.new_account.pk,
        }

        data.update(overrides)

        return create_register_account(**data)

    def post_history(self):

        return post_journal_entry(
            user=self.owner,
            description="Register mapping history",
            source_type="manual",
            source_reference="MAPPING-SERVICE-001",
            entry_date=self.today,
            lines=[
                {
                    "account_id": self.new_account.pk,
                    "debit": "1000.00",
                },
                {
                    "account_id": self.capital.pk,
                    "credit": "1000.00",
                },
            ],
        )

    def test_owner_can_create_mapping(self):

        mapping = self.create_mapping()

        self.assertTrue(mapping.is_active)
        self.assertEqual(
            mapping.account_id,
            self.new_account.pk,
        )
        self.assertEqual(
            mapping.register_id,
            self.configuration_register.pk,
        )
        self.assertEqual(
            mapping.currency_id,
            self.afn.pk,
        )

    def test_manager_can_create_mapping(self):

        mapping = self.create_mapping(
            user=self.manager,
        )

        self.assertIsNotNone(mapping.pk)

    def test_cashier_cannot_create_mapping(self):

        with self.assertRaises(TreasuryPermissionError):

            self.create_mapping(user=self.cashier)

    def test_accountant_cannot_create_mapping(self):

        with self.assertRaises(TreasuryPermissionError):

            self.create_mapping(user=self.accountant)

    def test_anonymous_cannot_create_mapping(self):

        with self.assertRaises(TreasuryPermissionError):

            self.create_mapping(user=AnonymousUser())

    def test_inactive_manager_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(is_active=False)

        with self.assertRaises(TreasuryPermissionError):

            self.create_mapping(user=self.manager)

    def test_changed_manager_role_rejected(self):

        User.objects.filter(
            pk=self.manager.pk,
        ).update(role="cashier")

        with self.assertRaises(TreasuryPermissionError):

            self.create_mapping(user=self.manager)

    def test_invalid_register_id_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(value=value):

                with self.assertRaises(TreasuryValidationError):

                    self.create_mapping(register_id=value)

    def test_invalid_currency_id_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(value=value):

                with self.assertRaises(TreasuryValidationError):

                    self.create_mapping(currency_id=value)

    def test_invalid_account_id_rejected(self):

        for value in (0, -1, True, "1", None):

            with self.subTest(value=value):

                with self.assertRaises(TreasuryValidationError):

                    self.create_mapping(account_id=value)

    def test_missing_register_rejected(self):

        with self.assertRaises(CashRegisterNotFoundError):

            self.create_mapping(register_id=999999999)

    def test_missing_currency_rejected(self):

        with self.assertRaises(InvalidRegisterAccountError):

            self.create_mapping(currency_id=999999999)

    def test_missing_account_rejected(self):

        with self.assertRaises(InvalidRegisterAccountError):

            self.create_mapping(account_id=999999999)

    def test_inactive_register_rejected(self):

        self.configuration_register.is_active = False
        self.configuration_register.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(InactiveCashRegisterError):

            self.create_mapping()

    def test_inactive_account_rejected(self):

        self.new_account.is_active = False
        self.new_account.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(InvalidRegisterAccountError):

            self.create_mapping()

    def test_nonpostable_account_rejected(self):

        self.new_account.is_postable = False
        self.new_account.save(
            update_fields=["is_postable"],
        )

        with self.assertRaises(InvalidRegisterAccountError):

            self.create_mapping()

    def test_nonasset_account_rejected(self):

        with self.assertRaises(InvalidRegisterAccountError):

            self.create_mapping(
                account_id=self.capital.pk,
            )

    def test_inactive_currency_rejected(self):

        self.afn.is_active = False
        self.afn.save(
            update_fields=["is_active"],
        )

        with self.assertRaises(InvalidRegisterAccountError):

            self.create_mapping()

    def test_currency_mismatch_rejected(self):

        with self.assertRaises(InvalidRegisterAccountError):

            self.create_mapping(
                currency_id=self.usd.pk,
            )

    def test_duplicate_register_currency_rejected(self):

        self.create_mapping()

        with self.assertRaisesMessage(
            InvalidRegisterAccountError,
            "This register already has an account",
        ):

            self.create_mapping()

    def test_mapping_creation_during_open_session_rejected(self):

        with self.assertRaisesMessage(
            InvalidRegisterAccountError,
            "Register currency configuration cannot change during an open session.",
        ):

            self.create_mapping(
                register_id=self.register.pk,
                currency_id=self.usd.pk,
                account_id=self.usd_cash.pk,
            )

    def test_duplicate_account_rejected(self):

        with self.assertRaisesMessage(
            InvalidRegisterAccountError,
            "The accounting account is already mapped.",
        ):

            self.create_mapping(
                account_id=self.cash.pk,
            )

    def test_posted_history_rejected(self):

        self.post_history()

        with self.assertRaisesMessage(
            InvalidRegisterAccountError,
            "Accounts with finalized journal history",
        ):

            self.create_mapping()

    def test_reversed_history_rejected(self):

        journal = self.post_history()

        reverse_journal_entry(
            user=self.owner,
            entry_id=journal.pk,
            reason="Mapping service reversal test",
            reversal_date=self.today,
        )

        with self.assertRaises(InvalidRegisterAccountError):

            self.create_mapping()

    def test_get_mapping_all_view_roles(self):

        for user in (
            self.owner,
            self.manager,
            self.accountant,
            self.cashier,
        ):

            with self.subTest(role=user.role):

                mapping = get_register_account(
                    user=user,
                    register_account_id=self.register_account.pk,
                )

                self.assertEqual(
                    mapping.pk,
                    self.register_account.pk,
                )

    def test_get_missing_mapping_rejected(self):

        with self.assertRaises(RegisterAccountNotFoundError):

            get_register_account(
                user=self.owner,
                register_account_id=999999999,
            )

    def test_get_invalid_mapping_id_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            get_register_account(
                user=self.owner,
                register_account_id=True,
            )

    def test_list_filters_by_register(self):

        mapping = self.create_mapping()

        results = list_register_accounts(
            user=self.owner,
            register_id=self.configuration_register.pk,
        )

        self.assertEqual(
            [item.pk for item in results],
            [mapping.pk],
        )

    def test_list_filters_by_currency(self):

        usd_mapping = self.create_mapping(
            currency_id=self.usd.pk,
            account_id=self.usd_cash.pk,
        )

        results = list_register_accounts(
            user=self.owner,
            currency_id=self.usd.pk,
        )

        self.assertEqual(
            [item.pk for item in results],
            [usd_mapping.pk],
        )

    def test_list_inactive_mapping_visibility(self):

        mapping = self.create_mapping()

        mapping.is_active = False
        mapping.save(update_fields=["is_active"])

        active_results = list_register_accounts(
            user=self.owner,
        )

        all_results = list_register_accounts(
            user=self.owner,
            include_inactive=True,
        )

        self.assertNotIn(
            mapping.pk,
            [item.pk for item in active_results],
        )

        self.assertIn(
            mapping.pk,
            [item.pk for item in all_results],
        )

    def test_invalid_include_inactive_rejected(self):

        with self.assertRaises(TreasuryValidationError):

            list_register_accounts(
                user=self.owner,
                include_inactive="true",
            )

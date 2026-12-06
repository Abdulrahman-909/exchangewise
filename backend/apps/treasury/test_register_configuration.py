from django.db import IntegrityError, transaction

from .models import CashRegister, CashRegisterAccount
from .test_models import TreasuryFixtures


class RegisterConfigurationProtectionTests(TreasuryFixtures):

    error_message = (
        "Register currency configuration cannot "
        "change during an open session."
    )

    @classmethod
    def configure_test_registers(cls):

        super().configure_test_registers()

        cls.inactive_mapping = CashRegisterAccount.objects.create(
            register=cls.register,
            currency=cls.usd,
            account=cls.usd_cash,
            is_active=False,
        )

    def assert_configuration_rejected(self, operation):

        with self.assertRaisesMessage(
            IntegrityError,
            self.error_message,
        ):

            with transaction.atomic():

                operation()

    def test_mapping_creation_during_open_session_rejected(self):

        instance = self.make_register_account(
            register=self.second_register,
            currency=self.afn,
            account=self.cash,
        )

        self.assert_configuration_rejected(
            instance.save,
        )

        self.assertIsNone(instance.pk)

    def test_mapping_deactivation_during_open_session_rejected(self):

        self.assert_configuration_rejected(
            lambda: CashRegisterAccount.objects.filter(
                pk=self.register_account.pk,
            ).update(is_active=False)
        )

        self.register_account.refresh_from_db()

        self.assertTrue(self.register_account.is_active)

    def test_mapping_reactivation_during_open_session_rejected(self):

        self.assert_configuration_rejected(
            lambda: CashRegisterAccount.objects.filter(
                pk=self.inactive_mapping.pk,
            ).update(is_active=True)
        )

        self.inactive_mapping.refresh_from_db()

        self.assertFalse(self.inactive_mapping.is_active)

    def test_mapping_creation_without_open_session_allowed(self):

        from apps.accounting.models import Account

        register = CashRegister.objects.create(
            code="CONFIG-INDEPENDENT",
            name_en="Independent Register",
            name_fa="Independent Register",
        )

        account = Account.objects.create(
            code="TEST-CONFIG-INDEPENDENT",
            name_en="Independent Cash",
            name_fa="Independent Cash",
            account_type="asset",
            currency=self.afn,
            is_postable=True,
        )

        mapping = CashRegisterAccount.objects.create(
            register=register,
            currency=self.afn,
            account=account,
        )

        self.assertIsNotNone(mapping.pk)

    def test_mapping_deactivation_after_closure_allowed(self):

        self.close_balanced_test_session()

        CashRegisterAccount.objects.filter(
            pk=self.register_account.pk,
        ).update(is_active=False)

        self.register_account.refresh_from_db()

        self.assertFalse(self.register_account.is_active)

    def test_unchanged_mapping_during_open_session_allowed(self):

        self.register_account.save()

        self.register_account.refresh_from_db()

        self.assertTrue(self.register_account.is_active)

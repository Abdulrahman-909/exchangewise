from django.db import connection
from django.db.migrations.recorder import MigrationRecorder

from .migration_test_base import TreasuryMigrationTestCase


class TreasuryMigrationInfrastructureTests(TreasuryMigrationTestCase):

    def migration_is_applied(self, target):

        return target in MigrationRecorder(
            connection
        ).applied_migrations()

    def date_trigger_exists(self):

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_trigger
                    WHERE tgname = %s
                      AND tgrelid = %s::regclass
                      AND NOT tgisinternal
                )
                """,
                [
                    "treasury_zz_session_business_date",
                    "treasury_cashsession",
                ],
            )

            return cursor.fetchone()[0]

    def test_migration_state_restoration(self):

        self.assertTrue(
            self.migration_is_applied(self.current_migration)
        )

        self.assertTrue(self.date_trigger_exists())

        with self.historical_fixture_state():

            self.assertTrue(
                self.migration_is_applied(self.previous_migration)
            )

            self.assertFalse(
                self.migration_is_applied(self.current_migration)
            )

            self.assertFalse(self.date_trigger_exists())

        self.assertTrue(
            self.migration_is_applied(self.current_migration)
        )

        self.assertTrue(self.date_trigger_exists())

    def test_schema_restored_after_exception(self):

        with self.assertRaisesMessage(
            RuntimeError,
            "Simulated fixture failure",
        ):

            with self.historical_fixture_state():

                self.assertFalse(self.date_trigger_exists())

                raise RuntimeError(
                    "Simulated fixture failure"
                )

        self.assertTrue(
            self.migration_is_applied(self.current_migration)
        )

        self.assertTrue(self.date_trigger_exists())

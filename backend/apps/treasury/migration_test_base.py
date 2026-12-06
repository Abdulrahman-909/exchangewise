from contextlib import contextmanager

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder
from django.test import TransactionTestCase


class TreasuryMigrationTestCase(TransactionTestCase):

    previous_migration = (
        "treasury",
        "0016_protect_cash_count_sequence",
    )

    current_migration = (
        "treasury",
        "0017_protect_business_dates",
    )

    def verify_test_database(self):

        if connection.settings_dict["NAME"] != "test_exchangewise":
            raise RuntimeError(
                "Treasury migration tests require "
                "the isolated test_exchangewise database."
            )

        if connection.vendor != "postgresql":
            raise RuntimeError(
                "Treasury migration tests require PostgreSQL."
            )

        if connection.in_atomic_block:
            raise RuntimeError(
                "Migration tests cannot run inside "
                "an existing atomic transaction."
            )

    def migrate_to(self, target):

        self.verify_test_database()

        executor = MigrationExecutor(connection)
        executor.migrate([target])

    @contextmanager
    def historical_fixture_state(self, target=None):

        self.verify_test_database()

        executor = MigrationExecutor(connection)

        restore_targets = executor.loader.graph.leaf_nodes()

        original_applied = set(
            MigrationRecorder(connection).applied_migrations()
        )

        if executor.migration_plan(restore_targets):
            raise RuntimeError(
                "Historical fixtures require a fully migrated test database."
            )

        target = target or self.previous_migration

        if target not in original_applied:
            raise RuntimeError(
                "Historical fixture migration is not applied."
            )

        try:

            self.migrate_to(target)

            yield

        finally:

            self.verify_test_database()

            executor = MigrationExecutor(connection)
            executor.migrate(restore_targets)

            restored_applied = set(
                MigrationRecorder(connection).applied_migrations()
            )

            if restored_applied != original_applied:
                raise RuntimeError(
                    "Original migration state was not restored."
                )

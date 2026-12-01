from importlib import import_module

from django.db import migrations


previous = import_module(
    "apps.accounting.migrations.0006_validate_journal_posting"
)

original_sql = previous.FORWARD_SQL.split(
    "CREATE TRIGGER accounting_journal_posting_validation",
    1,
)[0]

if original_sql.count("FOR UPDATE;") != 2:
    raise RuntimeError("Unexpected posting lock structure.")

FORWARD_SQL = original_sql.replace(
    "FOR UPDATE;",
    "FOR SHARE;",
)

REVERSE_SQL = original_sql


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0011_lock_concurrent_references",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

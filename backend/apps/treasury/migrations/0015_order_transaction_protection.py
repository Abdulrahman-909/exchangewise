from importlib import import_module

from django.db import migrations


previous = import_module(
    "apps.treasury.migrations.0014_require_opening_count"
)

LOCK_SQL = """
CREATE FUNCTION treasury_lock_transaction_sessions()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    PERFORM id
    FROM treasury_cashsession
    WHERE id IN (
        NEW.source_session_id,
        NEW.destination_session_id
    )
    ORDER BY id
    FOR UPDATE;

    RETURN NEW;

END;
$$;
"""

LOCK_BLOCK = """
    PERFORM id
    FROM treasury_cashsession
    WHERE id IN (
        NEW.source_session_id,
        NEW.destination_session_id
    )
    ORDER BY id
    FOR UPDATE;
"""

if previous.FORWARD_SQL.count(LOCK_BLOCK) != 1:
    raise RuntimeError(
        "Transaction session locking SQL mismatch."
    )

COUNT_SQL = previous.FORWARD_SQL.replace(
    LOCK_BLOCK,
    "",
    1,
)

FORWARD_SQL = """
DROP TRIGGER treasury_00_transactions_after_count
ON treasury_cashtransaction;
""" + LOCK_SQL + COUNT_SQL + """

CREATE TRIGGER treasury_00_lock_transaction_sessions
BEFORE INSERT
ON treasury_cashtransaction
FOR EACH ROW
EXECUTE FUNCTION treasury_lock_transaction_sessions();

CREATE TRIGGER treasury_zy_transaction_count_protection
BEFORE INSERT
ON treasury_cashtransaction
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_transactions_after_count();
"""

REVERSE_SQL = """
DROP TRIGGER treasury_zy_transaction_count_protection
ON treasury_cashtransaction;

DROP TRIGGER treasury_00_lock_transaction_sessions
ON treasury_cashtransaction;

DROP FUNCTION treasury_lock_transaction_sessions();
""" + previous.FORWARD_SQL + """

CREATE TRIGGER treasury_00_transactions_after_count
BEFORE INSERT
ON treasury_cashtransaction
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_transactions_after_count();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0014_require_opening_count"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

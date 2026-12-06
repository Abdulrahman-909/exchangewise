from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_protect_transactions_after_count()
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

    IF EXISTS (
        SELECT 1
        FROM treasury_cashcount
        WHERE count_type = 'closing'
        AND (
            (
                session_id = NEW.source_session_id
                AND register_account_id = NEW.source_account_id
            )
            OR
            (
                session_id = NEW.destination_session_id
                AND register_account_id = NEW.destination_account_id
            )
        )
    ) THEN

        RAISE EXCEPTION
            'Cash transactions are not allowed after a closing count.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_00_transactions_after_count
BEFORE INSERT
ON treasury_cashtransaction
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_transactions_after_count();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_00_transactions_after_count
ON treasury_cashtransaction;

DROP FUNCTION IF EXISTS
    treasury_protect_transactions_after_count();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0010_protect_mapping_history"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

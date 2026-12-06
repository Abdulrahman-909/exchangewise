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


    IF NEW.source_session_id IS NOT NULL
        AND NEW.source_account_id IS NOT NULL
        AND NOT EXISTS (
            SELECT 1
            FROM treasury_cashcount
            WHERE session_id = NEW.source_session_id
              AND register_account_id = NEW.source_account_id
              AND count_type = 'opening'
        )
    THEN
        RAISE EXCEPTION
            'An opening count is required before recording cash transactions.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.destination_session_id IS NOT NULL
        AND NEW.destination_account_id IS NOT NULL
        AND NOT EXISTS (
            SELECT 1
            FROM treasury_cashcount
            WHERE session_id = NEW.destination_session_id
              AND register_account_id = NEW.destination_account_id
              AND count_type = 'opening'
        )
    THEN
        RAISE EXCEPTION
            'An opening count is required before recording cash transactions.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;
"""


REVERSE_SQL = """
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
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0013_lock_cash_count_sessions"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

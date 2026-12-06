from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_protect_cash_transaction()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    linked_currency RECORD;
    linked_journal RECORD;
    linked_side RECORD;
    side_account_id bigint;
    side_session_id bigint;
    side_number integer;
BEGIN

    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION
            'Cash transactions cannot be deleted.'
            USING ERRCODE = '23514';
    END IF;

    IF TG_OP = 'UPDATE' THEN

        IF NEW IS DISTINCT FROM OLD THEN
            RAISE EXCEPTION
                'Cash transactions are immutable.'
                USING ERRCODE = '23514';
        END IF;

        RETURN NEW;

    END IF;

    IF NEW.amount IS NULL
        OR NEW.amount::text IN (
            'NaN', 'Infinity', '-Infinity'
        )
        OR NEW.amount <= 0
    THEN
        RAISE EXCEPTION
            'Cash transaction amount must be positive and finite.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.transaction_date >
        (CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Kabul')::date
    THEN
        RAISE EXCEPTION
            'Cash transaction date cannot be in the future.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT (
        (
            NEW.transaction_type = 'cash_in'
            AND NEW.source_account_id IS NULL
            AND NEW.source_session_id IS NULL
            AND NEW.destination_account_id IS NOT NULL
            AND NEW.destination_session_id IS NOT NULL
        )
        OR
        (
            NEW.transaction_type = 'cash_out'
            AND NEW.source_account_id IS NOT NULL
            AND NEW.source_session_id IS NOT NULL
            AND NEW.destination_account_id IS NULL
            AND NEW.destination_session_id IS NULL
        )
        OR
        (
            NEW.transaction_type = 'transfer'
            AND NEW.source_account_id IS NOT NULL
            AND NEW.source_session_id IS NOT NULL
            AND NEW.destination_account_id IS NOT NULL
            AND NEW.destination_session_id IS NOT NULL
            AND NEW.source_account_id <>
                NEW.destination_account_id
        )
    ) THEN
        RAISE EXCEPTION
            'Invalid cash transaction sides.'
            USING ERRCODE = '23514';
    END IF;

    PERFORM id
    FROM treasury_cashsession
    WHERE id IN (
        NEW.source_session_id,
        NEW.destination_session_id
    )
    ORDER BY id
    FOR SHARE;

    PERFORM id
    FROM treasury_cashregisteraccount
    WHERE id IN (
        NEW.source_account_id,
        NEW.destination_account_id
    )
    ORDER BY id
    FOR SHARE;

    PERFORM id
    FROM treasury_cashregister
    WHERE id IN (
        SELECT register_id
        FROM treasury_cashregisteraccount
        WHERE id IN (
            NEW.source_account_id,
            NEW.destination_account_id
        )
    )
    ORDER BY id
    FOR SHARE;

    PERFORM id
    FROM accounting_account
    WHERE id IN (
        SELECT account_id
        FROM treasury_cashregisteraccount
        WHERE id IN (
            NEW.source_account_id,
            NEW.destination_account_id
        )
    )
    ORDER BY id
    FOR SHARE;

    SELECT id, decimal_places, is_active
    INTO linked_currency
    FROM currencies_currency
    WHERE id = NEW.currency_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Cash transaction currency does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT linked_currency.is_active THEN
        RAISE EXCEPTION
            'Cash transaction currency must be active.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.amount <>
        ROUND(
            NEW.amount,
            linked_currency.decimal_places::integer
        )
    THEN
        RAISE EXCEPTION
            'Cash transaction currency precision mismatch.'
            USING ERRCODE = '23514';
    END IF;

    FOR side_number IN 1..2 LOOP

        IF side_number = 1 THEN
            side_account_id := NEW.source_account_id;
            side_session_id := NEW.source_session_id;
        ELSE
            side_account_id := NEW.destination_account_id;
            side_session_id := NEW.destination_session_id;
        END IF;

        IF side_account_id IS NULL THEN
            CONTINUE;
        END IF;

        SELECT
            mapping.register_id,
            mapping.currency_id,
            mapping.is_active AS mapping_active,
            register.is_active AS register_active,
            account.is_active AS account_active,
            account.is_postable,
            account.account_type,
            account.currency_id AS ledger_currency_id,
            session.register_id AS session_register_id,
            session.business_date,
            session.status AS session_status
        INTO linked_side
        FROM treasury_cashregisteraccount AS mapping
        JOIN treasury_cashregister AS register
            ON register.id = mapping.register_id
        JOIN accounting_account AS account
            ON account.id = mapping.account_id
        JOIN treasury_cashsession AS session
            ON session.id = side_session_id
        WHERE mapping.id = side_account_id;

        IF NOT FOUND THEN
            RAISE EXCEPTION
                'Cash transaction account or session does not exist.'
                USING ERRCODE = '23514';
        END IF;

        IF NOT linked_side.mapping_active
            OR NOT linked_side.register_active
            OR NOT linked_side.account_active
        THEN
            RAISE EXCEPTION
                'Cash transaction requires active accounts and registers.'
                USING ERRCODE = '23514';
        END IF;

        IF linked_side.account_type <> 'asset'
            OR NOT linked_side.is_postable
        THEN
            RAISE EXCEPTION
                'Invalid cash ledger account.'
                USING ERRCODE = '23514';
        END IF;

        IF linked_side.currency_id
            IS DISTINCT FROM NEW.currency_id
            OR linked_side.ledger_currency_id
            IS DISTINCT FROM NEW.currency_id
        THEN
            RAISE EXCEPTION
                'Cash transaction currency mismatch.'
                USING ERRCODE = '23514';
        END IF;

        IF linked_side.register_id
            IS DISTINCT FROM linked_side.session_register_id
        THEN
            RAISE EXCEPTION
                'Cash transaction session register mismatch.'
                USING ERRCODE = '23514';
        END IF;

        IF linked_side.session_status <> 'open' THEN
            RAISE EXCEPTION
                'Cash transaction requires an open session.'
                USING ERRCODE = '23514';
        END IF;

        IF linked_side.business_date
            IS DISTINCT FROM NEW.transaction_date
        THEN
            RAISE EXCEPTION
                'Cash transaction session date mismatch.'
                USING ERRCODE = '23514';
        END IF;

    END LOOP;

    SELECT
        id,
        source_type,
        status,
        entry_date,
        created_by_id
    INTO linked_journal
    FROM accounting_journalentry
    WHERE id = NEW.journal_entry_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Cash transaction journal does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_journal.source_type <> 'treasury' THEN
        RAISE EXCEPTION
            'A treasury journal entry is required.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_journal.status <> 'posted' THEN
        RAISE EXCEPTION
            'Cash transaction journal must be posted.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_journal.entry_date
        IS DISTINCT FROM NEW.transaction_date
    THEN
        RAISE EXCEPTION
            'Cash transaction journal date mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_journal.created_by_id
        IS DISTINCT FROM NEW.created_by_id
    THEN
        RAISE EXCEPTION
            'Cash transaction journal creator mismatch.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_cash_transaction_protection
BEFORE INSERT OR UPDATE OR DELETE
ON treasury_cashtransaction
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_cash_transaction();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_cash_transaction_protection
ON treasury_cashtransaction;

DROP FUNCTION IF EXISTS
    treasury_protect_cash_transaction();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0003_protect_cash_sessions"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_protect_cash_count()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    linked_session RECORD;
    linked_mapping RECORD;
    linked_register RECORD;
    linked_account RECORD;
    linked_currency RECORD;
BEGIN

    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION
            'Cash counts cannot be deleted.'
            USING ERRCODE = '23514';
    END IF;

    IF TG_OP = 'UPDATE' THEN

        IF NEW IS DISTINCT FROM OLD THEN
            RAISE EXCEPTION
                'Cash counts are immutable.'
                USING ERRCODE = '23514';
        END IF;

        RETURN NEW;

    END IF;

    IF NEW.count_type NOT IN ('opening', 'closing') THEN
        RAISE EXCEPTION
            'Invalid cash count type.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.expected_amount IS NULL
        OR NEW.counted_amount IS NULL
        OR NEW.expected_amount::text IN (
            'NaN', 'Infinity', '-Infinity'
        )
        OR NEW.counted_amount::text IN (
            'NaN', 'Infinity', '-Infinity'
        )
    THEN
        RAISE EXCEPTION
            'Cash count amounts must be finite.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.counted_amount < 0 THEN
        RAISE EXCEPTION
            'Counted cash amount cannot be negative.'
            USING ERRCODE = '23514';
    END IF;

    SELECT id, register_id, status
    INTO linked_session
    FROM treasury_cashsession
    WHERE id = NEW.session_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Cash count session does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_session.status <> 'open' THEN
        RAISE EXCEPTION
            'Cash count requires an open session.'
            USING ERRCODE = '23514';
    END IF;

    SELECT id, register_id, currency_id,
           account_id, is_active
    INTO linked_mapping
    FROM treasury_cashregisteraccount
    WHERE id = NEW.register_account_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Cash count register account does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_mapping.register_id
        IS DISTINCT FROM linked_session.register_id
    THEN
        RAISE EXCEPTION
            'Cash count session register mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT linked_mapping.is_active THEN
        RAISE EXCEPTION
            'Cash count requires an active account mapping.'
            USING ERRCODE = '23514';
    END IF;

    SELECT id, is_active
    INTO linked_register
    FROM treasury_cashregister
    WHERE id = linked_mapping.register_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Cash count register does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT linked_register.is_active THEN
        RAISE EXCEPTION
            'Cash count requires an active register.'
            USING ERRCODE = '23514';
    END IF;

    SELECT id, account_type, currency_id,
           is_active, is_postable
    INTO linked_account
    FROM accounting_account
    WHERE id = linked_mapping.account_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Cash count ledger account does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT linked_account.is_active
        OR NOT linked_account.is_postable
        OR linked_account.account_type <> 'asset'
    THEN
        RAISE EXCEPTION
            'Invalid cash count ledger account.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_account.currency_id
        IS DISTINCT FROM linked_mapping.currency_id
    THEN
        RAISE EXCEPTION
            'Cash count ledger currency mismatch.'
            USING ERRCODE = '23514';
    END IF;

    SELECT id, decimal_places, is_active
    INTO linked_currency
    FROM currencies_currency
    WHERE id = linked_mapping.currency_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Cash count currency does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT linked_currency.is_active THEN
        RAISE EXCEPTION
            'Cash count currency must be active.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.expected_amount <>
        ROUND(
            NEW.expected_amount,
            linked_currency.decimal_places::integer
        )
        OR NEW.counted_amount <>
        ROUND(
            NEW.counted_amount,
            linked_currency.decimal_places::integer
        )
    THEN
        RAISE EXCEPTION
            'Cash count currency precision mismatch.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_cash_count_protection
BEFORE INSERT OR UPDATE OR DELETE
ON treasury_cashcount
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_cash_count();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_cash_count_protection
ON treasury_cashcount;

DROP FUNCTION IF EXISTS
    treasury_protect_cash_count();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0004_protect_cash_transactions"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

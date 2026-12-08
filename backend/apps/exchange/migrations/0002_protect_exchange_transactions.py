from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION exchange_protect_transaction()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    linked_session RECORD;
    incoming RECORD;
    outgoing RECORD;
BEGIN

    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION
            'Exchange transactions cannot be deleted.'
            USING ERRCODE = '23514';
    END IF;

    IF TG_OP = 'UPDATE' THEN
        IF NEW IS DISTINCT FROM OLD THEN
            RAISE EXCEPTION
                'Exchange transactions are immutable.'
                USING ERRCODE = '23514';
        END IF;

        RETURN NEW;
    END IF;

    IF NEW.base_amount::text IN (
        'NaN', 'Infinity', '-Infinity'
    )
    OR NEW.quote_amount::text IN (
        'NaN', 'Infinity', '-Infinity'
    )
    OR NEW.applied_rate::text IN (
        'NaN', 'Infinity', '-Infinity'
    )
    OR NEW.base_amount <= 0
    OR NEW.quote_amount <= 0
    OR NEW.applied_rate <= 0
    OR NEW.unit_quantity <= 0
    THEN
        RAISE EXCEPTION
            'Invalid exchange amounts or rate.'
            USING ERRCODE = '23514';
    END IF;

    SELECT id, status, business_date
    INTO linked_session
    FROM treasury_cashsession
    WHERE id = NEW.session_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Exchange session does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_session.status <> 'open' THEN
        RAISE EXCEPTION
            'Exchange requires an open cash session.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_session.business_date
        IS DISTINCT FROM NEW.business_date
    OR NEW.business_date IS DISTINCT FROM
        (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date
    THEN
        RAISE EXCEPTION
            'Exchange business date mismatch.'
            USING ERRCODE = '23514';
    END IF;

    SELECT *
    INTO incoming
    FROM treasury_cashtransaction
    WHERE id = NEW.incoming_movement_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Incoming exchange movement does not exist.'
            USING ERRCODE = '23514';
    END IF;

    SELECT *
    INTO outgoing
    FROM treasury_cashtransaction
    WHERE id = NEW.outgoing_movement_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Outgoing exchange movement does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF incoming.transaction_type <> 'cash_in'
        OR outgoing.transaction_type <> 'cash_out'
    THEN
        RAISE EXCEPTION
            'Invalid exchange movement types.'
            USING ERRCODE = '23514';
    END IF;

    IF incoming.destination_session_id
        IS DISTINCT FROM NEW.session_id
    OR outgoing.source_session_id
        IS DISTINCT FROM NEW.session_id
    THEN
        RAISE EXCEPTION
            'Exchange movement session mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF incoming.transaction_date
        IS DISTINCT FROM NEW.business_date
    OR outgoing.transaction_date
        IS DISTINCT FROM NEW.business_date
    THEN
        RAISE EXCEPTION
            'Exchange movement date mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF incoming.created_by_id
        IS DISTINCT FROM NEW.created_by_id
    OR outgoing.created_by_id
        IS DISTINCT FROM NEW.created_by_id
    THEN
        RAISE EXCEPTION
            'Exchange movement creator mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.transaction_type = 'buy' THEN

        IF incoming.currency_id
            IS DISTINCT FROM NEW.base_currency_id
        OR outgoing.currency_id
            IS DISTINCT FROM NEW.quote_currency_id
        OR incoming.amount
            IS DISTINCT FROM NEW.base_amount
        OR outgoing.amount
            IS DISTINCT FROM NEW.quote_amount
        THEN
            RAISE EXCEPTION
                'Buy exchange movements do not match.'
                USING ERRCODE = '23514';
        END IF;

    ELSIF NEW.transaction_type = 'sell' THEN

        IF incoming.currency_id
            IS DISTINCT FROM NEW.quote_currency_id
        OR outgoing.currency_id
            IS DISTINCT FROM NEW.base_currency_id
        OR incoming.amount
            IS DISTINCT FROM NEW.quote_amount
        OR outgoing.amount
            IS DISTINCT FROM NEW.base_amount
        THEN
            RAISE EXCEPTION
                'Sell exchange movements do not match.'
                USING ERRCODE = '23514';
        END IF;

    ELSE
        RAISE EXCEPTION
            'Invalid exchange transaction type.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER exchange_transaction_protection
BEFORE INSERT OR UPDATE OR DELETE
ON exchange_exchangetransaction
FOR EACH ROW
EXECUTE FUNCTION exchange_protect_transaction();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    exchange_transaction_protection
ON exchange_exchangetransaction;

DROP FUNCTION IF EXISTS
    exchange_protect_transaction();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("exchange", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

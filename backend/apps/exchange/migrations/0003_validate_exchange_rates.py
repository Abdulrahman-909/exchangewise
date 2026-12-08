from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION exchange_validate_rate()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    linked_rate RECORD;
    base_scale integer;
    quote_scale integer;
    expected_rate numeric;
    expected_amount numeric;
BEGIN

    SELECT *
    INTO linked_rate
    FROM currencies_exchangerate
    WHERE id = NEW.exchange_rate_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Exchange rate does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_rate.base_currency_id
        IS DISTINCT FROM NEW.base_currency_id
    OR linked_rate.quote_currency_id
        IS DISTINCT FROM NEW.quote_currency_id
    OR linked_rate.unit_quantity
        IS DISTINCT FROM NEW.unit_quantity
    THEN
        RAISE EXCEPTION
            'Exchange rate currency pair or unit mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_rate.effective_at > CURRENT_TIMESTAMP THEN
        RAISE EXCEPTION
            'Future exchange rates cannot be used.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.transaction_type = 'buy' THEN
        expected_rate := linked_rate.buy_rate;
    ELSIF NEW.transaction_type = 'sell' THEN
        expected_rate := linked_rate.sell_rate;
    ELSE
        RAISE EXCEPTION
            'Invalid exchange transaction type.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.applied_rate IS DISTINCT FROM expected_rate THEN
        RAISE EXCEPTION
            'Applied exchange rate mismatch.'
            USING ERRCODE = '23514';
    END IF;

    SELECT decimal_places
    INTO base_scale
    FROM currencies_currency
    WHERE id = NEW.base_currency_id
      AND is_active = TRUE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Base currency must be active.'
            USING ERRCODE = '23514';
    END IF;

    SELECT decimal_places
    INTO quote_scale
    FROM currencies_currency
    WHERE id = NEW.quote_currency_id
      AND is_active = TRUE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Quote currency must be active.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.base_amount <> ROUND(
        NEW.base_amount, base_scale
    ) THEN
        RAISE EXCEPTION
            'Base currency precision mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.unit_quantity <= 0 THEN
        RAISE EXCEPTION
            'Invalid exchange unit quantity.'
            USING ERRCODE = '23514';
    END IF;

    expected_amount := ROUND(
        NEW.base_amount
        * NEW.applied_rate
        / NEW.unit_quantity,
        quote_scale
    );

    IF expected_amount <= 0
        OR NEW.quote_amount
            IS DISTINCT FROM expected_amount
    THEN
        RAISE EXCEPTION
            'Calculated exchange amount mismatch.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER exchange_zz_rate_validation
BEFORE INSERT
ON exchange_exchangetransaction
FOR EACH ROW
EXECUTE FUNCTION exchange_validate_rate();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    exchange_zz_rate_validation
ON exchange_exchangetransaction;

DROP FUNCTION IF EXISTS
    exchange_validate_rate();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("exchange", "0002_protect_exchange_transactions"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

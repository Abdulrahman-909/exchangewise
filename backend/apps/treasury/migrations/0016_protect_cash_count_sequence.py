from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION treasury_validate_cash_count_sequence()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    session_opened_at timestamptz;
    opening_counted_at timestamptz;
BEGIN

    SELECT opened_at
    INTO session_opened_at
    FROM treasury_cashsession
    WHERE id = NEW.session_id;

    IF NEW.counted_at < session_opened_at THEN

        RAISE EXCEPTION
            'Cash count cannot precede session opening.'
            USING ERRCODE = '23514';

    END IF;

    IF NEW.count_type = 'opening' THEN

        IF EXISTS (
            SELECT 1
            FROM treasury_cashcount
            WHERE session_id = NEW.session_id
              AND register_account_id = NEW.register_account_id
              AND count_type = 'closing'
        ) THEN

            RAISE EXCEPTION
                'Opening count cannot follow a closing count.'
                USING ERRCODE = '23514';

        END IF;

        IF EXISTS (
            SELECT 1
            FROM treasury_cashtransaction
            WHERE (
                source_session_id = NEW.session_id
                AND source_account_id = NEW.register_account_id
            )
            OR (
                destination_session_id = NEW.session_id
                AND destination_account_id = NEW.register_account_id
            )
        ) THEN

            RAISE EXCEPTION
                'Opening count must be recorded before the first cash transaction.'
                USING ERRCODE = '23514';

        END IF;

    ELSIF NEW.count_type = 'closing' THEN

        SELECT counted_at
        INTO opening_counted_at
        FROM treasury_cashcount
        WHERE session_id = NEW.session_id
          AND register_account_id = NEW.register_account_id
          AND count_type = 'opening';

        IF NOT FOUND THEN

            RAISE EXCEPTION
                'An opening count is required before recording a closing count.'
                USING ERRCODE = '23514';

        END IF;

        IF NEW.counted_at < opening_counted_at THEN

            RAISE EXCEPTION
                'Closing count cannot precede opening count.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_zz_cash_count_sequence
BEFORE INSERT
ON treasury_cashcount
FOR EACH ROW
EXECUTE FUNCTION treasury_validate_cash_count_sequence();
"""


REVERSE_SQL = """
DROP TRIGGER treasury_zz_cash_count_sequence
ON treasury_cashcount;

DROP FUNCTION treasury_validate_cash_count_sequence();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0015_order_transaction_protection"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

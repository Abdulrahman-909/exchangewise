from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION treasury_validate_session_business_date()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_business_date date;
BEGIN

    current_business_date :=
        (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date;

    IF TG_OP = 'INSERT' THEN

        IF NEW.business_date IS DISTINCT FROM current_business_date THEN

            RAISE EXCEPTION
                'Cash sessions can only be opened for the current business date.'
                USING ERRCODE = '23514';

        END IF;

    ELSIF TG_OP = 'UPDATE' THEN

        IF OLD.status = 'open'
            AND NEW.status = 'closed'
            AND NEW.business_date IS DISTINCT FROM current_business_date
        THEN

            RAISE EXCEPTION
                'Historical cash sessions require the management recovery workflow.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE FUNCTION treasury_validate_transaction_business_date()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF NEW.transaction_date IS DISTINCT FROM
        (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date
    THEN

        RAISE EXCEPTION
            'Cash transactions require the current business date.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE FUNCTION treasury_validate_count_business_date()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    session_business_date date;
BEGIN

    SELECT business_date
    INTO session_business_date
    FROM treasury_cashsession
    WHERE id = NEW.session_id;

    IF session_business_date IS DISTINCT FROM
        (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date
    THEN

        RAISE EXCEPTION
            'Cash counts require the current business date.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_zz_session_business_date
BEFORE INSERT OR UPDATE
ON treasury_cashsession
FOR EACH ROW
EXECUTE FUNCTION treasury_validate_session_business_date();


CREATE TRIGGER treasury_zx_transaction_business_date
BEFORE INSERT
ON treasury_cashtransaction
FOR EACH ROW
EXECUTE FUNCTION treasury_validate_transaction_business_date();


CREATE TRIGGER treasury_zy_count_business_date
BEFORE INSERT
ON treasury_cashcount
FOR EACH ROW
EXECUTE FUNCTION treasury_validate_count_business_date();
"""


REVERSE_SQL = """
DROP TRIGGER treasury_zy_count_business_date
ON treasury_cashcount;

DROP TRIGGER treasury_zx_transaction_business_date
ON treasury_cashtransaction;

DROP TRIGGER treasury_zz_session_business_date
ON treasury_cashsession;

DROP FUNCTION treasury_validate_count_business_date();

DROP FUNCTION treasury_validate_transaction_business_date();

DROP FUNCTION treasury_validate_session_business_date();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0016_protect_cash_count_sequence"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION
    accounting_protect_currency_structure()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF ROW(
        NEW.id,
        NEW.code,
        NEW.decimal_places
    ) IS DISTINCT FROM ROW(
        OLD.id,
        OLD.code,
        OLD.decimal_places
    ) THEN

        IF EXISTS (

            SELECT 1
            FROM accounting_account
            WHERE currency_id = OLD.id

        ) OR EXISTS (

            SELECT 1
            FROM currencies_exchangerate
            WHERE base_currency_id = OLD.id
               OR quote_currency_id = OLD.id

        ) THEN

            RAISE EXCEPTION
                'Currency structure cannot be modified after use.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_currency_structure_protection
BEFORE UPDATE
ON currencies_currency
FOR EACH ROW
EXECUTE FUNCTION accounting_protect_currency_structure();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    accounting_currency_structure_protection
ON currencies_currency;

DROP FUNCTION IF EXISTS
    accounting_protect_currency_structure();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0009_validate_journal_references",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION customers_protect_direct_posting()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
    THEN

        IF EXISTS (
            SELECT 1
            FROM accounting_journalentryline AS line
            JOIN customers_customeraccount AS mapping
                ON (
                    mapping.receivable_account_id = line.account_id
                    OR
                    mapping.payable_account_id = line.account_id
                )
            WHERE line.journal_entry_id = NEW.id
        ) THEN

            RAISE EXCEPTION
                'Managed customer accounts require an authorized customer operation.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER customers_direct_posting_protection
BEFORE UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION customers_protect_direct_posting();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    customers_direct_posting_protection
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    customers_protect_direct_posting();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0002_protect_customer_structure"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

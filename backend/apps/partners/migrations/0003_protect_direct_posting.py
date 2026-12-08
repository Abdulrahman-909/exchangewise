from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION partners_protect_direct_posting()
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
            JOIN partners_partneraccount AS mapping
                ON (
                    mapping.receivable_account_id = line.account_id
                    OR
                    mapping.payable_account_id = line.account_id
                )
            WHERE line.journal_entry_id = NEW.id
        ) THEN

            RAISE EXCEPTION
                'Managed partner accounts require an authorized partner operation.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER partners_direct_posting_protection
BEFORE UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION partners_protect_direct_posting();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    partners_direct_posting_protection
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    partners_protect_direct_posting();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("partners", "0002_protect_partner_structure"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

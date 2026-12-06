from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_protect_direct_posting()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
       AND NEW.source_type <> 'treasury'
    THEN

        IF EXISTS (
            SELECT 1
            FROM accounting_journalentryline AS line
            JOIN treasury_cashregisteraccount AS mapping
                ON mapping.account_id = line.account_id
            WHERE line.journal_entry_id = NEW.id
        ) THEN

            RAISE EXCEPTION
                'Managed cash accounts require treasury posting.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_direct_posting_protection
BEFORE UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_direct_posting();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_direct_posting_protection
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    treasury_protect_direct_posting();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0007_enforce_journal_consistency"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

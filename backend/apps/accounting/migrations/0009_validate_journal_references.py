from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION
    accounting_validate_journal_references()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
    THEN

        IF EXISTS (

            SELECT 1
            FROM accounting_journalentryline l
            LEFT JOIN accounting_account a
                ON a.id = l.account_id
            WHERE l.journal_entry_id = NEW.id
              AND a.id IS NULL

        ) THEN

            RAISE EXCEPTION
                'Journal contains a missing account.'
                USING ERRCODE = '23514';

        END IF;


        IF EXISTS (

            SELECT 1
            FROM accounting_journalentryline l
            JOIN accounting_account a
                ON a.id = l.account_id
            LEFT JOIN currencies_currency c
                ON c.id = a.currency_id
            WHERE l.journal_entry_id = NEW.id
              AND c.id IS NULL

        ) THEN

            RAISE EXCEPTION
                'Journal contains a missing currency.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_journal_00_reference_validation
BEFORE UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION accounting_validate_journal_references();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    accounting_journal_00_reference_validation
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    accounting_validate_journal_references();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0008_protect_account_structure",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

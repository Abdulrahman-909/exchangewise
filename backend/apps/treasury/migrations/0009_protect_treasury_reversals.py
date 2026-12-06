from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_protect_journal_reversal()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF OLD.status = 'posted'
       AND NEW.status = 'reversed'
       AND OLD.source_type = 'treasury'
    THEN

        RAISE EXCEPTION
            'Treasury journals require a dedicated correction workflow.'
            USING ERRCODE = '23514';

    END IF;

    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
       AND NEW.reversal_of_id IS NOT NULL
    THEN

        IF EXISTS (
            SELECT 1
            FROM accounting_journalentry AS original
            WHERE original.id = NEW.reversal_of_id
              AND original.source_type = 'treasury'
        ) THEN

            RAISE EXCEPTION
                'Treasury journals cannot be reversed directly.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_aa_journal_reversal_protection
BEFORE UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_journal_reversal();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_aa_journal_reversal_protection
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    treasury_protect_journal_reversal();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0008_protect_direct_posting"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

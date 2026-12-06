from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_check_journal_consistency()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_entry RECORD;
BEGIN

    SELECT id, source_type, status
    INTO current_entry
    FROM accounting_journalentry
    WHERE id = NEW.id;

    IF NOT FOUND THEN
        RETURN NULL;
    END IF;

    IF current_entry.source_type = 'treasury'
       AND current_entry.status IN ('posted', 'reversed')
    THEN

        IF NOT EXISTS (
            SELECT 1
            FROM treasury_cashtransaction
            WHERE journal_entry_id = current_entry.id
        ) THEN

            RAISE EXCEPTION
                'Treasury journal requires a cash transaction before commit.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NULL;

END;
$$;


DO $$
BEGIN

    IF EXISTS (
        SELECT 1
        FROM accounting_journalentry AS journal
        WHERE journal.source_type = 'treasury'
          AND journal.status IN ('posted', 'reversed')
          AND NOT EXISTS (
              SELECT 1
              FROM treasury_cashtransaction AS movement
              WHERE movement.journal_entry_id = journal.id
          )
    ) THEN

        RAISE EXCEPTION
            'Existing orphan treasury journals must be resolved before migration.'
            USING ERRCODE = '23514';

    END IF;

END;
$$;


CREATE CONSTRAINT TRIGGER treasury_journal_consistency
AFTER INSERT OR UPDATE
ON accounting_journalentry
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION treasury_check_journal_consistency();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_journal_consistency
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    treasury_check_journal_consistency();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0006_validate_transaction_journals"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

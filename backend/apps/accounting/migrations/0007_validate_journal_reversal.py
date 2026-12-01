from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION accounting_validate_journal_reversal()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    original_entry record;
    reversal_entry record;
BEGIN

    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
       AND NEW.source_type = 'reversal' THEN

        SELECT *
        INTO original_entry
        FROM accounting_journalentry
        WHERE id = NEW.reversal_of_id
        FOR UPDATE;

        IF NOT FOUND THEN
            RAISE EXCEPTION
                'Original journal entry does not exist.'
                USING ERRCODE = '23514';
        END IF;

        IF original_entry.status <> 'posted' THEN
            RAISE EXCEPTION
                'Only posted journal entries can be reversed.'
                USING ERRCODE = '23514';
        END IF;

        IF original_entry.source_type = 'reversal' THEN
            RAISE EXCEPTION
                'Reversal entries cannot be reversed.'
                USING ERRCODE = '23514';
        END IF;

        IF NEW.entry_date < original_entry.entry_date THEN
            RAISE EXCEPTION
                'Reversal date cannot precede original entry date.'
                USING ERRCODE = '23514';
        END IF;

        IF EXISTS (
            SELECT 1
            FROM (
                SELECT
                    line_number,
                    account_id,
                    debit,
                    credit
                FROM accounting_journalentryline
                WHERE journal_entry_id = original_entry.id
            ) original_line

            FULL OUTER JOIN (
                SELECT
                    line_number,
                    account_id,
                    debit,
                    credit
                FROM accounting_journalentryline
                WHERE journal_entry_id = NEW.id
            ) reversal_line

            ON original_line.line_number =
               reversal_line.line_number

            WHERE
                original_line.line_number IS NULL
                OR reversal_line.line_number IS NULL
                OR original_line.account_id
                   IS DISTINCT FROM reversal_line.account_id
                OR original_line.debit
                   IS DISTINCT FROM reversal_line.credit
                OR original_line.credit
                   IS DISTINCT FROM reversal_line.debit
        ) THEN
            RAISE EXCEPTION
                'Reversal lines must exactly offset original lines.'
                USING ERRCODE = '23514';
        END IF;

    END IF;


    IF OLD.status = 'posted'
       AND NEW.status = 'reversed' THEN

        IF OLD.source_type = 'reversal' THEN
            RAISE EXCEPTION
                'Reversal entries cannot be reversed.'
                USING ERRCODE = '23514';
        END IF;

        SELECT *
        INTO reversal_entry
        FROM accounting_journalentry
        WHERE reversal_of_id = OLD.id
          AND source_type = 'reversal'
          AND status = 'posted';

        IF NOT FOUND THEN
            RAISE EXCEPTION
                'A valid posted reversal entry is required.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_journal_reversal_validation
BEFORE UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION accounting_validate_journal_reversal();


CREATE OR REPLACE FUNCTION accounting_check_reversal_consistency()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_entry record;
BEGIN

    SELECT *
    INTO current_entry
    FROM accounting_journalentry
    WHERE id = NEW.id;

    IF NOT FOUND THEN
        RETURN NULL;
    END IF;

    IF current_entry.source_type = 'reversal'
       AND current_entry.status = 'posted' THEN

        IF NOT EXISTS (
            SELECT 1
            FROM accounting_journalentry
            WHERE id = current_entry.reversal_of_id
              AND status = 'reversed'
        ) THEN
            RAISE EXCEPTION
                'Original entry must be reversed before commit.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    IF current_entry.status = 'reversed' THEN

        IF NOT EXISTS (
            SELECT 1
            FROM accounting_journalentry
            WHERE reversal_of_id = current_entry.id
              AND source_type = 'reversal'
              AND status = 'posted'
        ) THEN
            RAISE EXCEPTION
                'Reversed entry requires a posted reversal.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NULL;

END;
$$;


CREATE CONSTRAINT TRIGGER accounting_reversal_consistency
AFTER INSERT OR UPDATE
ON accounting_journalentry
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION accounting_check_reversal_consistency();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    accounting_reversal_consistency
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    accounting_check_reversal_consistency();

DROP TRIGGER IF EXISTS
    accounting_journal_reversal_validation
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    accounting_validate_journal_reversal();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0006_validate_journal_posting",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

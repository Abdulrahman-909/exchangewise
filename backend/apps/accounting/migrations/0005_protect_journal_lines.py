from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION accounting_protect_journal_line()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE

    old_entry_id bigint;
    new_entry_id bigint;
    entry_record record;

BEGIN

    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        old_entry_id := OLD.journal_entry_id;
    END IF;

    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        new_entry_id := NEW.journal_entry_id;
    END IF;


    FOR entry_record IN

        SELECT id, status
        FROM accounting_journalentry
        WHERE id IN (old_entry_id, new_entry_id)
        ORDER BY id
        FOR UPDATE

    LOOP

        IF entry_record.status IN ('posted', 'reversed') THEN

            RAISE EXCEPTION
                'Lines of finalized journal entries cannot be modified.'
                USING ERRCODE = '23514';

        END IF;

    END LOOP;


    IF TG_OP = 'DELETE' THEN

        RETURN OLD;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_journal_line_protection
BEFORE INSERT OR UPDATE OR DELETE
ON accounting_journalentryline
FOR EACH ROW
EXECUTE FUNCTION accounting_protect_journal_line();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    accounting_journal_line_protection
ON accounting_journalentryline;

DROP FUNCTION IF EXISTS
    accounting_protect_journal_line();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0004_protect_journal_entries",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

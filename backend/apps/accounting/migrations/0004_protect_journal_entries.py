from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION accounting_protect_journal_entry()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF TG_OP = 'DELETE' THEN

        IF OLD.status IN ('posted', 'reversed') THEN

            RAISE EXCEPTION
                'Finalized journal entries cannot be deleted.'
                USING ERRCODE = '23514';

        END IF;

        RETURN OLD;

    END IF;


    IF OLD.status = 'reversed' THEN

        IF NEW IS DISTINCT FROM OLD THEN

            RAISE EXCEPTION
                'Reversed journal entries cannot be modified.'
                USING ERRCODE = '23514';

        END IF;

        RETURN NEW;

    END IF;


    IF OLD.status = 'posted' THEN

        IF NEW.status NOT IN ('posted', 'reversed') THEN

            RAISE EXCEPTION
                'Posted journal entries cannot return to draft.'
                USING ERRCODE = '23514';

        END IF;


        IF ROW(
            NEW.id,
            NEW.entry_number,
            NEW.entry_date,
            NEW.description,
            NEW.source_type,
            NEW.source_reference,
            NEW.created_by_id,
            NEW.posted_by_id,
            NEW.posted_at,
            NEW.reversal_of_id,
            NEW.created_at
        )
        IS DISTINCT FROM
        ROW(
            OLD.id,
            OLD.entry_number,
            OLD.entry_date,
            OLD.description,
            OLD.source_type,
            OLD.source_reference,
            OLD.created_by_id,
            OLD.posted_by_id,
            OLD.posted_at,
            OLD.reversal_of_id,
            OLD.created_at
        ) THEN

            RAISE EXCEPTION
                'Posted journal entry data cannot be modified.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_journal_entry_protection
BEFORE UPDATE OR DELETE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION accounting_protect_journal_entry();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    accounting_journal_entry_protection
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    accounting_protect_journal_entry();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0003_journalentry_journal_unique_source_reference",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

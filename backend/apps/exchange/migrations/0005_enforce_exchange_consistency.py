from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION exchange_assert_journal_link(
    journal_id bigint
)
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
    journal RECORD;
    linked_count bigint;
BEGIN

    SELECT id, status, source_type
    INTO journal
    FROM accounting_journalentry
    WHERE id = journal_id;

    IF NOT FOUND THEN
        RETURN;
    END IF;

    IF journal.status NOT IN ('posted', 'reversed') THEN
        RETURN;
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM accounting_journalentryline AS line
        JOIN accounting_account AS account
            ON account.id = line.account_id
        WHERE line.journal_entry_id = journal_id
          AND account.code LIKE '1400-%'
    ) THEN
        RETURN;
    END IF;

    IF journal.source_type <> 'treasury' THEN
        RAISE EXCEPTION
            'FX clearing requires an exchange treasury journal.'
            USING ERRCODE = '23514';
    END IF;

    SELECT COUNT(*)
    INTO linked_count
    FROM treasury_cashtransaction AS movement
    JOIN exchange_exchangetransaction AS exchange
        ON (
            exchange.incoming_movement_id = movement.id
            OR exchange.outgoing_movement_id = movement.id
        )
    WHERE movement.journal_entry_id = journal_id;

    IF linked_count <> 1 THEN
        RAISE EXCEPTION
            'FX clearing journal requires exactly one exchange transaction.'
            USING ERRCODE = '23514';
    END IF;

END;
$$;


CREATE OR REPLACE FUNCTION exchange_check_journal_link()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    PERFORM exchange_assert_journal_link(NEW.id);

    RETURN NULL;

END;
$$;


DO $$
DECLARE
    existing_journal RECORD;
BEGIN

    FOR existing_journal IN
        SELECT DISTINCT journal.id
        FROM accounting_journalentry AS journal
        JOIN accounting_journalentryline AS line
            ON line.journal_entry_id = journal.id
        JOIN accounting_account AS account
            ON account.id = line.account_id
        WHERE journal.status IN ('posted', 'reversed')
          AND account.code LIKE '1400-%'
    LOOP

        PERFORM exchange_assert_journal_link(
            existing_journal.id
        );

    END LOOP;

END;
$$;


CREATE CONSTRAINT TRIGGER exchange_journal_consistency
AFTER INSERT OR UPDATE
ON accounting_journalentry
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION exchange_check_journal_link();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    exchange_journal_consistency
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    exchange_check_journal_link();

DROP FUNCTION IF EXISTS
    exchange_assert_journal_link(bigint);
"""


class Migration(migrations.Migration):

    dependencies = [
        ("exchange", "0004_validate_clearing_accounts"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

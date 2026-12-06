from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION treasury_validate_session_ledger()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    mapping_record RECORD;

    ledger_opening NUMERIC;
    ledger_closing NUMERIC;

    total_incoming NUMERIC;
    total_outgoing NUMERIC;

    expected_closing NUMERIC;

    recorded_opening NUMERIC;
    recorded_closing NUMERIC;

BEGIN

    IF OLD.status <> 'open'
        OR NEW.status <> 'closed'
    THEN
        RETURN NEW;
    END IF;

    FOR mapping_record IN

        SELECT id, account_id
        FROM treasury_cashregisteraccount
        WHERE register_id = NEW.register_id
          AND is_active = TRUE
        ORDER BY account_id

    LOOP

        PERFORM id
        FROM accounting_account
        WHERE id = mapping_record.account_id
        FOR SHARE;

        SELECT

            COALESCE(
                SUM(line.debit - line.credit)
                FILTER (
                    WHERE journal.entry_date
                        < NEW.business_date
                ),
                0
            ),

            COALESCE(
                SUM(line.debit - line.credit),
                0
            )

        INTO
            ledger_opening,
            ledger_closing

        FROM accounting_journalentryline AS line

        JOIN accounting_journalentry AS journal
            ON journal.id = line.journal_entry_id

        WHERE line.account_id = mapping_record.account_id
          AND journal.status IN ('posted', 'reversed')
          AND journal.entry_date <= NEW.business_date;


        SELECT COALESCE(SUM(amount), 0)

        INTO total_incoming

        FROM treasury_cashtransaction

        WHERE destination_session_id = NEW.id
          AND destination_account_id = mapping_record.id
          AND transaction_type IN ('cash_in', 'transfer');


        SELECT COALESCE(SUM(amount), 0)

        INTO total_outgoing

        FROM treasury_cashtransaction

        WHERE source_session_id = NEW.id
          AND source_account_id = mapping_record.id
          AND transaction_type IN ('cash_out', 'transfer');


        expected_closing :=
            ledger_opening
            + total_incoming
            - total_outgoing;


        SELECT expected_amount

        INTO recorded_opening

        FROM treasury_cashcount

        WHERE session_id = NEW.id
          AND register_account_id = mapping_record.id
          AND count_type = 'opening';


        SELECT expected_amount

        INTO recorded_closing

        FROM treasury_cashcount

        WHERE session_id = NEW.id
          AND register_account_id = mapping_record.id
          AND count_type = 'closing';


        IF recorded_opening
            IS DISTINCT FROM ledger_opening
        THEN

            RAISE EXCEPTION
                'Opening count does not match the accounting ledger.'
                USING ERRCODE = '23514';

        END IF;


        IF expected_closing
            IS DISTINCT FROM ledger_closing
        THEN

            RAISE EXCEPTION
                'Session movements do not reconcile with the accounting ledger.'
                USING ERRCODE = '23514';

        END IF;


        IF recorded_closing
            IS DISTINCT FROM ledger_closing
        THEN

            RAISE EXCEPTION
                'Closing count does not match the accounting ledger.'
                USING ERRCODE = '23514';

        END IF;

    END LOOP;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_zzzz_session_ledger
BEFORE UPDATE
ON treasury_cashsession
FOR EACH ROW
EXECUTE FUNCTION treasury_validate_session_ledger();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_zzzz_session_ledger
ON treasury_cashsession;

DROP FUNCTION IF EXISTS
    treasury_validate_session_ledger();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0019_protect_session_requirements"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

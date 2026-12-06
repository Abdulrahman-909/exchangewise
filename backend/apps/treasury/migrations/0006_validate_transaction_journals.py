from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_validate_transaction_journal()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    source_ledger_id bigint;
    destination_ledger_id bigint;
    journal_line_count bigint;
    valid_line_count bigint;
    counterpart_line_count bigint;
BEGIN

    IF NEW.source_account_id IS NOT NULL THEN

        SELECT account_id
        INTO source_ledger_id
        FROM treasury_cashregisteraccount
        WHERE id = NEW.source_account_id;

        IF NOT FOUND THEN
            RAISE EXCEPTION
                'Source cash ledger account does not exist.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    IF NEW.destination_account_id IS NOT NULL THEN

        SELECT account_id
        INTO destination_ledger_id
        FROM treasury_cashregisteraccount
        WHERE id = NEW.destination_account_id;

        IF NOT FOUND THEN
            RAISE EXCEPTION
                'Destination cash ledger account does not exist.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    SELECT COUNT(*)
    INTO journal_line_count
    FROM accounting_journalentryline
    WHERE journal_entry_id = NEW.journal_entry_id;

    IF journal_line_count <> 2 THEN
        RAISE EXCEPTION
            'Cash transaction journal must contain exactly two lines.'
            USING ERRCODE = '23514';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM accounting_journalentryline AS line
        JOIN accounting_account AS account
            ON account.id = line.account_id
        WHERE line.journal_entry_id = NEW.journal_entry_id
          AND account.currency_id IS DISTINCT FROM NEW.currency_id
    ) THEN
        RAISE EXCEPTION
            'Cash transaction journal currency mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.transaction_type = 'cash_in' THEN

        SELECT COUNT(*)
        INTO valid_line_count
        FROM accounting_journalentryline
        WHERE journal_entry_id = NEW.journal_entry_id
          AND account_id = destination_ledger_id
          AND debit = NEW.amount
          AND credit = 0;

        IF valid_line_count <> 1 THEN
            RAISE EXCEPTION
                'Cash in journal debit does not match transaction.'
                USING ERRCODE = '23514';
        END IF;

        SELECT COUNT(*)
        INTO counterpart_line_count
        FROM accounting_journalentryline AS line
        WHERE line.journal_entry_id = NEW.journal_entry_id
          AND line.credit = NEW.amount
          AND line.debit = 0
          AND NOT EXISTS (
              SELECT 1
              FROM treasury_cashregisteraccount AS mapping
              WHERE mapping.account_id = line.account_id
          );

        IF counterpart_line_count <> 1 THEN
            RAISE EXCEPTION
                'Invalid cash in counterpart account.'
                USING ERRCODE = '23514';
        END IF;

    ELSIF NEW.transaction_type = 'cash_out' THEN

        SELECT COUNT(*)
        INTO valid_line_count
        FROM accounting_journalentryline
        WHERE journal_entry_id = NEW.journal_entry_id
          AND account_id = source_ledger_id
          AND credit = NEW.amount
          AND debit = 0;

        IF valid_line_count <> 1 THEN
            RAISE EXCEPTION
                'Cash out journal credit does not match transaction.'
                USING ERRCODE = '23514';
        END IF;

        SELECT COUNT(*)
        INTO counterpart_line_count
        FROM accounting_journalentryline AS line
        WHERE line.journal_entry_id = NEW.journal_entry_id
          AND line.debit = NEW.amount
          AND line.credit = 0
          AND NOT EXISTS (
              SELECT 1
              FROM treasury_cashregisteraccount AS mapping
              WHERE mapping.account_id = line.account_id
          );

        IF counterpart_line_count <> 1 THEN
            RAISE EXCEPTION
                'Invalid cash out counterpart account.'
                USING ERRCODE = '23514';
        END IF;

    ELSIF NEW.transaction_type = 'transfer' THEN

        SELECT COUNT(*)
        INTO valid_line_count
        FROM accounting_journalentryline
        WHERE journal_entry_id = NEW.journal_entry_id
          AND (
              (
                  account_id = source_ledger_id
                  AND credit = NEW.amount
                  AND debit = 0
              )
              OR
              (
                  account_id = destination_ledger_id
                  AND debit = NEW.amount
                  AND credit = 0
              )
          );

        IF valid_line_count <> 2 THEN
            RAISE EXCEPTION
                'Transfer journal lines do not match transaction.'
                USING ERRCODE = '23514';
        END IF;

    ELSE

        RAISE EXCEPTION
            'Invalid cash transaction type.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_zz_transaction_journal_validation
BEFORE INSERT
ON treasury_cashtransaction
FOR EACH ROW
EXECUTE FUNCTION treasury_validate_transaction_journal();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_zz_transaction_journal_validation
ON treasury_cashtransaction;

DROP FUNCTION IF EXISTS
    treasury_validate_transaction_journal();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0005_protect_cash_counts"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

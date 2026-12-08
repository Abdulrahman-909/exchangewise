from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION exchange_validate_clearing_accounts()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    valid_incoming bigint;
    valid_outgoing bigint;
BEGIN

    SELECT COUNT(*)
    INTO valid_incoming
    FROM treasury_cashtransaction AS movement
    JOIN accounting_journalentryline AS line
        ON line.journal_entry_id = movement.journal_entry_id
    JOIN accounting_account AS account
        ON account.id = line.account_id
    JOIN accounting_account AS parent
        ON parent.id = account.parent_id
    JOIN currencies_currency AS currency
        ON currency.id = movement.currency_id
    WHERE movement.id = NEW.incoming_movement_id
      AND line.credit = movement.amount
      AND line.debit = 0
      AND parent.code = '1400'
      AND account.code = '1400-' || currency.code
      AND account.currency_id = movement.currency_id
      AND account.account_type = 'asset'
      AND account.is_system = TRUE
      AND account.is_postable = TRUE
      AND account.is_active = TRUE
      AND NOT EXISTS (
          SELECT 1
          FROM treasury_cashregisteraccount AS mapping
          WHERE mapping.account_id = account.id
      );

    IF valid_incoming <> 1 THEN
        RAISE EXCEPTION
            'Invalid incoming FX clearing account.'
            USING ERRCODE = '23514';
    END IF;

    SELECT COUNT(*)
    INTO valid_outgoing
    FROM treasury_cashtransaction AS movement
    JOIN accounting_journalentryline AS line
        ON line.journal_entry_id = movement.journal_entry_id
    JOIN accounting_account AS account
        ON account.id = line.account_id
    JOIN accounting_account AS parent
        ON parent.id = account.parent_id
    JOIN currencies_currency AS currency
        ON currency.id = movement.currency_id
    WHERE movement.id = NEW.outgoing_movement_id
      AND line.debit = movement.amount
      AND line.credit = 0
      AND parent.code = '1400'
      AND account.code = '1400-' || currency.code
      AND account.currency_id = movement.currency_id
      AND account.account_type = 'asset'
      AND account.is_system = TRUE
      AND account.is_postable = TRUE
      AND account.is_active = TRUE
      AND NOT EXISTS (
          SELECT 1
          FROM treasury_cashregisteraccount AS mapping
          WHERE mapping.account_id = account.id
      );

    IF valid_outgoing <> 1 THEN
        RAISE EXCEPTION
            'Invalid outgoing FX clearing account.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER exchange_zzz_clearing_validation
BEFORE INSERT
ON exchange_exchangetransaction
FOR EACH ROW
EXECUTE FUNCTION exchange_validate_clearing_accounts();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    exchange_zzz_clearing_validation
ON exchange_exchangetransaction;

DROP FUNCTION IF EXISTS
    exchange_validate_clearing_accounts();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("exchange", "0003_validate_exchange_rates"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

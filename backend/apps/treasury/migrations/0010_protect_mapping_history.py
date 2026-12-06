from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_protect_mapping_history()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    PERFORM id
    FROM treasury_cashregister
    WHERE id = NEW.register_id
    FOR SHARE;

    PERFORM id
    FROM accounting_account
    WHERE id = NEW.account_id
    FOR UPDATE;

    IF NOT FOUND THEN

        RAISE EXCEPTION
            'Accounting account does not exist.'
            USING ERRCODE = '23514';

    END IF;

    IF EXISTS (
        SELECT 1
        FROM accounting_journalentryline AS line
        JOIN accounting_journalentry AS journal
            ON journal.id = line.journal_entry_id
        WHERE line.account_id = NEW.account_id
          AND journal.status IN ('posted', 'reversed')
    ) THEN

        RAISE EXCEPTION
            'Accounts with finalized journal history cannot be mapped to cash registers.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_aa_mapping_history_protection
BEFORE INSERT
ON treasury_cashregisteraccount
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_mapping_history();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_aa_mapping_history_protection
ON treasury_cashregisteraccount;

DROP FUNCTION IF EXISTS
    treasury_protect_mapping_history();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "treasury",
            "0009_protect_treasury_reversals",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION remittances_protect_managed_accounts()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
    THEN

        IF EXISTS (
            SELECT 1
            FROM accounting_journalentryline AS line
            JOIN accounting_account AS account
                ON account.id = line.account_id
            WHERE line.journal_entry_id = NEW.id
              AND (
                  account.code LIKE '1500-%'
                  OR account.code = '1500'
              )
        ) THEN

            RAISE EXCEPTION
                'Remittance clearing requires an authorized remittance operation.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER remittances_managed_account_protection
BEFORE UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION remittances_protect_managed_accounts();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    remittances_managed_account_protection
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    remittances_protect_managed_accounts();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "remittances",
            "0003_remittancepayment_allocation_journal",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

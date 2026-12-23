from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION expenses_validate_managed_journal()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE

    uses_other_income boolean;

    linked_transaction boolean;

BEGIN

    SELECT EXISTS (

        SELECT 1

        FROM accounting_journalentryline AS line

        JOIN accounting_account AS account

          ON account.id = line.account_id

        LEFT JOIN accounting_account AS parent

          ON parent.id = account.parent_id

        WHERE line.journal_entry_id = NEW.id

          AND (
              parent.code = '4300'
              OR account.code LIKE '4300-%'
          )

    )

    INTO uses_other_income;


    SELECT EXISTS (

        SELECT 1

        FROM treasury_cashtransaction AS movement

        JOIN expenses_incomeexpensetransaction AS expense

          ON expense.cash_transaction_id = movement.id

        JOIN expenses_incomeexpensecategory AS category

          ON category.id = expense.category_id

        WHERE movement.journal_entry_id = NEW.id

          AND (
              NOT uses_other_income
              OR category.kind = 'income'
          )

    )

    INTO linked_transaction;


    IF linked_transaction AND NEW.status <> 'posted' THEN

        RAISE EXCEPTION
            'Income and expense journals must be reversed through the financial module.'
            USING ERRCODE = '23514';

    END IF;


    IF uses_other_income AND NOT linked_transaction THEN

        RAISE EXCEPTION
            'Other income accounts require an authorized income transaction.'
            USING ERRCODE = '23514';

    END IF;


    RETURN NULL;

END;
$$;


CREATE CONSTRAINT TRIGGER expenses_managed_income_journal

AFTER INSERT OR UPDATE

ON accounting_journalentry

DEFERRABLE INITIALLY DEFERRED

FOR EACH ROW

WHEN (NEW.status IN ('posted', 'reversed'))

EXECUTE FUNCTION expenses_validate_managed_journal();


DO $$
BEGIN

    IF EXISTS (

        SELECT 1

        FROM accounting_journalentry AS journal

        JOIN accounting_journalentryline AS line

          ON line.journal_entry_id = journal.id

        JOIN accounting_account AS account

          ON account.id = line.account_id

        LEFT JOIN accounting_account AS parent

          ON parent.id = account.parent_id

        WHERE journal.status IN ('posted', 'reversed')

          AND (
              parent.code = '4300'
              OR account.code LIKE '4300-%'
          )

          AND NOT EXISTS (

              SELECT 1

              FROM treasury_cashtransaction AS movement

              JOIN expenses_incomeexpensetransaction AS expense

                ON expense.cash_transaction_id = movement.id

              JOIN expenses_incomeexpensecategory AS category

                ON category.id = expense.category_id

              WHERE movement.journal_entry_id = journal.id

                AND category.kind = 'income'
          )

    ) THEN

        RAISE EXCEPTION
            'Existing other income postings require reconciliation before migration.'
            USING ERRCODE = '23514';

    END IF;

END;
$$;
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    expenses_managed_income_journal
ON accounting_journalentry;

DROP FUNCTION IF EXISTS expenses_validate_managed_journal();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("expenses", "0002_protect_financial_records"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION accounting_validate_journal_posting()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE

    line_count bigint;

BEGIN

    IF TG_OP = 'INSERT' THEN

        IF NEW.status <> 'draft' THEN

            RAISE EXCEPTION
                'Journal entries must be created as draft.'
                USING ERRCODE = '23514';

        END IF;

        RETURN NEW;

    END IF;


    IF OLD.status = 'draft'
       AND NEW.status = 'reversed' THEN

        RAISE EXCEPTION
            'Draft journal entries cannot be reversed.'
            USING ERRCODE = '23514';

    END IF;


    IF OLD.status = 'draft'
       AND NEW.status = 'posted' THEN


        SELECT COUNT(*)
        INTO line_count
        FROM accounting_journalentryline
        WHERE journal_entry_id = NEW.id;


        IF line_count < 2 THEN

            RAISE EXCEPTION
                'A posted journal entry requires at least two lines.'
                USING ERRCODE = '23514';

        END IF;


        PERFORM a.id
        FROM accounting_account a
        WHERE a.id IN (
            SELECT account_id
            FROM accounting_journalentryline
            WHERE journal_entry_id = NEW.id
        )
        ORDER BY a.id
        FOR UPDATE;


        PERFORM c.id
        FROM currencies_currency c
        WHERE c.id IN (
            SELECT a.currency_id
            FROM accounting_journalentryline l
            JOIN accounting_account a
                ON a.id = l.account_id
            WHERE l.journal_entry_id = NEW.id
        )
        ORDER BY c.id
        FOR UPDATE;


        IF EXISTS (

            SELECT 1
            FROM accounting_journalentryline l
            JOIN accounting_account a
                ON a.id = l.account_id
            WHERE l.journal_entry_id = NEW.id
              AND a.currency_id IS NULL

        ) THEN

            RAISE EXCEPTION
                'Journal accounts must have a currency.'
                USING ERRCODE = '23514';

        END IF;


        IF EXISTS (

            SELECT 1
            FROM accounting_journalentryline l
            WHERE l.journal_entry_id = NEW.id
              AND (
                  l.debit::text IN (
                      'NaN', 'Infinity', '-Infinity'
                  )
                  OR l.credit::text IN (
                      'NaN', 'Infinity', '-Infinity'
                  )
              )

        ) THEN

            RAISE EXCEPTION
                'Journal amounts must be finite.'
                USING ERRCODE = '23514';

        END IF;


        IF NEW.source_type <> 'reversal' THEN


            IF EXISTS (

                SELECT 1
                FROM accounting_journalentryline l
                JOIN accounting_account a
                    ON a.id = l.account_id
                JOIN currencies_currency c
                    ON c.id = a.currency_id
                WHERE l.journal_entry_id = NEW.id
                  AND (
                      NOT a.is_active
                      OR NOT a.is_postable
                      OR NOT c.is_active
                  )

            ) THEN

                RAISE EXCEPTION
                    'Journal contains inactive or non-postable accounts or currencies.'
                    USING ERRCODE = '23514';

            END IF;


            IF EXISTS (

                SELECT 1
                FROM accounting_journalentryline l
                JOIN accounting_account a
                    ON a.id = l.account_id
                JOIN currencies_currency c
                    ON c.id = a.currency_id
                WHERE l.journal_entry_id = NEW.id
                  AND (
                      l.debit <> ROUND(
                          l.debit,
                          c.decimal_places::integer
                      )
                      OR l.credit <> ROUND(
                          l.credit,
                          c.decimal_places::integer
                      )
                  )

            ) THEN

                RAISE EXCEPTION
                    'Journal amounts exceed currency precision.'
                    USING ERRCODE = '23514';

            END IF;


        END IF;


        IF EXISTS (

            SELECT a.currency_id
            FROM accounting_journalentryline l
            JOIN accounting_account a
                ON a.id = l.account_id
            WHERE l.journal_entry_id = NEW.id
            GROUP BY a.currency_id
            HAVING SUM(l.debit) <> SUM(l.credit)

        ) THEN

            RAISE EXCEPTION
                'Journal entry must balance in every currency.'
                USING ERRCODE = '23514';

        END IF;


    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_journal_posting_validation
BEFORE INSERT OR UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION accounting_validate_journal_posting();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    accounting_journal_posting_validation
ON accounting_journalentry;

DROP FUNCTION IF EXISTS
    accounting_validate_journal_posting();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0005_protect_journal_lines",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

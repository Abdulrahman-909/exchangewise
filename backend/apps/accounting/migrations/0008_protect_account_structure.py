from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION accounting_protect_account_structure()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    parent_account record;
BEGIN

    IF TG_OP = 'DELETE' THEN

        IF OLD.is_system THEN
            RAISE EXCEPTION
                'System accounts cannot be deleted.'
                USING ERRCODE = '23514';
        END IF;

        IF EXISTS (
            SELECT 1
            FROM accounting_journalentryline
            WHERE account_id = OLD.id
        ) THEN
            RAISE EXCEPTION
                'Accounts with journal lines cannot be deleted.'
                USING ERRCODE = '23514';
        END IF;

        RETURN OLD;

    END IF;


    IF TG_OP = 'UPDATE' THEN

        IF ROW(
            NEW.id,
            NEW.code,
            NEW.account_type,
            NEW.currency_id,
            NEW.parent_id,
            NEW.is_postable,
            NEW.is_system
        ) IS DISTINCT FROM ROW(
            OLD.id,
            OLD.code,
            OLD.account_type,
            OLD.currency_id,
            OLD.parent_id,
            OLD.is_postable,
            OLD.is_system
        ) THEN

            IF OLD.is_system THEN
                RAISE EXCEPTION
                    'System account structure cannot be modified.'
                    USING ERRCODE = '23514';
            END IF;

            IF EXISTS (
                SELECT 1
                FROM accounting_journalentryline
                WHERE account_id = OLD.id
            ) THEN
                RAISE EXCEPTION
                    'Account structure cannot be modified after use.'
                    USING ERRCODE = '23514';
            END IF;

            IF EXISTS (
                SELECT 1
                FROM accounting_account
                WHERE parent_id = OLD.id
            ) THEN
                RAISE EXCEPTION
                    'Account structure cannot be modified while it has children.'
                    USING ERRCODE = '23514';
            END IF;

        END IF;

    END IF;


    IF NEW.parent_id IS NOT NULL THEN

        IF NEW.parent_id = NEW.id THEN
            RAISE EXCEPTION
                'An account cannot be its own parent.'
                USING ERRCODE = '23514';
        END IF;

        SELECT *
        INTO parent_account
        FROM accounting_account
        WHERE id = NEW.parent_id
        FOR UPDATE;

        IF NOT FOUND THEN
            RAISE EXCEPTION
                'Parent account does not exist.'
                USING ERRCODE = '23514';
        END IF;

        IF parent_account.is_postable THEN
            RAISE EXCEPTION
                'Postable accounts cannot have children.'
                USING ERRCODE = '23514';
        END IF;

        IF parent_account.account_type <> NEW.account_type THEN
            RAISE EXCEPTION
                'Parent and child account types must match.'
                USING ERRCODE = '23514';
        END IF;

        IF EXISTS (
            WITH RECURSIVE ancestors AS (

                SELECT id, parent_id
                FROM accounting_account
                WHERE id = NEW.parent_id

                UNION

                SELECT a.id, a.parent_id
                FROM accounting_account a
                JOIN ancestors p
                    ON a.id = p.parent_id

            )

            SELECT 1
            FROM ancestors
            WHERE id = NEW.id
        ) THEN
            RAISE EXCEPTION
                'Circular account hierarchy is not allowed.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_account_structure_protection
BEFORE INSERT OR UPDATE OR DELETE
ON accounting_account
FOR EACH ROW
EXECUTE FUNCTION accounting_protect_account_structure();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    accounting_account_structure_protection
ON accounting_account;

DROP FUNCTION IF EXISTS
    accounting_protect_account_structure();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0007_validate_journal_reversal",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

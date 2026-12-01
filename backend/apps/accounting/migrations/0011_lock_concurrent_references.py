from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION
    accounting_lock_line_accounts()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE

    old_account_id bigint;
    new_account_id bigint;

BEGIN

    IF TG_OP = 'UPDATE' THEN
        old_account_id := OLD.account_id;
    END IF;

    new_account_id := NEW.account_id;

    PERFORM id
    FROM accounting_account
    WHERE id IN (
        old_account_id,
        new_account_id
    )
    ORDER BY id
    FOR SHARE;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_zz_line_account_lock
BEFORE INSERT OR UPDATE
ON accounting_journalentryline
FOR EACH ROW
EXECUTE FUNCTION accounting_lock_line_accounts();


CREATE OR REPLACE FUNCTION
    accounting_lock_account_currencies()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE

    old_currency_id bigint;
    new_currency_id bigint;

BEGIN

    IF TG_OP = 'UPDATE' THEN

        IF NEW.currency_id IS NOT DISTINCT FROM
           OLD.currency_id THEN
            RETURN NEW;
        END IF;

        old_currency_id := OLD.currency_id;

    END IF;

    new_currency_id := NEW.currency_id;

    PERFORM id
    FROM currencies_currency
    WHERE id IN (
        old_currency_id,
        new_currency_id
    )
    ORDER BY id
    FOR SHARE;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_zz_account_currency_lock
BEFORE INSERT OR UPDATE
ON accounting_account
FOR EACH ROW
EXECUTE FUNCTION accounting_lock_account_currencies();


CREATE OR REPLACE FUNCTION
    accounting_lock_rate_currencies()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE

    old_base_id bigint;
    old_quote_id bigint;

BEGIN

    IF TG_OP = 'UPDATE' THEN

        old_base_id := OLD.base_currency_id;
        old_quote_id := OLD.quote_currency_id;

    END IF;

    PERFORM id
    FROM currencies_currency
    WHERE id IN (
        old_base_id,
        old_quote_id,
        NEW.base_currency_id,
        NEW.quote_currency_id
    )
    ORDER BY id
    FOR SHARE;

    RETURN NEW;

END;
$$;


CREATE TRIGGER accounting_rate_currency_lock
BEFORE INSERT OR UPDATE
ON currencies_exchangerate
FOR EACH ROW
EXECUTE FUNCTION accounting_lock_rate_currencies();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    accounting_rate_currency_lock
ON currencies_exchangerate;

DROP FUNCTION IF EXISTS
    accounting_lock_rate_currencies();


DROP TRIGGER IF EXISTS
    accounting_zz_account_currency_lock
ON accounting_account;

DROP FUNCTION IF EXISTS
    accounting_lock_account_currencies();


DROP TRIGGER IF EXISTS
    accounting_zz_line_account_lock
ON accounting_journalentryline;

DROP FUNCTION IF EXISTS
    accounting_lock_line_accounts();
"""


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounting",
            "0010_protect_currency_structure",
        ),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

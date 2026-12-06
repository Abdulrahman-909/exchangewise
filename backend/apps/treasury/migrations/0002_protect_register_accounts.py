from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_protect_register_account()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    linked_account RECORD;
    linked_register RECORD;
    linked_currency RECORD;
BEGIN

    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION
            'Cash register account mappings cannot be deleted.'
            USING ERRCODE = '23514';
    END IF;

    IF TG_OP = 'UPDATE' THEN

        IF NEW.id IS DISTINCT FROM OLD.id
            OR NEW.register_id IS DISTINCT FROM OLD.register_id
            OR NEW.currency_id IS DISTINCT FROM OLD.currency_id
            OR NEW.account_id IS DISTINCT FROM OLD.account_id
            OR NEW.created_at IS DISTINCT FROM OLD.created_at
        THEN
            RAISE EXCEPTION
                'Cash register account mapping is immutable.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    SELECT id, is_active
    INTO linked_register
    FROM treasury_cashregister
    WHERE id = NEW.register_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Cash register does not exist.'
            USING ERRCODE = '23514';
    END IF;

    SELECT id, account_type, currency_id,
           is_postable, is_active
    INTO linked_account
    FROM accounting_account
    WHERE id = NEW.account_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Accounting account does not exist.'
            USING ERRCODE = '23514';
    END IF;

    SELECT id, is_active
    INTO linked_currency
    FROM currencies_currency
    WHERE id = NEW.currency_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Currency does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_account.account_type <> 'asset' THEN
        RAISE EXCEPTION
            'Cash register account must be an asset account.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT linked_account.is_postable THEN
        RAISE EXCEPTION
            'Cash register account must be postable.'
            USING ERRCODE = '23514';
    END IF;

    IF linked_account.currency_id
        IS DISTINCT FROM NEW.currency_id
    THEN
        RAISE EXCEPTION
            'Cash register account currency mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.is_active THEN

        IF NOT linked_register.is_active THEN
            RAISE EXCEPTION
                'Cash register must be active.'
                USING ERRCODE = '23514';
        END IF;

        IF NOT linked_account.is_active THEN
            RAISE EXCEPTION
                'Accounting account must be active.'
                USING ERRCODE = '23514';
        END IF;

        IF NOT linked_currency.is_active THEN
            RAISE EXCEPTION
                'Currency must be active.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_register_account_protection
BEFORE INSERT OR UPDATE OR DELETE
ON treasury_cashregisteraccount
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_register_account();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_register_account_protection
ON treasury_cashregisteraccount;

DROP FUNCTION IF EXISTS
    treasury_protect_register_account();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

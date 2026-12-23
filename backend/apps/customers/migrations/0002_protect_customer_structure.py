from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION customers_protect_customer()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Customers cannot be deleted.'
            USING ERRCODE = '23514';
    END IF;

    IF ROW(NEW.id, NEW.code, NEW.created_by_id, NEW.created_at)
        IS DISTINCT FROM
        ROW(OLD.id, OLD.code, OLD.created_by_id, OLD.created_at)
    THEN
        RAISE EXCEPTION 'Customer identity cannot be modified.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER customers_customer_protection
BEFORE UPDATE OR DELETE ON customers_customer
FOR EACH ROW
EXECUTE FUNCTION customers_protect_customer();


CREATE OR REPLACE FUNCTION customers_protect_customer_account()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    customer_record record;
    currency_record record;
    receivable record;
    payable record;
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Customer accounts cannot be deleted.'
            USING ERRCODE = '23514';
    END IF;

    IF TG_OP = 'UPDATE' THEN
        IF ROW(
            NEW.id,
            NEW.customer_id,
            NEW.currency_id,
            NEW.receivable_account_id,
            NEW.payable_account_id,
            NEW.created_by_id,
            NEW.created_at
        ) IS DISTINCT FROM ROW(
            OLD.id,
            OLD.customer_id,
            OLD.currency_id,
            OLD.receivable_account_id,
            OLD.payable_account_id,
            OLD.created_by_id,
            OLD.created_at
        ) THEN
            RAISE EXCEPTION 'Customer account identity is immutable.'
                USING ERRCODE = '23514';
        END IF;

        RETURN NEW;
    END IF;

    SELECT * INTO customer_record
    FROM customers_customer
    WHERE id = NEW.customer_id
    FOR UPDATE;

    IF NOT FOUND OR NOT customer_record.is_active THEN
        RAISE EXCEPTION 'An active customer is required.'
            USING ERRCODE = '23514';
    END IF;

    SELECT * INTO currency_record
    FROM currencies_currency
    WHERE id = NEW.currency_id
    FOR SHARE;

    IF NOT FOUND OR NOT currency_record.is_active THEN
        RAISE EXCEPTION 'An active currency is required.'
            USING ERRCODE = '23514';
    END IF;

    PERFORM id
    FROM accounting_account
    WHERE id IN (
        NEW.receivable_account_id,
        NEW.payable_account_id
    )
    ORDER BY id
    FOR UPDATE;

    SELECT a.*, p.code AS parent_code
    INTO receivable
    FROM accounting_account a
    LEFT JOIN accounting_account p ON p.id = a.parent_id
    WHERE a.id = NEW.receivable_account_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Receivable account does not exist.'
            USING ERRCODE = '23514';
    END IF;

    SELECT a.*, p.code AS parent_code
    INTO payable
    FROM accounting_account a
    LEFT JOIN accounting_account p ON p.id = a.parent_id
    WHERE a.id = NEW.payable_account_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Payable account does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF receivable.account_type <> 'asset'
        OR receivable.currency_id IS DISTINCT FROM NEW.currency_id
        OR receivable.parent_code IS DISTINCT FROM '1300'
        OR NOT receivable.is_postable
        OR NOT receivable.is_system
        OR NOT receivable.is_active
        OR receivable.code <> (
            '1300-' || currency_record.code ||
            '-' || customer_record.code
        )
    THEN
        RAISE EXCEPTION 'Invalid customer receivable account.'
            USING ERRCODE = '23514';
    END IF;

    IF payable.account_type <> 'liability'
        OR payable.currency_id IS DISTINCT FROM NEW.currency_id
        OR payable.parent_code IS DISTINCT FROM '2100'
        OR NOT payable.is_postable
        OR NOT payable.is_system
        OR NOT payable.is_active
        OR payable.code <> (
            '2100-' || currency_record.code ||
            '-' || customer_record.code
        )
    THEN
        RAISE EXCEPTION 'Invalid customer payable account.'
            USING ERRCODE = '23514';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM accounting_journalentryline
        WHERE account_id IN (
            NEW.receivable_account_id,
            NEW.payable_account_id
        )
    ) THEN
        RAISE EXCEPTION
            'Customer ledger accounts must not contain existing journal lines.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER customers_account_protection
BEFORE INSERT OR UPDATE OR DELETE ON customers_customeraccount
FOR EACH ROW
EXECUTE FUNCTION customers_protect_customer_account();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS customers_account_protection
ON customers_customeraccount;

DROP FUNCTION IF EXISTS customers_protect_customer_account();

DROP TRIGGER IF EXISTS customers_customer_protection
ON customers_customer;

DROP FUNCTION IF EXISTS customers_protect_customer();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

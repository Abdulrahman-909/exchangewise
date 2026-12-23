from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION customers_validate_transaction()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    mapping customers_customeraccount%ROWTYPE;
    movement treasury_cashtransaction%ROWTYPE;
    journal accounting_journalentry%ROWTYPE;
    original_loan customers_customertransaction%ROWTYPE;

    cash_ledger_id bigint;
    debit_ledger_id bigint;
    credit_ledger_id bigint;
    available numeric;
    repaid numeric;
BEGIN

    IF TG_OP <> 'INSERT' THEN

        RAISE EXCEPTION
            'Customer financial transactions are immutable.'
            USING ERRCODE = '23514';

    END IF;

    SELECT *
    INTO mapping
    FROM customers_customeraccount
    WHERE id = NEW.customer_account_id
    FOR UPDATE;

    IF NOT FOUND OR NOT mapping.is_active THEN
        RAISE EXCEPTION 'An active customer account is required.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM customers_customer
        WHERE id = mapping.customer_id
          AND is_active
    ) THEN
        RAISE EXCEPTION 'An active customer is required.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM currencies_currency
        WHERE id = mapping.currency_id
          AND is_active
          AND NEW.amount > 0
          AND NEW.amount = trunc(
              NEW.amount,
              decimal_places::integer
          )
    ) THEN
        RAISE EXCEPTION 'Invalid customer transaction amount or currency.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM accounts_user
        WHERE id = NEW.created_by_id
          AND is_active
          AND role IN ('owner', 'manager')
    ) THEN
        RAISE EXCEPTION 'Customer operation requires management permission.'
            USING ERRCODE = '23514';
    END IF;

    SELECT *
    INTO movement
    FROM treasury_cashtransaction
    WHERE id = NEW.cash_transaction_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Customer cash movement does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF movement.reference IS DISTINCT FROM NEW.reference
        OR movement.currency_id IS DISTINCT FROM mapping.currency_id
        OR movement.amount IS DISTINCT FROM NEW.amount
        OR movement.transaction_date IS DISTINCT FROM NEW.business_date
        OR movement.created_by_id IS DISTINCT FROM NEW.created_by_id
    THEN
        RAISE EXCEPTION 'Customer cash movement details do not match.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.operation IN ('deposit', 'repayment') THEN

        IF movement.transaction_type <> 'cash_in'
            OR movement.destination_session_id
                IS DISTINCT FROM NEW.session_id
        THEN
            RAISE EXCEPTION 'A matching cash-in movement is required.'
                USING ERRCODE = '23514';
        END IF;

        SELECT account_id
        INTO cash_ledger_id
        FROM treasury_cashregisteraccount
        WHERE id = movement.destination_account_id;

        debit_ledger_id := cash_ledger_id;

        IF NEW.operation = 'deposit' THEN
            credit_ledger_id := mapping.payable_account_id;
        ELSE
            credit_ledger_id := mapping.receivable_account_id;
        END IF;

    ELSIF NEW.operation IN ('withdrawal', 'loan') THEN

        IF movement.transaction_type <> 'cash_out'
            OR movement.source_session_id
                IS DISTINCT FROM NEW.session_id
        THEN
            RAISE EXCEPTION 'A matching cash-out movement is required.'
                USING ERRCODE = '23514';
        END IF;

        SELECT account_id
        INTO cash_ledger_id
        FROM treasury_cashregisteraccount
        WHERE id = movement.source_account_id;

        credit_ledger_id := cash_ledger_id;

        IF NEW.operation = 'withdrawal' THEN
            debit_ledger_id := mapping.payable_account_id;
        ELSE
            debit_ledger_id := mapping.receivable_account_id;
        END IF;

    ELSE

        RAISE EXCEPTION 'Invalid customer operation.'
            USING ERRCODE = '23514';

    END IF;

    IF cash_ledger_id IS NULL THEN
        RAISE EXCEPTION 'Customer cash ledger does not exist.'
            USING ERRCODE = '23514';
    END IF;

    SELECT *
    INTO journal
    FROM accounting_journalentry
    WHERE id = movement.journal_entry_id;

    IF NOT FOUND
        OR journal.status <> 'posted'
        OR journal.source_type <> 'treasury'
        OR journal.source_reference <> NEW.reference::text
        OR journal.entry_date IS DISTINCT FROM NEW.business_date
        OR journal.created_by_id IS DISTINCT FROM NEW.created_by_id
    THEN
        RAISE EXCEPTION 'Invalid customer accounting journal.'
            USING ERRCODE = '23514';
    END IF;

    IF (
        SELECT COUNT(*)
        FROM accounting_journalentryline
        WHERE journal_entry_id = journal.id
    ) <> 2
    THEN
        RAISE EXCEPTION 'Customer journals require exactly two lines.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM accounting_journalentryline
        WHERE journal_entry_id = journal.id
          AND account_id = debit_ledger_id
          AND debit = NEW.amount
          AND credit = 0
    )
    OR NOT EXISTS (
        SELECT 1
        FROM accounting_journalentryline
        WHERE journal_entry_id = journal.id
          AND account_id = credit_ledger_id
          AND debit = 0
          AND credit = NEW.amount
    )
    THEN
        RAISE EXCEPTION 'Customer journal entries do not match the operation.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.operation = 'withdrawal' THEN

        SELECT COALESCE(
            SUM(
                CASE
                    WHEN operation = 'deposit' THEN amount
                    WHEN operation = 'withdrawal' THEN -amount
                    ELSE 0
                END
            ),
            0
        )
        INTO available
        FROM customers_customertransaction
        WHERE customer_account_id = mapping.id;

        IF NEW.amount > available THEN
            RAISE EXCEPTION 'Insufficient customer deposit balance.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    IF NEW.operation = 'repayment' THEN

        SELECT *
        INTO original_loan
        FROM customers_customertransaction
        WHERE id = NEW.loan_id
        FOR UPDATE;

        IF NOT FOUND
            OR original_loan.operation <> 'loan'
            OR original_loan.customer_account_id
                IS DISTINCT FROM mapping.id
            OR original_loan.business_date > NEW.business_date
        THEN
            RAISE EXCEPTION 'Invalid original customer loan.'
                USING ERRCODE = '23514';
        END IF;

        SELECT COALESCE(SUM(amount), 0)
        INTO repaid
        FROM customers_customertransaction
        WHERE loan_id = original_loan.id
          AND operation = 'repayment';

        IF NEW.amount > original_loan.amount - repaid THEN
            RAISE EXCEPTION 'Repayment exceeds outstanding loan balance.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER customers_transaction_protection
BEFORE INSERT OR UPDATE OR DELETE
ON customers_customertransaction
FOR EACH ROW
EXECUTE FUNCTION customers_validate_transaction();


CREATE FUNCTION customers_journal_requires_link(p_journal bigint)
RETURNS boolean
LANGUAGE sql
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM accounting_journalentryline AS line
        JOIN customers_customeraccount AS mapping
          ON mapping.receivable_account_id = line.account_id
          OR mapping.payable_account_id = line.account_id
        WHERE line.journal_entry_id = p_journal
    );
$$;


CREATE OR REPLACE FUNCTION customers_protect_direct_posting()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF OLD.status = 'draft'
        AND NEW.status = 'posted'
        AND NEW.source_type <> 'treasury'
        AND customers_journal_requires_link(NEW.id)
    THEN

        RAISE EXCEPTION
            'Managed customer accounts require an authorized customer operation.'
            USING ERRCODE = '23514';

    END IF;

    IF OLD.status = 'posted'
        AND NEW.status = 'reversed'
        AND customers_journal_requires_link(OLD.id)
    THEN

        RAISE EXCEPTION
            'Customer journals cannot be reversed directly.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE FUNCTION customers_check_journal_link()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    linked_count bigint;
BEGIN

    IF NOT customers_journal_requires_link(NEW.id) THEN
        RETURN NULL;
    END IF;

    SELECT COUNT(*)
    INTO linked_count
    FROM customers_customertransaction AS customer_tx
    JOIN treasury_cashtransaction AS cash_tx
      ON cash_tx.id = customer_tx.cash_transaction_id
    WHERE cash_tx.journal_entry_id = NEW.id;

    IF linked_count <> 1 THEN
        RAISE EXCEPTION
            'Managed customer journal requires exactly one linked customer transaction.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NULL;

END;
$$;


CREATE CONSTRAINT TRIGGER customers_journal_consistency
AFTER INSERT OR UPDATE
ON accounting_journalentry
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
WHEN (NEW.status IN ('posted', 'reversed'))
EXECUTE FUNCTION customers_check_journal_link();


CREATE FUNCTION customers_protect_ledger_structure()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF EXISTS (
        SELECT 1
        FROM customers_customeraccount
        WHERE receivable_account_id = OLD.id
           OR payable_account_id = OLD.id
    )
    AND ROW(
        NEW.id,
        NEW.code,
        NEW.account_type,
        NEW.currency_id,
        NEW.parent_id,
        NEW.is_postable,
        NEW.is_system,
        NEW.is_active
    )
    IS DISTINCT FROM ROW(
        OLD.id,
        OLD.code,
        OLD.account_type,
        OLD.currency_id,
        OLD.parent_id,
        OLD.is_postable,
        OLD.is_system,
        OLD.is_active
    )
    THEN
        RAISE EXCEPTION
            'Dedicated customer ledger structure is immutable.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER customers_ledger_structure_protection
BEFORE UPDATE
ON accounting_account
FOR EACH ROW
EXECUTE FUNCTION customers_protect_ledger_structure();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS customers_ledger_structure_protection
ON accounting_account;

DROP FUNCTION IF EXISTS customers_protect_ledger_structure();

DROP TRIGGER IF EXISTS customers_journal_consistency
ON accounting_journalentry;

DROP FUNCTION IF EXISTS customers_check_journal_link();

CREATE OR REPLACE FUNCTION customers_protect_direct_posting()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF OLD.status = 'draft'
        AND NEW.status = 'posted'
        AND EXISTS (
            SELECT 1
            FROM accounting_journalentryline AS line
            JOIN customers_customeraccount AS mapping
              ON mapping.receivable_account_id = line.account_id
              OR mapping.payable_account_id = line.account_id
            WHERE line.journal_entry_id = NEW.id
        )
    THEN

        RAISE EXCEPTION
            'Managed customer accounts require an authorized customer operation.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;

DROP FUNCTION IF EXISTS customers_journal_requires_link(bigint);

DROP TRIGGER IF EXISTS customers_transaction_protection
ON customers_customertransaction;

DROP FUNCTION IF EXISTS customers_validate_transaction();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0004_customertransaction"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION customers_validate_transaction()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    mapping customers_customeraccount%ROWTYPE;
    movement treasury_cashtransaction%ROWTYPE;
    journal accounting_journalentry%ROWTYPE;
    original_loan customers_customertransaction%ROWTYPE;
    original_transaction customers_customertransaction%ROWTYPE;
    effective_operation text;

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

    effective_operation := NEW.operation;

    IF NEW.operation = 'reversal' THEN

        IF btrim(NEW.notes) = '' THEN
            RAISE EXCEPTION 'A reversal reason is required.'
                USING ERRCODE = '23514';
        END IF;

        SELECT *
        INTO original_transaction
        FROM customers_customertransaction
        WHERE id = NEW.reversal_of_id
        FOR UPDATE;

        IF NOT FOUND
            OR original_transaction.operation = 'reversal'
            OR original_transaction.customer_account_id
                IS DISTINCT FROM mapping.id
            OR original_transaction.amount
                IS DISTINCT FROM NEW.amount
            OR original_transaction.business_date > NEW.business_date
        THEN
            RAISE EXCEPTION 'Invalid original customer transaction.'
                USING ERRCODE = '23514';
        END IF;

        IF EXISTS (
            SELECT 1
            FROM customers_customertransaction
            WHERE reversal_of_id = original_transaction.id
        ) THEN
            RAISE EXCEPTION 'Customer transaction already reversed.'
                USING ERRCODE = '23514';
        END IF;

        IF original_transaction.operation = 'loan' THEN

            IF EXISTS (
                SELECT 1
                FROM customers_customertransaction AS repayment
                WHERE repayment.loan_id = original_transaction.id
                  AND repayment.operation = 'repayment'
                  AND NOT EXISTS (
                      SELECT 1
                      FROM customers_customertransaction AS reversal
                      WHERE reversal.reversal_of_id = repayment.id
                  )
            ) THEN
                RAISE EXCEPTION
                    'Reverse existing loan repayments before reversing loan issuance.'
                    USING ERRCODE = '23514';
            END IF;

        END IF;

        effective_operation := CASE
            WHEN original_transaction.operation = 'deposit'
                THEN 'withdrawal'
            WHEN original_transaction.operation = 'withdrawal'
                THEN 'deposit'
            WHEN original_transaction.operation = 'loan'
                THEN 'repayment'
            WHEN original_transaction.operation = 'repayment'
                THEN 'loan'
        END;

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

    IF effective_operation IN ('deposit', 'repayment') THEN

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

        IF effective_operation = 'deposit' THEN
            credit_ledger_id := mapping.payable_account_id;
        ELSE
            credit_ledger_id := mapping.receivable_account_id;
        END IF;

    ELSIF effective_operation IN ('withdrawal', 'loan') THEN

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

        IF effective_operation = 'withdrawal' THEN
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

    IF effective_operation = 'withdrawal' THEN

        SELECT COALESCE(
            SUM(
                CASE
                    WHEN tx.operation = 'deposit'
                        THEN tx.amount
                    WHEN tx.operation = 'withdrawal'
                        THEN -tx.amount
                    WHEN tx.operation = 'reversal'
                        AND original.operation = 'deposit'
                        THEN -tx.amount
                    WHEN tx.operation = 'reversal'
                        AND original.operation = 'withdrawal'
                        THEN tx.amount
                    ELSE 0
                END
            ),
            0
        )
        INTO available
        FROM customers_customertransaction AS tx
        LEFT JOIN customers_customertransaction AS original
          ON original.id = tx.reversal_of_id
        WHERE tx.customer_account_id = mapping.id;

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

        IF EXISTS (
            SELECT 1
            FROM customers_customertransaction
            WHERE reversal_of_id = original_loan.id
        ) THEN
            RAISE EXCEPTION 'The original loan has been reversed.'
                USING ERRCODE = '23514';
        END IF;

        SELECT COALESCE(SUM(repayment.amount), 0)
        INTO repaid
        FROM customers_customertransaction AS repayment
        WHERE repayment.loan_id = original_loan.id
          AND repayment.operation = 'repayment'
          AND NOT EXISTS (
              SELECT 1
              FROM customers_customertransaction AS reversal
              WHERE reversal.reversal_of_id = repayment.id
          );

        IF NEW.amount > original_loan.amount - repaid THEN
            RAISE EXCEPTION 'Repayment exceeds outstanding loan balance.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;

END;
$$;
"""


REVERSE_SQL = """
CREATE OR REPLACE FUNCTION customers_validate_transaction()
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
"""


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0006_remove_customertransaction_customer_tx_valid_operation_and_more"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

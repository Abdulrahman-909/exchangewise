from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION expenses_protect_category()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF TG_OP = 'DELETE' THEN

        RAISE EXCEPTION
            'Income and expense categories must not be deleted.'
            USING ERRCODE = '23514';

    END IF;

    IF TG_OP = 'UPDATE' THEN

        IF NEW.code IS DISTINCT FROM OLD.code
            OR NEW.kind IS DISTINCT FROM OLD.kind
            OR NEW.created_by_id IS DISTINCT FROM OLD.created_by_id
            OR NEW.created_at IS DISTINCT FROM OLD.created_at
        THEN

            RAISE EXCEPTION
                'Category identity and financial kind are immutable.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    IF TG_OP = 'INSERT' THEN

        IF NOT EXISTS (
            SELECT 1
            FROM accounts_user
            WHERE id = NEW.created_by_id
              AND is_active
              AND role IN ('owner', 'manager')
        ) THEN

            RAISE EXCEPTION
                'Category creation requires management permission.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    IF NEW.name_en !~ '[^[:space:]]' THEN

        RAISE EXCEPTION
            'Category name is required.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER expenses_category_protection
BEFORE INSERT OR UPDATE OR DELETE
ON expenses_incomeexpensecategory
FOR EACH ROW
EXECUTE FUNCTION expenses_protect_category();


CREATE OR REPLACE FUNCTION expenses_validate_transaction()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE

    category_record expenses_incomeexpensecategory%ROWTYPE;

    currency_record currencies_currency%ROWTYPE;

    original expenses_incomeexpensetransaction%ROWTYPE;

    cash_session treasury_cashsession%ROWTYPE;

    movement treasury_cashtransaction%ROWTYPE;

    journal accounting_journalentry%ROWTYPE;

    cash_mapping treasury_cashregisteraccount%ROWTYPE;

    effective_direction text;

    counterpart_code text;

    counterpart_group text;

    counterpart_type text;

    counterpart_id bigint;

    debit_ledger_id bigint;

    credit_ledger_id bigint;

BEGIN

    IF TG_OP <> 'INSERT' THEN

        RAISE EXCEPTION
            'Income and expense transactions are immutable.'
            USING ERRCODE = '23514';

    END IF;

    SELECT *
    INTO category_record
    FROM expenses_incomeexpensecategory
    WHERE id = NEW.category_id
    FOR UPDATE;

    IF NOT FOUND THEN

        RAISE EXCEPTION
            'Income or expense category does not exist.'
            USING ERRCODE = '23514';

    END IF;

    IF NEW.operation <> 'reversal'
        AND NOT category_record.is_active
    THEN

        RAISE EXCEPTION
            'An active income or expense category is required.'
            USING ERRCODE = '23514';

    END IF;

    SELECT *
    INTO currency_record
    FROM currencies_currency
    WHERE id = NEW.currency_id;

    IF NOT FOUND
        OR NOT currency_record.is_active
        OR NOT (
            NEW.amount > 0
            AND NEW.amount < 1000000000000000000
            AND NEW.amount = trunc(
                NEW.amount,
                currency_record.decimal_places::integer
            )
        )
    THEN

        RAISE EXCEPTION
            'Invalid transaction currency or monetary amount.'
            USING ERRCODE = '23514';

    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM accounts_user
        WHERE id = NEW.created_by_id
          AND is_active
          AND role IN ('owner', 'manager')
    ) THEN

        RAISE EXCEPTION
            'Financial operation requires management permission.'
            USING ERRCODE = '23514';

    END IF;

    SELECT *
    INTO cash_session
    FROM treasury_cashsession
    WHERE id = NEW.session_id
    FOR UPDATE;

    IF NOT FOUND
        OR cash_session.status <> 'open'
        OR cash_session.business_date
            IS DISTINCT FROM NEW.business_date
        OR NEW.business_date <>
            (statement_timestamp() AT TIME ZONE 'Asia/Kabul')::date
    THEN

        RAISE EXCEPTION
            'A current open cash session is required.'
            USING ERRCODE = '23514';

    END IF;

    IF NEW.operation = 'reversal' THEN

        IF NEW.notes !~ '[^[:space:]]' THEN

            RAISE EXCEPTION
                'A reversal reason is required.'
                USING ERRCODE = '23514';

        END IF;

        SELECT *
        INTO original
        FROM expenses_incomeexpensetransaction
        WHERE id = NEW.reversal_of_id
        FOR UPDATE;

        IF NOT FOUND
            OR original.operation NOT IN ('income', 'expense')
            OR original.category_id
                IS DISTINCT FROM NEW.category_id
            OR original.currency_id
                IS DISTINCT FROM NEW.currency_id
            OR original.amount
                IS DISTINCT FROM NEW.amount
            OR original.business_date > NEW.business_date
            OR original.operation <> category_record.kind
        THEN

            RAISE EXCEPTION
                'Invalid original income or expense transaction.'
                USING ERRCODE = '23514';

        END IF;

        IF EXISTS (
            SELECT 1
            FROM expenses_incomeexpensetransaction
            WHERE reversal_of_id = original.id
        ) THEN

            RAISE EXCEPTION
                'Transaction has already been reversed.'
                USING ERRCODE = '23514';

        END IF;

        effective_direction := CASE
            WHEN original.operation = 'income'
                THEN 'cash_out'
            ELSE 'cash_in'
        END;

    ELSE

        IF NEW.operation NOT IN ('income', 'expense')
            OR NEW.operation <> category_record.kind
        THEN

            RAISE EXCEPTION
                'Transaction operation must match category kind.'
                USING ERRCODE = '23514';

        END IF;

        effective_direction := CASE
            WHEN NEW.operation = 'income'
                THEN 'cash_in'
            ELSE 'cash_out'
        END;

    END IF;

    IF category_record.kind = 'income' THEN

        counterpart_group := '4300';

        counterpart_type := 'revenue';

    ELSE

        counterpart_group := '5100';

        counterpart_type := 'expense';

    END IF;

    counterpart_code :=
        counterpart_group || '-' || currency_record.code;

    SELECT account.id
    INTO counterpart_id
    FROM accounting_account AS account
    JOIN accounting_account AS parent
      ON parent.id = account.parent_id
    WHERE account.code = counterpart_code
      AND parent.code = counterpart_group
      AND account.account_type = counterpart_type
      AND account.currency_id = NEW.currency_id
      AND account.is_postable
      AND account.is_system
      AND account.is_active;

    IF NOT FOUND THEN

        RAISE EXCEPTION
            'Required income or expense ledger account does not exist.'
            USING ERRCODE = '23514';

    END IF;

    SELECT *
    INTO movement
    FROM treasury_cashtransaction
    WHERE id = NEW.cash_transaction_id;

    IF NOT FOUND
        OR movement.reference IS DISTINCT FROM NEW.reference
        OR movement.currency_id IS DISTINCT FROM NEW.currency_id
        OR movement.amount IS DISTINCT FROM NEW.amount
        OR movement.transaction_date
            IS DISTINCT FROM NEW.business_date
        OR movement.created_by_id
            IS DISTINCT FROM NEW.created_by_id
        OR movement.transaction_type <> effective_direction
    THEN

        RAISE EXCEPTION
            'Income or expense cash movement does not match.'
            USING ERRCODE = '23514';

    END IF;

    IF effective_direction = 'cash_in' THEN

        IF movement.destination_session_id
            IS DISTINCT FROM NEW.session_id
        THEN

            RAISE EXCEPTION
                'A matching cash-in session is required.'
                USING ERRCODE = '23514';

        END IF;

        SELECT *
        INTO cash_mapping
        FROM treasury_cashregisteraccount
        WHERE id = movement.destination_account_id;

        debit_ledger_id := cash_mapping.account_id;

        credit_ledger_id := counterpart_id;

    ELSE

        IF movement.source_session_id
            IS DISTINCT FROM NEW.session_id
        THEN

            RAISE EXCEPTION
                'A matching cash-out session is required.'
                USING ERRCODE = '23514';

        END IF;

        SELECT *
        INTO cash_mapping
        FROM treasury_cashregisteraccount
        WHERE id = movement.source_account_id;

        debit_ledger_id := counterpart_id;

        credit_ledger_id := cash_mapping.account_id;

    END IF;

    IF cash_mapping.id IS NULL
        OR NOT cash_mapping.is_active
        OR cash_mapping.currency_id IS DISTINCT FROM NEW.currency_id
        OR cash_mapping.register_id
            IS DISTINCT FROM cash_session.register_id
        OR cash_mapping.account_id = counterpart_id
    THEN

        RAISE EXCEPTION
            'Invalid cash register currency account.'
            USING ERRCODE = '23514';

    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM treasury_cashcount
        WHERE session_id = NEW.session_id
          AND register_account_id = cash_mapping.id
          AND count_type = 'opening'
    )
    OR EXISTS (
        SELECT 1
        FROM treasury_cashcount
        WHERE session_id = NEW.session_id
          AND register_account_id = cash_mapping.id
          AND count_type = 'closing'
    )
    THEN

        RAISE EXCEPTION
            'Opening count is required and closing must not have started.'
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
        OR journal.created_by_id
            IS DISTINCT FROM NEW.created_by_id
    THEN

        RAISE EXCEPTION
            'Invalid income or expense accounting journal.'
            USING ERRCODE = '23514';

    END IF;

    IF (
        SELECT COUNT(*)
        FROM accounting_journalentryline
        WHERE journal_entry_id = journal.id
    ) <> 2
    THEN

        RAISE EXCEPTION
            'Income and expense journals require exactly two lines.'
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

        RAISE EXCEPTION
            'Accounting journal does not match income or expense operation.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER expenses_transaction_protection
BEFORE INSERT OR UPDATE OR DELETE
ON expenses_incomeexpensetransaction
FOR EACH ROW
EXECUTE FUNCTION expenses_validate_transaction();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    expenses_transaction_protection
ON expenses_incomeexpensetransaction;

DROP FUNCTION IF EXISTS expenses_validate_transaction();

DROP TRIGGER IF EXISTS
    expenses_category_protection
ON expenses_incomeexpensecategory;

DROP FUNCTION IF EXISTS expenses_protect_category();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("expenses", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

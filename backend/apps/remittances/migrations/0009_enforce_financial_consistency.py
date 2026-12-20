from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION partners_protect_direct_posting()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
       AND NEW.source_type <> 'remittance'
    THEN
        IF EXISTS (
            SELECT 1
            FROM accounting_journalentryline line
            JOIN partners_partneraccount mapping
                ON mapping.receivable_account_id = line.account_id
                OR mapping.payable_account_id = line.account_id
            WHERE line.journal_entry_id = NEW.id
        ) THEN
            RAISE EXCEPTION
                'Managed partner accounts require an authorized partner operation.'
                USING ERRCODE = '23514';
        END IF;
    END IF;

    RETURN NEW;
END;
$$;


CREATE OR REPLACE FUNCTION remittances_protect_managed_accounts()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
       AND NEW.source_type NOT IN ('remittance', 'treasury')
    THEN
        IF EXISTS (
            SELECT 1
            FROM accounting_journalentryline line
            JOIN accounting_account account
                ON account.id = line.account_id
            WHERE line.journal_entry_id = NEW.id
              AND (
                  account.code LIKE '1500-%'
                  OR account.code = '1500'
                  OR account.code LIKE '2300-%'
                  OR account.code = '2300'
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


CREATE FUNCTION remittances_journal_requires_link(
    p_journal bigint
)
RETURNS boolean
LANGUAGE sql
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM accounting_journalentryline line
        JOIN accounting_account account
            ON account.id = line.account_id
        WHERE line.journal_entry_id = p_journal
          AND (
              account.code LIKE '1500-%'
              OR account.code LIKE '2300-%'
              OR account.code IN ('1500', '2300')
              OR EXISTS (
                  SELECT 1
                  FROM partners_partneraccount mapping
                  WHERE mapping.receivable_account_id = account.id
                     OR mapping.payable_account_id = account.id
              )
          )
    )
    OR EXISTS (
        SELECT 1
        FROM accounting_journalentry
        WHERE id = p_journal
          AND source_type = 'remittance'
          AND (
              source_reference LIKE '%:primary'
              OR source_reference LIKE '%:allocation'
          )
    )
    OR EXISTS (
        SELECT 1
        FROM remittances_remittancepayment
        WHERE journal_entry_id = p_journal
           OR allocation_journal_id = p_journal
    );
$$;


CREATE FUNCTION remittances_assert_journal_link(
    p_journal bigint
)
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
    journal accounting_journalentry%ROWTYPE;
    linked_count bigint;
BEGIN
    SELECT *
    INTO journal
    FROM accounting_journalentry
    WHERE id = p_journal;

    IF NOT FOUND THEN
        RETURN;
    END IF;

    IF journal.status NOT IN ('posted', 'reversed') THEN
        RETURN;
    END IF;

    IF NOT remittances_journal_requires_link(p_journal) THEN
        RETURN;
    END IF;

    IF journal.status <> 'posted' THEN
        RAISE EXCEPTION
            'Remittance journals cannot be reversed directly.'
            USING ERRCODE = '23514';
    END IF;

    SELECT COUNT(*)
    INTO linked_count
    FROM remittances_remittancepayment
    WHERE journal_entry_id = p_journal
       OR allocation_journal_id = p_journal;

    IF linked_count <> 1 THEN
        RAISE EXCEPTION
            'Managed remittance journal requires exactly one linked payment.'
            USING ERRCODE = '23514';
    END IF;
END;
$$;


CREATE FUNCTION remittances_check_journal_link()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM remittances_assert_journal_link(NEW.id);
    RETURN NULL;
END;
$$;


CREATE FUNCTION remittances_protect_journal_reversal()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.status = 'posted'
       AND NEW.status = 'reversed'
       AND remittances_journal_requires_link(OLD.id)
    THEN
        RAISE EXCEPTION
            'Remittance journals require a dedicated cancellation workflow.'
            USING ERRCODE = '23514';
    END IF;

    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
       AND NEW.reversal_of_id IS NOT NULL
       AND remittances_journal_requires_link(NEW.reversal_of_id)
    THEN
        RAISE EXCEPTION
            'Remittance journals cannot be reversed directly.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;
END;
$$;


CREATE TRIGGER remittances_journal_reversal_protection
BEFORE UPDATE
ON accounting_journalentry
FOR EACH ROW
EXECUTE FUNCTION remittances_protect_journal_reversal();


CREATE CONSTRAINT TRIGGER remittances_journal_consistency
AFTER INSERT OR UPDATE
ON accounting_journalentry
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
WHEN (NEW.status IN ('posted', 'reversed'))
EXECUTE FUNCTION remittances_check_journal_link();


CREATE FUNCTION remittances_assert_lifecycle(
    p_remittance bigint
)
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
    r remittances_remittance%ROWTYPE;
    registration_count bigint;
    payment_count bigint;
    event_count bigint;

    expected_operation text;
    expected_event text;

    final_payment remittances_remittancepayment%ROWTYPE;
    final_event remittances_remittanceevent%ROWTYPE;
BEGIN
    SELECT *
    INTO r
    FROM remittances_remittance
    WHERE id = p_remittance
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN;
    END IF;

    SELECT COUNT(*)
    INTO registration_count
    FROM remittances_remittancepayment
    WHERE remittance_id = r.id
      AND operation = 'registration';

    IF registration_count <> 1 THEN
        RAISE EXCEPTION
            'Remittance requires exactly one registration payment.'
            USING ERRCODE = '23514';
    END IF;

    SELECT COUNT(*)
    INTO payment_count
    FROM remittances_remittancepayment
    WHERE remittance_id = r.id
      AND operation <> 'registration';

    IF NOT EXISTS (
        SELECT 1
        FROM remittances_remittanceevent
        WHERE remittance_id = r.id
          AND event_type = 'created'
          AND previous_status = ''
          AND new_status = 'pending'
          AND performed_by_id = r.created_by_id
    ) THEN
        RAISE EXCEPTION
            'Remittance requires a valid creation event.'
            USING ERRCODE = '23514';
    END IF;

    SELECT COUNT(*)
    INTO event_count
    FROM remittances_remittanceevent
    WHERE remittance_id = r.id;

    IF r.status = 'pending' THEN

        IF payment_count <> 0 OR event_count <> 1 THEN
            RAISE EXCEPTION
                'Pending remittance has invalid financial history.'
                USING ERRCODE = '23514';
        END IF;

        RETURN;

    ELSIF r.status = 'paid' THEN

        IF r.direction = 'incoming' THEN
            expected_operation := 'payout';
            expected_event := 'paid';
        ELSE
            expected_operation := NULL;
            expected_event := 'confirmed';
        END IF;

    ELSIF r.status = 'cancelled' THEN

        IF r.direction = 'outgoing' THEN
            expected_operation := 'refund';
            expected_event := 'refunded';
        ELSE
            expected_operation := 'cancellation';
            expected_event := 'cancelled';
        END IF;

    ELSE
        RAISE EXCEPTION
            'Invalid remittance lifecycle status.'
            USING ERRCODE = '23514';
    END IF;

    IF expected_operation IS NULL THEN

        IF payment_count <> 0 THEN
            RAISE EXCEPTION
                'Outgoing confirmation cannot create another payment.'
                USING ERRCODE = '23514';
        END IF;

    ELSE

        IF payment_count <> 1 THEN
            RAISE EXCEPTION
                'Finalized remittance requires exactly one final payment.'
                USING ERRCODE = '23514';
        END IF;

        SELECT *
        INTO final_payment
        FROM remittances_remittancepayment
        WHERE remittance_id = r.id
          AND operation = expected_operation;

        IF NOT FOUND THEN
            RAISE EXCEPTION
                'Remittance final payment operation mismatch.'
                USING ERRCODE = '23514';
        END IF;
    END IF;

    IF event_count <> 2 THEN
        RAISE EXCEPTION
            'Finalized remittance requires one terminal event.'
            USING ERRCODE = '23514';
    END IF;

    SELECT *
    INTO final_event
    FROM remittances_remittanceevent
    WHERE remittance_id = r.id
      AND event_type = expected_event
      AND previous_status = 'pending'
      AND new_status = r.status;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Remittance terminal event mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF expected_operation IS NOT NULL
       AND final_event.performed_by_id
           IS DISTINCT FROM final_payment.created_by_id
    THEN
        RAISE EXCEPTION
            'Remittance payment and event operators must match.'
            USING ERRCODE = '23514';
    END IF;

    IF r.status = 'cancelled'
       AND btrim(final_event.description) = ''
    THEN
        RAISE EXCEPTION
            'Cancellation requires an audit reason.'
            USING ERRCODE = '23514';
    END IF;
END;
$$;


CREATE FUNCTION remittances_check_lifecycle()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_TABLE_NAME = 'remittances_remittance' THEN
        PERFORM remittances_assert_lifecycle(NEW.id);
    ELSE
        PERFORM remittances_assert_lifecycle(NEW.remittance_id);
    END IF;

    RETURN NULL;
END;
$$;


CREATE FUNCTION remittances_validate_event_insert()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM id
    FROM remittances_remittance
    WHERE id = NEW.remittance_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Remittance does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.event_type IN ('cancelled', 'refunded') THEN

        IF NOT EXISTS (
            SELECT 1
            FROM accounts_user
            WHERE id = NEW.performed_by_id
              AND is_active
              AND role IN ('owner', 'manager')
        ) THEN
            RAISE EXCEPTION
                'Remittance cancellation requires management permission.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;
END;
$$;


CREATE TRIGGER remittances_event_validation
BEFORE INSERT
ON remittances_remittanceevent
FOR EACH ROW
EXECUTE FUNCTION remittances_validate_event_insert();


CREATE CONSTRAINT TRIGGER remittances_record_consistency
AFTER INSERT OR UPDATE
ON remittances_remittance
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION remittances_check_lifecycle();


CREATE CONSTRAINT TRIGGER remittances_payment_consistency
AFTER INSERT
ON remittances_remittancepayment
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION remittances_check_lifecycle();


CREATE CONSTRAINT TRIGGER remittances_event_consistency
AFTER INSERT
ON remittances_remittanceevent
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION remittances_check_lifecycle();


DO $$
DECLARE
    record_id bigint;
BEGIN
    FOR record_id IN
        SELECT id
        FROM accounting_journalentry
        WHERE status IN ('posted', 'reversed')
          AND remittances_journal_requires_link(id)
    LOOP
        PERFORM remittances_assert_journal_link(record_id);
    END LOOP;

    FOR record_id IN
        SELECT id
        FROM remittances_remittance
    LOOP
        PERFORM remittances_assert_lifecycle(record_id);
    END LOOP;
END;
$$;
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS remittances_event_consistency
ON remittances_remittanceevent;

DROP TRIGGER IF EXISTS remittances_payment_consistency
ON remittances_remittancepayment;

DROP TRIGGER IF EXISTS remittances_record_consistency
ON remittances_remittance;

DROP TRIGGER IF EXISTS remittances_event_validation
ON remittances_remittanceevent;

DROP FUNCTION IF EXISTS remittances_validate_event_insert();
DROP FUNCTION IF EXISTS remittances_check_lifecycle();
DROP FUNCTION IF EXISTS remittances_assert_lifecycle(bigint);

DROP TRIGGER IF EXISTS remittances_journal_consistency
ON accounting_journalentry;

DROP TRIGGER IF EXISTS remittances_journal_reversal_protection
ON accounting_journalentry;

DROP FUNCTION IF EXISTS remittances_protect_journal_reversal();
DROP FUNCTION IF EXISTS remittances_check_journal_link();
DROP FUNCTION IF EXISTS remittances_assert_journal_link(bigint);
DROP FUNCTION IF EXISTS remittances_journal_requires_link(bigint);


CREATE OR REPLACE FUNCTION partners_protect_direct_posting()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.status = 'draft'
       AND NEW.status = 'posted'
    THEN
        IF EXISTS (
            SELECT 1
            FROM accounting_journalentryline line
            JOIN partners_partneraccount mapping
                ON mapping.receivable_account_id = line.account_id
                OR mapping.payable_account_id = line.account_id
            WHERE line.journal_entry_id = NEW.id
        ) THEN
            RAISE EXCEPTION
                'Managed partner accounts require an authorized partner operation.'
                USING ERRCODE = '23514';
        END IF;
    END IF;

    RETURN NEW;
END;
$$;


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
            FROM accounting_journalentryline line
            JOIN accounting_account account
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
"""


class Migration(migrations.Migration):

    dependencies = [
        ("remittances", "0008_validate_payment_journals"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

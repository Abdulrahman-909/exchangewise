from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION remittances_validate_payment()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    remit record;
    expected_amount numeric;
    requires_cash boolean;
    requires_allocation boolean;
BEGIN

    SELECT *
    INTO remit
    FROM remittances_remittance
    WHERE id = NEW.remittance_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Remittance does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF remit.status <> 'pending' THEN
        RAISE EXCEPTION 'Remittance is not pending.'
            USING ERRCODE = '23514';
    END IF;

    requires_cash := FALSE;
    requires_allocation := FALSE;

    IF NEW.operation = 'registration' THEN

        IF remit.direction = 'outgoing' THEN

            expected_amount := remit.customer_amount;
            requires_cash := TRUE;
            requires_allocation := TRUE;

        ELSE

            expected_amount :=
                remit.payout_amount
                + remit.receiver_commission;

        END IF;

        IF NEW.business_date <> remit.business_date THEN
            RAISE EXCEPTION 'Registration date mismatch.'
                USING ERRCODE = '23514';
        END IF;

        IF NEW.created_by_id <> remit.created_by_id THEN
            RAISE EXCEPTION 'Registration creator mismatch.'
                USING ERRCODE = '23514';
        END IF;

    ELSIF NEW.operation = 'payout'
          AND remit.direction = 'incoming'
    THEN

        expected_amount := remit.payout_amount;
        requires_cash := TRUE;

    ELSIF NEW.operation = 'refund'
          AND remit.direction = 'outgoing'
    THEN

        expected_amount := remit.customer_amount;
        requires_cash := TRUE;
        requires_allocation := TRUE;

    ELSIF NEW.operation = 'cancellation'
          AND remit.direction = 'incoming'
    THEN

        expected_amount :=
            remit.payout_amount
            + remit.receiver_commission;

    ELSE

        RAISE EXCEPTION 'Invalid remittance payment operation.'
            USING ERRCODE = '23514';

    END IF;

    IF NEW.amount IS DISTINCT FROM expected_amount THEN
        RAISE EXCEPTION 'Remittance payment amount mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.business_date < remit.business_date THEN
        RAISE EXCEPTION 'Invalid remittance payment date.'
            USING ERRCODE = '23514';
    END IF;

    IF requires_cash IS DISTINCT FROM
        (NEW.cash_transaction_id IS NOT NULL)
    THEN
        RAISE EXCEPTION 'Invalid remittance cash movement reference.'
            USING ERRCODE = '23514';
    END IF;

    IF requires_cash IS DISTINCT FROM
        (NEW.session_id IS NOT NULL)
    THEN
        RAISE EXCEPTION 'Invalid remittance cash session reference.'
            USING ERRCODE = '23514';
    END IF;

    IF requires_allocation IS DISTINCT FROM
        (NEW.allocation_journal_id IS NOT NULL)
    THEN
        RAISE EXCEPTION 'Invalid allocation journal reference.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.allocation_journal_id = NEW.journal_entry_id THEN
        RAISE EXCEPTION 'Remittance journals must be distinct.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.operation <> 'registration' THEN

        IF NOT EXISTS (
            SELECT 1
            FROM remittances_remittancepayment
            WHERE remittance_id = remit.id
              AND operation = 'registration'
        ) THEN
            RAISE EXCEPTION 'Remittance registration payment is required.'
                USING ERRCODE = '23514';
        END IF;

        IF EXISTS (
            SELECT 1
            FROM remittances_remittancepayment
            WHERE remittance_id = remit.id
              AND operation IN (
                  'payout',
                  'refund',
                  'cancellation'
              )
        ) THEN
            RAISE EXCEPTION 'Remittance already financially finalized.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER remittances_payment_validation
BEFORE INSERT
ON remittances_remittancepayment
FOR EACH ROW
EXECUTE FUNCTION remittances_validate_payment();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    remittances_payment_validation
ON remittances_remittancepayment;

DROP FUNCTION IF EXISTS
    remittances_validate_payment();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("remittances", "0006_validate_registration"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

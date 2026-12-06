from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION treasury_validate_session_discrepancy()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    actual_discrepancy BOOLEAN;
    closing_user RECORD;

BEGIN

    IF OLD.status <> 'open'
        OR NEW.status <> 'closed'
    THEN
        RETURN NEW;
    END IF;

    SELECT EXISTS (
        SELECT 1
        FROM treasury_cashcount
        WHERE session_id = NEW.id
          AND counted_amount <> expected_amount
    )
    INTO actual_discrepancy;

    IF NEW.has_discrepancy
        IS DISTINCT FROM actual_discrepancy
    THEN

        RAISE EXCEPTION
            'Session discrepancy metadata does not match cash counts.'
            USING ERRCODE = '23514';

    END IF;

    SELECT id, role, is_active
    INTO closing_user
    FROM accounts_user
    WHERE id = NEW.closed_by_id
    FOR SHARE;

    IF NOT FOUND THEN

        RAISE EXCEPTION
            'A valid closing user is required.'
            USING ERRCODE = '23514';

    END IF;

    IF closing_user.is_active IS NOT TRUE
        OR closing_user.role NOT IN (
            'owner', 'manager', 'cashier'
        )
    THEN

        RAISE EXCEPTION
            'The user is not permitted to close cash sessions.'
            USING ERRCODE = '23514';

    END IF;

    IF actual_discrepancy THEN

        IF closing_user.role NOT IN ('owner', 'manager')
        THEN

            RAISE EXCEPTION
                'Closing a session with cash discrepancies requires management approval.'
                USING ERRCODE = '23514';

        END IF;

        IF NEW.discrepancy_reason IS NULL
            OR NEW.discrepancy_reason !~ '[^[:space:]]'
            OR char_length(NEW.discrepancy_reason) > 1000
        THEN

            RAISE EXCEPTION
                'A valid discrepancy reason is required.'
                USING ERRCODE = '23514';

        END IF;

        IF NEW.discrepancy_approved_by_id
            IS DISTINCT FROM NEW.closed_by_id
            OR NEW.discrepancy_approved_at IS NULL
        THEN

            RAISE EXCEPTION
                'Valid discrepancy approval metadata is required.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_zzzzz_session_discrepancy
BEFORE UPDATE
ON treasury_cashsession
FOR EACH ROW
EXECUTE FUNCTION treasury_validate_session_discrepancy();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_zzzzz_session_discrepancy
ON treasury_cashsession;

DROP FUNCTION IF EXISTS
    treasury_validate_session_discrepancy();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0020_protect_session_ledger"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION treasury_protect_historical_recovery()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    linked_session RECORD;
BEGIN
    IF TG_OP <> 'INSERT' THEN
        RAISE EXCEPTION
            'Historical recovery records are immutable.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.reason IS NULL
        OR NEW.reason !~ '[^[:space:]]'
        OR char_length(NEW.reason) > 1000
    THEN
        RAISE EXCEPTION
            'A valid recovery reason is required.'
            USING ERRCODE = '23514';
    END IF;

    PERFORM id
    FROM accounts_user
    WHERE id = NEW.recovered_by_id
      AND is_active = TRUE
      AND role IN ('owner', 'manager')
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'Historical recovery requires an active manager or owner.'
            USING ERRCODE = '23514';
    END IF;

    SELECT status, business_date
    INTO linked_session
    FROM treasury_cashsession
    WHERE id = NEW.session_id
    FOR UPDATE;

    IF NOT FOUND OR linked_session.status <> 'open'
        OR linked_session.business_date >=
            (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date
    THEN
        RAISE EXCEPTION
            'Recovery requires a historical open cash session.'
            USING ERRCODE = '23514';
    END IF;

    NEW.created_at := clock_timestamp();

    RETURN NEW;
END;
$$;

CREATE TRIGGER treasury_historical_recovery_protection
BEFORE INSERT OR UPDATE OR DELETE
ON treasury_historicalsessionrecovery
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_historical_recovery();


CREATE OR REPLACE FUNCTION treasury_validate_session_business_date()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_business_date date;
BEGIN
    current_business_date :=
        (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date;

    IF TG_OP = 'INSERT' THEN

        IF NEW.business_date IS DISTINCT FROM current_business_date THEN
            RAISE EXCEPTION
                'Cash sessions can only be opened for the current business date.'
                USING ERRCODE = '23514';
        END IF;

    ELSIF OLD.status = 'open'
        AND NEW.status = 'closed'
        AND NEW.business_date IS DISTINCT FROM current_business_date
    THEN

        IF NEW.business_date >= current_business_date
            OR NOT EXISTS (
                SELECT 1
                FROM treasury_historicalsessionrecovery AS recovery
                WHERE recovery.session_id = NEW.id
                  AND recovery.recovered_by_id = NEW.closed_by_id
                  AND NEW.closed_at >= recovery.created_at
                  AND NEW.closed_at <= clock_timestamp() + interval '5 seconds'
            )
        THEN
            RAISE EXCEPTION
                'Historical cash sessions require the management recovery workflow.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;
END;
$$;


CREATE OR REPLACE FUNCTION treasury_validate_count_business_date()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    session_business_date date;
    current_business_date date;
BEGIN
    current_business_date :=
        (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date;

    SELECT business_date
    INTO session_business_date
    FROM treasury_cashsession
    WHERE id = NEW.session_id;

    IF session_business_date IS DISTINCT FROM current_business_date THEN

        IF session_business_date IS NULL
            OR session_business_date >= current_business_date
            OR NEW.notes IS NULL
            OR NEW.notes NOT LIKE 'Historical recovery:%'
            OR NOT EXISTS (
                SELECT 1
                FROM treasury_historicalsessionrecovery AS recovery
                WHERE recovery.session_id = NEW.session_id
                  AND recovery.recovered_by_id = NEW.counted_by_id
                  AND NEW.counted_at >= recovery.created_at
                  AND NEW.counted_at <= clock_timestamp() + interval '5 seconds'
            )
        THEN
            RAISE EXCEPTION
                'Cash counts require the current business date.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;
END;
$$;


CREATE FUNCTION treasury_require_recovery_completion()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM treasury_cashsession
        WHERE id = NEW.session_id
          AND status = 'closed'
          AND closed_by_id = NEW.recovered_by_id
          AND closed_at >= NEW.created_at
    ) THEN
        RAISE EXCEPTION
            'Historical recovery must close the session atomically.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;
END;
$$;

CREATE CONSTRAINT TRIGGER treasury_historical_recovery_completion
AFTER INSERT ON treasury_historicalsessionrecovery
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION treasury_require_recovery_completion();
"""


REVERSE_SQL = """

DROP TRIGGER treasury_historical_recovery_completion
ON treasury_historicalsessionrecovery;

DROP FUNCTION treasury_require_recovery_completion();

DROP TRIGGER treasury_historical_recovery_protection
ON treasury_historicalsessionrecovery;

DROP FUNCTION treasury_protect_historical_recovery();

CREATE OR REPLACE FUNCTION treasury_validate_session_business_date()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    current_business_date date;
BEGIN

    current_business_date :=
        (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date;

    IF TG_OP = 'INSERT' THEN

        IF NEW.business_date IS DISTINCT FROM current_business_date THEN

            RAISE EXCEPTION
                'Cash sessions can only be opened for the current business date.'
                USING ERRCODE = '23514';

        END IF;

    ELSIF TG_OP = 'UPDATE' THEN

        IF OLD.status = 'open'
            AND NEW.status = 'closed'
            AND NEW.business_date IS DISTINCT FROM current_business_date
        THEN

            RAISE EXCEPTION
                'Historical cash sessions require the management recovery workflow.'
                USING ERRCODE = '23514';

        END IF;

    END IF;

    RETURN NEW;

END;
$$;

CREATE OR REPLACE FUNCTION treasury_validate_count_business_date()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    session_business_date date;
BEGIN

    SELECT business_date
    INTO session_business_date
    FROM treasury_cashsession
    WHERE id = NEW.session_id;

    IF session_business_date IS DISTINCT FROM
        (clock_timestamp() AT TIME ZONE 'Asia/Kabul')::date
    THEN

        RAISE EXCEPTION
            'Cash counts require the current business date.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0022_historical_session_recovery"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

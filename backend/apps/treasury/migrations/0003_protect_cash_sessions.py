from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION treasury_protect_cash_session()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    linked_register RECORD;
BEGIN

    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION
            'Cash sessions cannot be deleted.'
            USING ERRCODE = '23514';
    END IF;

    IF TG_OP = 'INSERT' THEN

        IF NEW.status <> 'open' THEN
            RAISE EXCEPTION
                'New cash sessions must be open.'
                USING ERRCODE = '23514';
        END IF;

        IF NEW.business_date >
            (CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Kabul')::date
        THEN
            RAISE EXCEPTION
                'Cash session date cannot be in the future.'
                USING ERRCODE = '23514';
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

        IF NOT linked_register.is_active THEN
            RAISE EXCEPTION
                'Cannot open an inactive cash register.'
                USING ERRCODE = '23514';
        END IF;

        RETURN NEW;

    END IF;

    IF OLD.status = 'closed' THEN

        IF NEW IS DISTINCT FROM OLD THEN
            RAISE EXCEPTION
                'Closed cash sessions are immutable.'
                USING ERRCODE = '23514';
        END IF;

        RETURN NEW;

    END IF;

    IF NEW.id IS DISTINCT FROM OLD.id
        OR NEW.register_id IS DISTINCT FROM OLD.register_id
        OR NEW.business_date IS DISTINCT FROM OLD.business_date
        OR NEW.opened_by_id IS DISTINCT FROM OLD.opened_by_id
        OR NEW.opened_at IS DISTINCT FROM OLD.opened_at
    THEN
        RAISE EXCEPTION
            'Cash session identity is immutable.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.status NOT IN ('open', 'closed') THEN
        RAISE EXCEPTION
            'Invalid cash session status.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.status = 'closed' THEN

        IF NEW.closed_by_id IS NULL
            OR NEW.closed_at IS NULL
        THEN
            RAISE EXCEPTION
                'Closing metadata is required.'
                USING ERRCODE = '23514';
        END IF;

        IF NEW.closed_at < NEW.opened_at THEN
            RAISE EXCEPTION
                'Closing time cannot precede opening time.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_cash_session_protection
BEFORE INSERT OR UPDATE OR DELETE
ON treasury_cashsession
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_cash_session();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_cash_session_protection
ON treasury_cashsession;

DROP FUNCTION IF EXISTS
    treasury_protect_cash_session();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0002_protect_register_accounts"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

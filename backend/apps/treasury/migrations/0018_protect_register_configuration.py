from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION treasury_lock_session_register()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    PERFORM id
    FROM treasury_cashregister
    WHERE id = NEW.register_id
    FOR UPDATE;

    RETURN NEW;

END;
$$;


CREATE FUNCTION treasury_protect_mapping_configuration()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF TG_OP = 'UPDATE' THEN

        IF NEW.register_id IS DISTINCT FROM OLD.register_id
            OR NEW.currency_id IS DISTINCT FROM OLD.currency_id
            OR NEW.account_id IS DISTINCT FROM OLD.account_id
            OR NEW.id IS DISTINCT FROM OLD.id
            OR NEW.created_at IS DISTINCT FROM OLD.created_at
        THEN
            RETURN NEW;
        END IF;

        IF NEW.is_active IS NOT DISTINCT FROM OLD.is_active THEN
            RETURN NEW;
        END IF;

    END IF;

    PERFORM id
    FROM treasury_cashregister
    WHERE id = NEW.register_id
    FOR UPDATE;

    IF EXISTS (
        SELECT 1
        FROM treasury_cashsession
        WHERE register_id = NEW.register_id
          AND status = 'open'
    ) THEN

        RAISE EXCEPTION
            'Register currency configuration cannot change during an open session.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_00_lock_session_register
BEFORE INSERT
ON treasury_cashsession
FOR EACH ROW
EXECUTE FUNCTION treasury_lock_session_register();


CREATE TRIGGER treasury_00_mapping_configuration
BEFORE INSERT OR UPDATE
ON treasury_cashregisteraccount
FOR EACH ROW
EXECUTE FUNCTION treasury_protect_mapping_configuration();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_00_mapping_configuration
ON treasury_cashregisteraccount;

DROP TRIGGER IF EXISTS
    treasury_00_lock_session_register
ON treasury_cashsession;

DROP FUNCTION IF EXISTS
    treasury_protect_mapping_configuration();

DROP FUNCTION IF EXISTS
    treasury_lock_session_register();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0017_protect_business_dates"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

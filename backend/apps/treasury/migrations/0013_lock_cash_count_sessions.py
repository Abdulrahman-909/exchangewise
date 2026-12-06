from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION treasury_lock_cash_count_session()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    PERFORM id
    FROM treasury_cashsession
    WHERE id = NEW.session_id
    FOR UPDATE;

    RETURN NEW;

END;
$$;


CREATE TRIGGER treasury_00_lock_cash_count_session
BEFORE INSERT
ON treasury_cashcount
FOR EACH ROW
EXECUTE FUNCTION treasury_lock_cash_count_session();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    treasury_00_lock_cash_count_session
ON treasury_cashcount;

DROP FUNCTION IF EXISTS
    treasury_lock_cash_count_session();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0012_add_session_discrepancy_approval"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

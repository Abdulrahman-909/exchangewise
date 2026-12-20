from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION remittances_protect_record()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF TG_OP = 'DELETE' THEN

        RAISE EXCEPTION
            'Remittance records cannot be deleted.'
            USING ERRCODE = '23514';

    END IF;

    IF TG_OP = 'INSERT' THEN

        IF NEW.status <> 'pending' THEN

            RAISE EXCEPTION
                'New remittances must have pending status.'
                USING ERRCODE = '23514';

        END IF;

        RETURN NEW;

    END IF;

    IF (
        to_jsonb(NEW) - ARRAY['status', 'updated_at']
    ) IS DISTINCT FROM (
        to_jsonb(OLD) - ARRAY['status', 'updated_at']
    ) THEN

        RAISE EXCEPTION
            'Remittance information cannot be modified.'
            USING ERRCODE = '23514';

    END IF;

    IF OLD.status <> 'pending'
       OR NEW.status NOT IN ('paid', 'cancelled')
    THEN

        RAISE EXCEPTION
            'Invalid remittance status transition.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER remittances_record_protection
BEFORE INSERT OR UPDATE OR DELETE
ON remittances_remittance
FOR EACH ROW
EXECUTE FUNCTION remittances_protect_record();


CREATE OR REPLACE FUNCTION remittances_protect_history()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    RAISE EXCEPTION
        'Remittance financial history is immutable.'
        USING ERRCODE = '23514';

END;
$$;


CREATE TRIGGER remittances_payment_protection
BEFORE UPDATE OR DELETE
ON remittances_remittancepayment
FOR EACH ROW
EXECUTE FUNCTION remittances_protect_history();


CREATE TRIGGER remittances_event_protection
BEFORE UPDATE OR DELETE
ON remittances_remittanceevent
FOR EACH ROW
EXECUTE FUNCTION remittances_protect_history();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    remittances_event_protection
ON remittances_remittanceevent;

DROP TRIGGER IF EXISTS
    remittances_payment_protection
ON remittances_remittancepayment;

DROP FUNCTION IF EXISTS
    remittances_protect_history();

DROP TRIGGER IF EXISTS
    remittances_record_protection
ON remittances_remittance;

DROP FUNCTION IF EXISTS
    remittances_protect_record();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("remittances", "0004_protect_managed_accounts"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

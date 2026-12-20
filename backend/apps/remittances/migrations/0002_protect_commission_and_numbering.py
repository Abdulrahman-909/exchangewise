from django.db import migrations


FORWARD_SQL = """
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE remittances_commissionrule
ADD CONSTRAINT remittance_no_overlapping_rules
EXCLUDE USING gist (
    currency_id WITH =,
    direction WITH =,
    numrange(
        minimum_amount,
        maximum_amount,
        '[)'
    ) WITH &&
)
WHERE (is_active);


CREATE OR REPLACE FUNCTION remittances_validate_commission_rule()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    currency_record record;
BEGIN

    SELECT decimal_places, is_active
    INTO currency_record
    FROM currencies_currency
    WHERE id = NEW.currency_id
    FOR SHARE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Currency does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.is_active AND NOT currency_record.is_active THEN
        RAISE EXCEPTION 'An active currency is required.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.minimum_amount <> round(
        NEW.minimum_amount,
        currency_record.decimal_places
    )
    OR NEW.commission_amount <> round(
        NEW.commission_amount,
        currency_record.decimal_places
    )
    OR (
        NEW.maximum_amount IS NOT NULL
        AND NEW.maximum_amount <> round(
            NEW.maximum_amount,
            currency_record.decimal_places
        )
    )
    THEN
        RAISE EXCEPTION 'Invalid commission currency precision.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER remittances_commission_rule_validation
BEFORE INSERT OR UPDATE
ON remittances_commissionrule
FOR EACH ROW
EXECUTE FUNCTION remittances_validate_commission_rule();


CREATE OR REPLACE FUNCTION remittances_protect_sequence()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN

    IF TG_OP = 'DELETE' THEN

        RAISE EXCEPTION 'Remittance sequences cannot be deleted.'
            USING ERRCODE = '23514';

    END IF;

    IF TG_OP = 'INSERT' THEN

        IF NEW.last_number <> 0 THEN

            RAISE EXCEPTION 'New sequences must start at zero.'
                USING ERRCODE = '23514';

        END IF;

        RETURN NEW;

    END IF;

    IF ROW(
        NEW.id,
        NEW.partner_id,
        NEW.direction
    ) IS DISTINCT FROM ROW(
        OLD.id,
        OLD.partner_id,
        OLD.direction
    )
    THEN

        RAISE EXCEPTION 'Sequence identity cannot be modified.'
            USING ERRCODE = '23514';

    END IF;

    IF NEW.last_number::numeric <>
        OLD.last_number::numeric + 1
    THEN

        RAISE EXCEPTION 'Invalid remittance sequence increment.'
            USING ERRCODE = '23514';

    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER remittances_sequence_protection
BEFORE INSERT OR UPDATE OR DELETE
ON remittances_remittancesequence
FOR EACH ROW
EXECUTE FUNCTION remittances_protect_sequence();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    remittances_sequence_protection
ON remittances_remittancesequence;

DROP FUNCTION IF EXISTS
    remittances_protect_sequence();

DROP TRIGGER IF EXISTS
    remittances_commission_rule_validation
ON remittances_commissionrule;

DROP FUNCTION IF EXISTS
    remittances_validate_commission_rule();

ALTER TABLE remittances_commissionrule
DROP CONSTRAINT IF EXISTS
    remittance_no_overlapping_rules;
"""


class Migration(migrations.Migration):

    dependencies = [
        ("remittances", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from django.db import migrations


FORWARD_SQL = """
CREATE OR REPLACE FUNCTION remittances_validate_registration()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    mapping record;
    currency_record record;
    rule_record record;
    allocated_number bigint;
    expected_receiver numeric;
BEGIN

    SELECT
        pa.partner_id,
        pa.currency_id,
        pa.is_active,
        p.is_active AS partner_active
    INTO mapping
    FROM partners_partneraccount pa
    JOIN partners_partner p
        ON p.id = pa.partner_id
    WHERE pa.id = NEW.partner_account_id
    FOR SHARE OF pa, p;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Partner account does not exist.'
            USING ERRCODE = '23514';
    END IF;

    IF mapping.partner_id IS DISTINCT FROM NEW.partner_id
       OR mapping.currency_id IS DISTINCT FROM NEW.currency_id
    THEN
        RAISE EXCEPTION 'Remittance partner account mismatch.'
            USING ERRCODE = '23514';
    END IF;

    IF NOT mapping.is_active
       OR NOT mapping.partner_active
    THEN
        RAISE EXCEPTION 'An active partner account is required.'
            USING ERRCODE = '23514';
    END IF;

    SELECT decimal_places, is_active
    INTO currency_record
    FROM currencies_currency
    WHERE id = NEW.currency_id
    FOR SHARE;

    IF NOT FOUND OR NOT currency_record.is_active THEN
        RAISE EXCEPTION 'An active currency is required.'
            USING ERRCODE = '23514';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM unnest(ARRAY[
            NEW.amount,
            NEW.standard_commission,
            NEW.sender_commission,
            NEW.receiver_commission,
            NEW.commission_discount,
            NEW.total_commission,
            NEW.customer_amount,
            NEW.payout_amount
        ]) AS money(value)
        WHERE money.value <>
            round(
                money.value,
                currency_record.decimal_places
            )
    ) THEN
        RAISE EXCEPTION 'Invalid remittance currency precision.'
            USING ERRCODE = '23514';
    END IF;

    expected_receiver := round(
        NEW.standard_commission / 2,
        currency_record.decimal_places
    );

    IF NEW.receiver_commission <> expected_receiver
       OR NEW.sender_commission <>
          (
              NEW.standard_commission
              - expected_receiver
              - NEW.commission_discount
          )
    THEN
        RAISE EXCEPTION 'Invalid remittance commission distribution.'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.commission_mode = 'automatic' THEN

        SELECT *
        INTO rule_record
        FROM remittances_commissionrule
        WHERE id = NEW.commission_rule_id
        FOR SHARE;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'Commission rule does not exist.'
                USING ERRCODE = '23514';
        END IF;

        IF NOT rule_record.is_active
           OR rule_record.currency_id <> NEW.currency_id
           OR rule_record.direction <> NEW.direction
           OR NEW.amount < rule_record.minimum_amount
           OR (
               rule_record.maximum_amount IS NOT NULL
               AND NEW.amount >= rule_record.maximum_amount
           )
           OR NEW.standard_commission <>
              rule_record.commission_amount
        THEN
            RAISE EXCEPTION 'Remittance commission rule mismatch.'
                USING ERRCODE = '23514';
        END IF;

    END IF;

    IF btrim(NEW.sender_name) = ''
       OR btrim(NEW.receiver_name) = ''
    THEN
        RAISE EXCEPTION 'Sender and receiver names are required.'
            USING ERRCODE = '23514';
    END IF;

    SELECT last_number
    INTO allocated_number
    FROM remittances_remittancesequence
    WHERE partner_id = NEW.partner_id
      AND direction = NEW.direction
    FOR UPDATE;

    IF NOT FOUND
       OR allocated_number IS DISTINCT FROM NEW.number
    THEN
        RAISE EXCEPTION 'Invalid allocated remittance number.'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;

END;
$$;


CREATE TRIGGER remittances_registration_validation
BEFORE INSERT
ON remittances_remittance
FOR EACH ROW
EXECUTE FUNCTION remittances_validate_registration();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS
    remittances_registration_validation
ON remittances_remittance;

DROP FUNCTION IF EXISTS
    remittances_validate_registration();
"""


class Migration(migrations.Migration):

    dependencies = [
        ("remittances", "0005_protect_remittance_records"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

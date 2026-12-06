from django.db import migrations


def install_protection(apps, schema_editor):

    Mapping = apps.get_model("treasury", "CashRegisterAccount")

    account_table = schema_editor.quote_name(
        Mapping._meta.get_field("account")
        .remote_field.model._meta.db_table
    )

    currency_table = schema_editor.quote_name(
        Mapping._meta.get_field("currency")
        .remote_field.model._meta.db_table
    )

    schema_editor.execute(f"""
        CREATE FUNCTION treasury_validate_session_requirements()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN

            IF TG_OP = 'UPDATE' THEN

                IF OLD.status <> 'open'
                    OR NEW.status <> 'closed'
                THEN
                    RETURN NEW;
                END IF;

            END IF;

            IF NOT EXISTS (
                SELECT 1
                FROM treasury_cashregisteraccount
                WHERE register_id = NEW.register_id
                  AND is_active = TRUE
            ) THEN

                RAISE EXCEPTION
                    'The cash session has no active register accounts.'
                    USING ERRCODE = '23514';

            END IF;

            IF EXISTS (
                SELECT 1
                FROM treasury_cashregisteraccount AS mapping
                JOIN {account_table} AS account
                    ON account.id = mapping.account_id
                JOIN {currency_table} AS currency
                    ON currency.id = mapping.currency_id
                WHERE mapping.register_id = NEW.register_id
                  AND mapping.is_active = TRUE
                  AND (
                      account.is_active = FALSE
                      OR account.is_postable = FALSE
                      OR account.account_type <> 'asset'
                      OR account.currency_id
                          IS DISTINCT FROM mapping.currency_id
                      OR currency.is_active = FALSE
                  )
            ) THEN

                RAISE EXCEPTION
                    'Cash session requires eligible register accounts.'
                    USING ERRCODE = '23514';

            END IF;

            IF TG_OP = 'INSERT' THEN
                RETURN NEW;
            END IF;

            IF EXISTS (
                SELECT 1
                FROM treasury_cashregisteraccount AS mapping
                WHERE mapping.register_id = NEW.register_id
                  AND mapping.is_active = FALSE
                  AND (
                      EXISTS (
                          SELECT 1
                          FROM treasury_cashcount AS count
                          WHERE count.session_id = NEW.id
                            AND count.register_account_id = mapping.id
                      )
                      OR EXISTS (
                          SELECT 1
                          FROM treasury_cashtransaction AS movement
                          WHERE (
                              movement.source_session_id = NEW.id
                              AND movement.source_account_id = mapping.id
                          )
                          OR (
                              movement.destination_session_id = NEW.id
                              AND movement.destination_account_id = mapping.id
                          )
                      )
                  )
            ) THEN

                RAISE EXCEPTION
                    'An inactive register account has activity in this session and requires reconciliation.'
                    USING ERRCODE = '23514';

            END IF;

            IF EXISTS (
                SELECT 1
                FROM treasury_cashregisteraccount AS mapping
                WHERE mapping.register_id = NEW.register_id
                  AND mapping.is_active = TRUE
                  AND NOT EXISTS (
                      SELECT 1
                      FROM treasury_cashcount AS count
                      WHERE count.session_id = NEW.id
                        AND count.register_account_id = mapping.id
                        AND count.count_type = 'opening'
                  )
            ) THEN

                RAISE EXCEPTION
                    'Opening counts are required before closing a cash session.'
                    USING ERRCODE = '23514';

            END IF;

            IF EXISTS (
                SELECT 1
                FROM treasury_cashregisteraccount AS mapping
                WHERE mapping.register_id = NEW.register_id
                  AND mapping.is_active = TRUE
                  AND NOT EXISTS (
                      SELECT 1
                      FROM treasury_cashcount AS count
                      WHERE count.session_id = NEW.id
                        AND count.register_account_id = mapping.id
                        AND count.count_type = 'closing'
                  )
            ) THEN

                RAISE EXCEPTION
                    'Closing counts are required before closing a cash session.'
                    USING ERRCODE = '23514';

            END IF;

            RETURN NEW;

        END;
        $$;

        CREATE TRIGGER treasury_zzz_session_requirements
        BEFORE INSERT OR UPDATE
        ON treasury_cashsession
        FOR EACH ROW
        EXECUTE FUNCTION treasury_validate_session_requirements();
    """)


def remove_protection(apps, schema_editor):

    schema_editor.execute("""
        DROP TRIGGER IF EXISTS
            treasury_zzz_session_requirements
        ON treasury_cashsession;

        DROP FUNCTION IF EXISTS
            treasury_validate_session_requirements();
    """)


class Migration(migrations.Migration):

    dependencies = [
        ("treasury", "0018_protect_register_configuration"),
    ]

    operations = [
        migrations.RunPython(
            install_protection,
            remove_protection,
        ),
    ]

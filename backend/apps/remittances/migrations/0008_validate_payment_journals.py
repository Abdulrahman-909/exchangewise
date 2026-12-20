from django.db import migrations


FORWARD_SQL = """
CREATE FUNCTION remittances_system_ledger(
    p_group text,
    p_currency bigint,
    p_type text
)
RETURNS bigint
LANGUAGE plpgsql
AS $$
DECLARE
    result_id bigint;
BEGIN
    SELECT a.id
    INTO result_id
    FROM accounting_account a
    JOIN accounting_account parent
        ON parent.id = a.parent_id
    JOIN currencies_currency c
        ON c.id = a.currency_id
    WHERE a.currency_id = p_currency
      AND a.code = p_group || '-' || c.code
      AND parent.code = p_group
      AND a.account_type = p_type
      AND a.is_postable
      AND a.is_system;

    IF result_id IS NULL THEN
        RAISE EXCEPTION
            'Required remittance ledger account is missing or invalid.'
            USING ERRCODE = '23514';
    END IF;

    RETURN result_id;
END;
$$;


CREATE FUNCTION remittances_assert_journal_metadata(
    p_journal bigint,
    p_date date,
    p_user bigint,
    p_source_type text,
    p_source_reference text
)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM accounting_journalentry j
        WHERE j.id = p_journal
          AND j.status = 'posted'
          AND j.entry_date = p_date
          AND j.created_by_id = p_user
          AND j.posted_by_id = p_user
          AND j.source_type = p_source_type
          AND j.source_reference = p_source_reference
          AND j.reversal_of_id IS NULL
    ) THEN
        RAISE EXCEPTION
            'Invalid remittance journal metadata.'
            USING ERRCODE = '23514';
    END IF;
END;
$$;


CREATE FUNCTION remittances_assert_journal_lines(
    p_journal bigint,
    p_accounts bigint[],
    p_debits numeric[],
    p_credits numeric[]
)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF cardinality(p_accounts)
        <> cardinality(p_debits)
        OR cardinality(p_accounts)
        <> cardinality(p_credits)
    THEN
        RAISE EXCEPTION
            'Invalid expected remittance journal structure.'
            USING ERRCODE = '23514';
    END IF;

    IF EXISTS (
        SELECT account_id, debit, credit
        FROM accounting_journalentryline
        WHERE journal_entry_id = p_journal

        EXCEPT ALL

        SELECT account_id, debit, credit
        FROM unnest(
            p_accounts,
            p_debits,
            p_credits
        ) AS expected(account_id, debit, credit)
        WHERE debit <> 0 OR credit <> 0
    )
    OR EXISTS (
        SELECT account_id, debit, credit
        FROM unnest(
            p_accounts,
            p_debits,
            p_credits
        ) AS expected(account_id, debit, credit)
        WHERE debit <> 0 OR credit <> 0

        EXCEPT ALL

        SELECT account_id, debit, credit
        FROM accounting_journalentryline
        WHERE journal_entry_id = p_journal
    )
    THEN
        RAISE EXCEPTION
            'Remittance journal lines do not match required accounting.'
            USING ERRCODE = '23514';
    END IF;
END;
$$;


CREATE FUNCTION remittances_check_payment_journals(
    p remittances_remittancepayment
)
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
    r remittances_remittance%ROWTYPE;
    mapping partners_partneraccount%ROWTYPE;
    movement treasury_cashtransaction%ROWTYPE;

    cash_ledger bigint;
    clearing_ledger bigint;
    payable_ledger bigint;
    commission_ledger bigint;

    partner_amount numeric;
    expected_cash_type text;
    expected_mapping_id bigint;
    expected_session_id bigint;

    cash_required boolean;
    allocation_required boolean;
BEGIN
    SELECT *
    INTO STRICT r
    FROM remittances_remittance
    WHERE id = p.remittance_id;

    SELECT *
    INTO STRICT mapping
    FROM partners_partneraccount
    WHERE id = r.partner_account_id;

    IF mapping.partner_id IS DISTINCT FROM r.partner_id
        OR mapping.currency_id IS DISTINCT FROM r.currency_id
    THEN
        RAISE EXCEPTION
            'Invalid remittance partner account mapping.'
            USING ERRCODE = '23514';
    END IF;

    partner_amount :=
        r.payout_amount + r.receiver_commission;

    cash_required := (
        (r.direction = 'outgoing'
            AND p.operation IN ('registration', 'refund'))
        OR
        (r.direction = 'incoming'
            AND p.operation = 'payout')
    );

    allocation_required := (
        r.direction = 'outgoing'
        AND p.operation IN ('registration', 'refund')
    );

    IF cash_required IS DISTINCT FROM
        (p.cash_transaction_id IS NOT NULL)
        OR cash_required IS DISTINCT FROM
        (p.session_id IS NOT NULL)
        OR allocation_required IS DISTINCT FROM
        (p.allocation_journal_id IS NOT NULL)
    THEN
        RAISE EXCEPTION
            'Invalid remittance payment journal configuration.'
            USING ERRCODE = '23514';
    END IF;

    IF p.journal_entry_id = p.allocation_journal_id THEN
        RAISE EXCEPTION
            'Remittance journals must be distinct.'
            USING ERRCODE = '23514';
    END IF;

    PERFORM id
    FROM accounting_journalentry
    WHERE id IN (
        p.journal_entry_id,
        p.allocation_journal_id
    )
    ORDER BY id
    FOR UPDATE;

    IF cash_required THEN

        SELECT *
        INTO STRICT movement
        FROM treasury_cashtransaction
        WHERE id = p.cash_transaction_id;

        IF p.operation = 'registration' THEN
            expected_cash_type := 'cash_in';
            expected_mapping_id := movement.destination_account_id;
            expected_session_id := movement.destination_session_id;
        ELSE
            expected_cash_type := 'cash_out';
            expected_mapping_id := movement.source_account_id;
            expected_session_id := movement.source_session_id;
        END IF;

        IF movement.transaction_type
                IS DISTINCT FROM expected_cash_type
            OR movement.journal_entry_id
                IS DISTINCT FROM p.journal_entry_id
            OR movement.currency_id
                IS DISTINCT FROM r.currency_id
            OR movement.amount IS DISTINCT FROM p.amount
            OR movement.transaction_date
                IS DISTINCT FROM p.business_date
            OR movement.created_by_id
                IS DISTINCT FROM p.created_by_id
            OR expected_session_id
                IS DISTINCT FROM p.session_id
        THEN
            RAISE EXCEPTION
                'Remittance cash movement does not match payment.'
                USING ERRCODE = '23514';
        END IF;

        SELECT account_id
        INTO STRICT cash_ledger
        FROM treasury_cashregisteraccount
        WHERE id = expected_mapping_id
          AND currency_id = r.currency_id;

        PERFORM remittances_assert_journal_metadata(
            p.journal_entry_id,
            p.business_date,
            p.created_by_id,
            'treasury',
            movement.reference::text
        );

    ELSE

        PERFORM remittances_assert_journal_metadata(
            p.journal_entry_id,
            p.business_date,
            p.created_by_id,
            'remittance',
            p.reference::text || ':primary'
        );

    END IF;

    IF allocation_required THEN
        PERFORM remittances_assert_journal_metadata(
            p.allocation_journal_id,
            p.business_date,
            p.created_by_id,
            'remittance',
            p.reference::text || ':allocation'
        );
    END IF;

    IF r.direction = 'outgoing' THEN

        clearing_ledger := remittances_system_ledger(
            '1500', r.currency_id, 'asset'
        );

        commission_ledger := remittances_system_ledger(
            '4100', r.currency_id, 'revenue'
        );

        IF p.operation = 'registration' THEN

            PERFORM remittances_assert_journal_lines(
                p.journal_entry_id,
                ARRAY[cash_ledger, clearing_ledger],
                ARRAY[r.customer_amount, 0::numeric],
                ARRAY[0::numeric, r.customer_amount]
            );

            PERFORM remittances_assert_journal_lines(
                p.allocation_journal_id,
                ARRAY[
                    clearing_ledger,
                    mapping.payable_account_id,
                    commission_ledger
                ],
                ARRAY[
                    r.customer_amount,
                    0::numeric,
                    0::numeric
                ],
                ARRAY[
                    0::numeric,
                    partner_amount,
                    r.sender_commission
                ]
            );

        ELSIF p.operation = 'refund' THEN

            PERFORM remittances_assert_journal_lines(
                p.allocation_journal_id,
                ARRAY[
                    mapping.payable_account_id,
                    commission_ledger,
                    clearing_ledger
                ],
                ARRAY[
                    partner_amount,
                    r.sender_commission,
                    0::numeric
                ],
                ARRAY[
                    0::numeric,
                    0::numeric,
                    r.customer_amount
                ]
            );

            PERFORM remittances_assert_journal_lines(
                p.journal_entry_id,
                ARRAY[clearing_ledger, cash_ledger],
                ARRAY[r.customer_amount, 0::numeric],
                ARRAY[0::numeric, r.customer_amount]
            );

        ELSE
            RAISE EXCEPTION
                'Invalid outgoing remittance operation.'
                USING ERRCODE = '23514';
        END IF;

    ELSIF r.direction = 'incoming' THEN

        payable_ledger := remittances_system_ledger(
            '2300', r.currency_id, 'liability'
        );

        commission_ledger := remittances_system_ledger(
            '4100', r.currency_id, 'revenue'
        );

        IF p.operation = 'registration' THEN

            PERFORM remittances_assert_journal_lines(
                p.journal_entry_id,
                ARRAY[
                    mapping.receivable_account_id,
                    payable_ledger,
                    commission_ledger
                ],
                ARRAY[
                    partner_amount,
                    0::numeric,
                    0::numeric
                ],
                ARRAY[
                    0::numeric,
                    r.payout_amount,
                    r.receiver_commission
                ]
            );

        ELSIF p.operation = 'payout' THEN

            PERFORM remittances_assert_journal_lines(
                p.journal_entry_id,
                ARRAY[payable_ledger, cash_ledger],
                ARRAY[r.payout_amount, 0::numeric],
                ARRAY[0::numeric, r.payout_amount]
            );

        ELSIF p.operation = 'cancellation' THEN

            PERFORM remittances_assert_journal_lines(
                p.journal_entry_id,
                ARRAY[
                    payable_ledger,
                    commission_ledger,
                    mapping.receivable_account_id
                ],
                ARRAY[
                    r.payout_amount,
                    r.receiver_commission,
                    0::numeric
                ],
                ARRAY[
                    0::numeric,
                    0::numeric,
                    partner_amount
                ]
            );

        ELSE
            RAISE EXCEPTION
                'Invalid incoming remittance operation.'
                USING ERRCODE = '23514';
        END IF;

    ELSE
        RAISE EXCEPTION
            'Invalid remittance direction.'
            USING ERRCODE = '23514';
    END IF;
END;
$$;


CREATE FUNCTION remittances_validate_payment_journals()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM remittances_check_payment_journals(NEW);
    RETURN NEW;
END;
$$;


DO $$
DECLARE
    payment remittances_remittancepayment%ROWTYPE;
BEGIN
    FOR payment IN
        SELECT * FROM remittances_remittancepayment
        ORDER BY id
    LOOP
        PERFORM remittances_check_payment_journals(payment);
    END LOOP;
END;
$$;


CREATE TRIGGER remittances_zz_payment_journal_validation
BEFORE INSERT
ON remittances_remittancepayment
FOR EACH ROW
EXECUTE FUNCTION remittances_validate_payment_journals();
"""


REVERSE_SQL = """
DROP TRIGGER IF EXISTS remittances_zz_payment_journal_validation
ON remittances_remittancepayment;

DROP FUNCTION IF EXISTS remittances_validate_payment_journals();

DROP FUNCTION IF EXISTS remittances_check_payment_journals(
    remittances_remittancepayment
);

DROP FUNCTION IF EXISTS remittances_assert_journal_lines(
    bigint, bigint[], numeric[], numeric[]
);

DROP FUNCTION IF EXISTS remittances_assert_journal_metadata(
    bigint, date, bigint, text, text
);

DROP FUNCTION IF EXISTS remittances_system_ledger(
    text, bigint, text
);
"""


class Migration(migrations.Migration):

    dependencies = [
        ("remittances", "0007_validate_payments"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

from decimal import localcontext

from django.db import connection

from apps.accounting.models import (
    Account,
    JournalEntry,
    JournalEntryLine,
)

from .balances import (
    LEDGER_STATUSES,
    ZERO,
    validate_balance_date,
    validate_balance_account,
    calculate_normal_balance,
)

from .exceptions import (
    AccountNotFoundError,
    InvalidAccountError,
    InvalidJournalEntryError,
)


def validate_statement_pagination(
    page,
    page_size,
):

    if (
        type(page) is not int
        or page < 1
        or page > 1000000000
    ):

        raise InvalidJournalEntryError(
            "A valid page number is required."
        )

    if (
        type(page_size) is not int
        or page_size < 1
        or page_size > 100
    ):

        raise InvalidJournalEntryError(
            "Page size must be between 1 and 100."
        )


def get_statement_account(account_id):

    if (
        type(account_id) is not int
        or account_id <= 0
    ):

        raise InvalidAccountError(
            "A valid account ID is required."
        )

    try:

        account = Account.objects.select_related(
            "currency",
        ).get(pk=account_id)

    except Account.DoesNotExist:

        raise AccountNotFoundError(
            "Account does not exist."
        )

    return validate_balance_account(account)


def get_account_statement(
    *,
    account_id,
    date_from=None,
    date_to=None,
    page=1,
    page_size=25,
):

    validate_balance_date(date_from)
    validate_balance_date(date_to)

    validate_statement_pagination(
        page,
        page_size,
    )

    if (
        date_from is not None
        and date_to is not None
        and date_from > date_to
    ):

        raise InvalidJournalEntryError(
            "End date cannot precede start date."
        )

    account = get_statement_account(
        account_id,
    )

    offset = (page - 1) * page_size

    line_table = connection.ops.quote_name(
        JournalEntryLine._meta.db_table,
    )

    entry_table = connection.ops.quote_name(
        JournalEntry._meta.db_table,
    )

    sql = f"""
        WITH bounds AS (

            SELECT
                %s::date AS date_from,
                %s::date AS date_to

        ),

        history AS (

            SELECT

                line.id,
                line.line_number,
                entry.id AS journal_id,
                entry.entry_number AS journal_number,
                entry.entry_date,
                entry.source_type,
                entry.source_reference,
                entry.status AS journal_status,
                entry.reversal_of_id,
                line.debit,
                line.credit,
                line.description,

                (
                    bounds.date_from IS NOT NULL
                    AND entry.entry_date < bounds.date_from
                ) AS before_period

            FROM {line_table} line

            INNER JOIN {entry_table} entry

                ON entry.id = line.journal_entry_id

            CROSS JOIN bounds

            WHERE line.account_id = %s

                AND entry.status IN (%s, %s)

                AND (
                    bounds.date_to IS NULL
                    OR entry.entry_date <= bounds.date_to
                )

        ),

        summary AS (

            SELECT

                COALESCE(
                    SUM(debit) FILTER (
                        WHERE before_period
                    ),
                    0
                ) AS opening_debit,

                COALESCE(
                    SUM(credit) FILTER (
                        WHERE before_period
                    ),
                    0
                ) AS opening_credit,

                COALESCE(
                    SUM(debit) FILTER (
                        WHERE NOT before_period
                    ),
                    0
                ) AS period_debit,

                COALESCE(
                    SUM(credit) FILTER (
                        WHERE NOT before_period
                    ),
                    0
                ) AS period_credit,

                COUNT(*) FILTER (
                    WHERE NOT before_period
                ) AS total_count

            FROM history

        ),

        period_lines AS (

            SELECT

                history.*,

                SUM(debit) OVER (

                    ORDER BY
                        entry_date,
                        journal_id,
                        line_number,
                        id

                    ROWS BETWEEN
                        UNBOUNDED PRECEDING
                        AND CURRENT ROW

                ) AS running_debit,

                SUM(credit) OVER (

                    ORDER BY
                        entry_date,
                        journal_id,
                        line_number,
                        id

                    ROWS BETWEEN
                        UNBOUNDED PRECEDING
                        AND CURRENT ROW

                ) AS running_credit

            FROM history

            WHERE NOT before_period

        ),

        page_lines AS (

            SELECT *

            FROM period_lines

            ORDER BY
                entry_date,
                journal_id,
                line_number,
                id

            LIMIT %s OFFSET %s

        )

        SELECT

            summary.*,

            page_lines.*

        FROM summary

        LEFT JOIN page_lines ON TRUE

        ORDER BY
            page_lines.entry_date,
            page_lines.journal_id,
            page_lines.line_number,
            page_lines.id

    """

    with connection.cursor() as cursor:

        cursor.execute(
            sql,
            [
                date_from,
                date_to,
                account.pk,
                *LEDGER_STATUSES,
                page_size,
                offset,
            ],
        )

        columns = [
            item[0]
            for item in cursor.description
        ]

        rows = [

            dict(zip(columns, values))

            for values in cursor.fetchall()
        ]

    totals = rows[0]

    opening_debit = (
        totals["opening_debit"] or ZERO
    )

    opening_credit = (
        totals["opening_credit"] or ZERO
    )

    period_debit = (
        totals["period_debit"] or ZERO
    )

    period_credit = (
        totals["period_credit"] or ZERO
    )

    total_count = totals["total_count"]

    results = []

    with localcontext() as context:

        context.prec = 50

        opening_balance = calculate_normal_balance(

            account=account,

            debit=opening_debit,

            credit=opening_credit,
        )

        period_movement = calculate_normal_balance(

            account=account,

            debit=period_debit,

            credit=period_credit,
        )

        closing_balance = (
            opening_balance + period_movement
        )

        for row in rows:

            if row["id"] is None:
                continue

            movement = calculate_normal_balance(

                account=account,

                debit=row["running_debit"],

                credit=row["running_credit"],
            )

            results.append({

                "id": row["id"],

                "line_number": row["line_number"],

                "journal_id": row["journal_id"],

                "journal_number": row["journal_number"],

                "entry_date": row["entry_date"],

                "source_type": row["source_type"],

                "source_reference": row["source_reference"],

                "journal_status": row["journal_status"],

                "reversal_of_id": row["reversal_of_id"],

                "description": row["description"],

                "debit": row["debit"],

                "credit": row["credit"],

                "running_balance":
                    opening_balance + movement,
            })

    total_pages = max(
        1,
        (total_count + page_size - 1) // page_size,
    )

    return {

        "account_id": account.pk,

        "account_code": account.code,

        "account_name": account.name_en,

        "account_type": account.account_type,

        "currency": account.currency.code,

        "normal_balance": account.normal_balance,

        "date_from": date_from,

        "date_to": date_to,

        "opening_debit": opening_debit,

        "opening_credit": opening_credit,

        "opening_balance": opening_balance,

        "total_debit": period_debit,

        "total_credit": period_credit,

        "net_movement": period_movement,

        "closing_balance": closing_balance,

        "count": total_count,

        "page": page,

        "page_size": page_size,

        "total_pages": total_pages,

        "has_next": page < total_pages,

        "has_previous": page > 1,

        "results": results,
    }

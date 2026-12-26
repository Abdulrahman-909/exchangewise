import { useLocalizedFormatting } from '../../../i18n/useLocalizedFormatting';
import { useState } from 'react';

import {
    useAllLedgerAccounts,
    useAccountStatement,
} from '../../../hooks/useAccounting';

import { formatMoney } from '../../../lib/treasuryMoney';

import JournalDetailPanel from './JournalDetailPanel';


interface GeneralLedgerProps {
    darkMode: boolean;
}


interface StatementSelection {
    accountId: number;
    dateFrom: string;
    dateTo: string;
    pageSize: number;
}


const initialSelection: StatementSelection = {
    accountId: 0,
    dateFrom: '',
    dateTo: '',
    pageSize: 25,
};


export default function GeneralLedger({
    darkMode,
}: GeneralLedgerProps) {

    const {
        t,
        language,
        date,
    } = useLocalizedFormatting();

    const [draft, setDraft] =
        useState<StatementSelection>(initialSelection);

    const [selection, setSelection] =
        useState<StatementSelection>(initialSelection);

    const [page, setPage] = useState(1);

    const [selectedJournalId, setSelectedJournalId] =
        useState<number | null>(null);

    const [validationError, setValidationError] =
        useState('');

    const accountsQuery = useAllLedgerAccounts({
        is_postable: true,
        ordering: 'code',
    });

    const accounts = (accountsQuery.data ?? []).filter(
        (account) =>
            account.is_postable &&
            account.currency !== null,
    );

    const statementQuery = useAccountStatement(
        selection.accountId,
        {
            date_from: selection.dateFrom || undefined,
            date_to: selection.dateTo || undefined,
            page,
            page_size: selection.pageSize,
        },
        selection.accountId > 0,
    );

    const statement = statementQuery.data;

    const panel = darkMode
        ? 'bg-slate-800 border-slate-700'
        : 'bg-white border-slate-200';

    const field = darkMode
        ? 'bg-slate-900 border-slate-600 text-white'
        : 'bg-white border-slate-300 text-slate-900';

    const muted = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    const divider = darkMode
        ? 'border-slate-700'
        : 'border-slate-200';

    const button = darkMode
        ? 'border-slate-600 hover:bg-slate-700'
        : 'border-slate-300 hover:bg-slate-100';


    function applyFilters() {

        if (!draft.accountId) {
            setValidationError(
                'accounting.ledger.accountRequired',
            );
            return;
        }

        if (
            draft.dateFrom &&
            draft.dateTo &&
            draft.dateFrom > draft.dateTo
        ) {
            setValidationError(
                'accounting.ledger.invalidDates',
            );
            return;
        }

        if (
            !accounts.some(
                (account) => account.id === draft.accountId,
            )
        ) {
            setValidationError(
                'accounting.ledger.validAccountRequired',
            );
            return;
        }

        setValidationError('');
        setSelectedJournalId(null);
        setPage(1);
        setSelection({ ...draft });
    }


    function resetFilters() {

        setDraft({ ...initialSelection });
        setSelection({ ...initialSelection });
        setPage(1);
        setValidationError('');
        setSelectedJournalId(null);
    }


    function changePage(nextPage: number) {

        if (nextPage < 1) {
            return;
        }

        setSelectedJournalId(null);
        setPage(nextPage);
    }


    return (

        <section className="space-y-5">

            <div className={`rounded-xl border p-5 ${panel}`}>

                <div className="flex flex-wrap items-center justify-between gap-3">

                    <div>
                        <h2 className="text-xl font-semibold">
                            {t('accounting.ledger.title')}
                        </h2>

                        <p className={`mt-1 text-sm ${muted}`}>
                            {t('accounting.ledger.description')}
                        </p>
                    </div>

                    <button
                        type="button"
                        disabled={
                            !selection.accountId ||
                            statementQuery.isFetching
                        }
                        onClick={() => {
                            void statementQuery.refetch();
                        }}
                        className={`rounded-lg border px-4 py-2 text-sm disabled:opacity-50 ${button}`}
                    >
                        {t('accounting.ledger.refresh')}
                    </button>

                </div>

                <form
                    className="mt-5 space-y-4"
                    onSubmit={(event) => {
                        event.preventDefault();
                        applyFilters();
                    }}
                >

                    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">

                        <label className="space-y-1">

                            <span className="block text-sm font-medium">
                                {t('accounting.ledger.account')}
                            </span>

                            <select
                                value={draft.accountId || ''}
                                disabled={
                                    accountsQuery.isPending ||
                                    accountsQuery.isError
                                }
                                onChange={(event) =>
                                    setDraft((previous) => ({
                                        ...previous,
                                        accountId: Number(
                                            event.target.value,
                                        ),
                                    }))
                                }
                                className={`w-full rounded-lg border px-3 py-2 ${field}`}
                            >

                                <option value="">
                                    {t('accounting.ledger.selectAccount')}
                                </option>

                                {accounts.map((account) => (

                                    <option
                                        key={account.id}
                                        value={account.id}
                                    >
                                        {account.code} - {language === 'fa'
                                            ? account.name_fa || account.name_en
                                            : account.name_en}
                                        {!account.is_active
                                            ? ' (' + t('accounting.accounts.inactive') + ')'
                                            : ''}
                                    </option>

                                ))}

                            </select>

                        </label>

                        <label className="space-y-1">

                            <span className="block text-sm font-medium">
                                {t('accounting.ledger.fromDate')}
                            </span>

                            <input
                                type="date"
                                dir="ltr"
                                value={draft.dateFrom}
                                onChange={(event) =>
                                    setDraft((previous) => ({
                                        ...previous,
                                        dateFrom: event.target.value,
                                    }))
                                }
                                className={`w-full rounded-lg border px-3 py-2 ${field}`}
                            />

                        </label>

                        <label className="space-y-1">

                            <span className="block text-sm font-medium">
                                {t('accounting.ledger.toDate')}
                            </span>

                            <input
                                type="date"
                                dir="ltr"
                                value={draft.dateTo}
                                onChange={(event) =>
                                    setDraft((previous) => ({
                                        ...previous,
                                        dateTo: event.target.value,
                                    }))
                                }
                                className={`w-full rounded-lg border px-3 py-2 ${field}`}
                            />

                        </label>

                        <label className="space-y-1">

                            <span className="block text-sm font-medium">
                                {t('accounting.ledger.pageSize')}
                            </span>

                            <select
                                value={draft.pageSize}
                                onChange={(event) =>
                                    setDraft((previous) => ({
                                        ...previous,
                                        pageSize: Number(
                                            event.target.value,
                                        ),
                                    }))
                                }
                                className={`w-full rounded-lg border px-3 py-2 ${field}`}
                            >

                                {[2, 10, 25, 50, 100].map((size) => (

                                    <option key={size} value={size}>
                                        {size}
                                    </option>

                                ))}

                            </select>

                        </label>

                    </div>

                    {accountsQuery.isPending && (
                        <p className={`text-sm ${muted}`}>
                            {t('accounting.ledger.loadingAccounts')}
                        </p>
                    )}

                    {accountsQuery.isError && (

                        <div className="flex items-center gap-3 text-sm text-red-500">

                            <span>
                                {t('accounting.ledger.accountsError')}
                            </span>

                            <button
                                type="button"
                                onClick={() => {
                                    void accountsQuery.refetch();
                                }}
                                className="underline"
                            >
                                {t('accounting.ledger.retry')}
                            </button>

                        </div>

                    )}

                    {validationError && (

                        <p role="alert" className="text-sm text-red-500">
                            {t(validationError)}
                        </p>

                    )}

                    <div className="flex flex-wrap gap-2">

                        <button
                            type="submit"
                            disabled={
                                accountsQuery.isPending ||
                                accountsQuery.isError
                            }
                            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                        >
                            {t('accounting.ledger.apply')}
                        </button>

                        <button
                            type="button"
                            onClick={resetFilters}
                            className={`rounded-lg border px-4 py-2 text-sm ${button}`}
                        >
                            {t('accounting.ledger.reset')}
                        </button>

                    </div>

                </form>

            </div>

            {!selection.accountId && (

                <div className={`rounded-xl border p-8 text-center ${panel}`}>

                    <p className={muted}>
                        {t('accounting.ledger.selectionRequired')}
                    </p>

                </div>

            )}

            {selection.accountId > 0 &&
                statementQuery.isPending && (

                <div className={`rounded-xl border p-6 ${panel}`}>
                    {t('accounting.ledger.loadingStatement')}
                </div>

            )}

            {selection.accountId > 0 &&
                statementQuery.isError && (

                <div
                    role="alert"
                    className={`rounded-xl border p-6 ${panel}`}
                >

                    <p className="text-red-500">
                        {t('accounting.ledger.statementError')}
                    </p>

                    <button
                        type="button"
                        onClick={() => {
                            void statementQuery.refetch();
                        }}
                        className="mt-3 text-sm text-blue-500 underline"
                    >
                        {t('accounting.ledger.retry')}
                    </button>

                </div>

            )}

            {selection.accountId > 0 &&
                statement &&
                !statementQuery.isError && (

                <>

                    <div className={`rounded-xl border p-5 ${panel}`}>

                        <div className="flex flex-wrap items-start justify-between gap-3">

                            <div>

                                <h3 className="text-lg font-semibold">

                                    {statement.account_code}
                                    {' - '}
                                    {statement.account_name}

                                </h3>

                                <p className={`mt-1 text-sm ${muted}`}>

                                    {t('accounting.accounts.type.' + statement.account_type, {
                                        defaultValue: statement.account_type,
                                    })}
                                    {' | '}
                                    {t('accounting.accounts.normalAccount', {
                                        side: t('accounting.accounts.side.' + statement.normal_balance, {
                                            defaultValue: statement.normal_balance,
                                        }),
                                    })}
                                    {' | '}
                                    {statement.currency}

                                </p>

                            </div>

                            <p className={`text-sm ${muted}`}>

                                {t('accounting.ledger.period', {
                                    from: statement.date_from
                                        ? date(statement.date_from)
                                        : t('accounting.ledger.beginning'),
                                    to: statement.date_to
                                        ? date(statement.date_to)
                                        : t('accounting.ledger.latest'),
                                })}

                            </p>

                        </div>

                        <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-5">

                            {[
                                {
                                    label: 'accounting.ledger.openingBalance',
                                    amount: statement.opening_balance,
                                },
                                {
                                    label: 'accounting.ledger.periodDebit',
                                    amount: statement.total_debit,
                                },
                                {
                                    label: 'accounting.ledger.periodCredit',
                                    amount: statement.total_credit,
                                },
                                {
                                    label: 'accounting.ledger.netMovement',
                                    amount: statement.net_movement,
                                },
                                {
                                    label: 'accounting.ledger.closingBalance',
                                    amount: statement.closing_balance,
                                },
                            ].map((item) => (

                                <div
                                    key={item.label}
                                    className={`rounded-lg border p-4 ${divider}`}
                                >

                                    <p className={`text-sm ${muted}`}>
                                        {t(item.label)}
                                    </p>

                                    <p className="mt-2 break-words text-xl font-semibold tabular-nums">
                                        {formatMoney(item.amount)}
                                    </p>

                                    <p className={`mt-1 text-xs ${muted}`}>
                                        {statement.currency}
                                    </p>

                                </div>

                            ))}

                        </div>

                        <p className={`mt-4 text-sm ${muted}`}>

                            {t('accounting.ledger.periodExplanation')}

                        </p>

                    </div>

                    <div className={`rounded-xl border ${panel}`}>

                        <div className="flex flex-wrap items-center justify-between gap-3 p-5">

                            <h3 className="font-semibold">
                                {t('accounting.ledger.movements')}
                            </h3>

                            <span className={`text-sm ${muted}`}>

                                {t('accounting.ledger.total', {
                                    count: statement.count,
                                })}

                            </span>

                        </div>

                        <div className="overflow-x-auto">

                            <table className="w-full text-start text-sm">

                                <thead>

                                    <tr className={`border-y ${divider}`}>

                                        <th className="p-3">{t('accounting.ledger.date')}</th>
                                        <th className="p-3">{t('accounting.ledger.journal')}</th>
                                        <th className="p-3">{t('accounting.ledger.source')}</th>
                                        <th className="p-3">{t('accounting.ledger.lineDescription')}</th>
                                        <th className="p-3 text-right">{t('accounting.ledger.debit')}</th>
                                        <th className="p-3 text-right">{t('accounting.ledger.credit')}</th>
                                        <th className="p-3 text-right">{t('accounting.ledger.runningBalance')}</th>
                                        <th className="p-3">{t('accounting.ledger.status')}</th>
                                        <th className="p-3">{t('accounting.ledger.details')}</th>

                                    </tr>

                                </thead>

                                <tbody>

                                    {statement.results.length === 0 && (

                                        <tr>

                                            <td
                                                colSpan={9}
                                                className={`p-8 text-center ${muted}`}
                                            >
                                                {t('accounting.ledger.empty')}
                                            </td>

                                        </tr>

                                    )}

                                    {statement.results.map((line) => (

                                        <tr
                                            key={line.id}
                                            className={`border-b ${divider}`}
                                        >

                                            <td className="whitespace-nowrap p-3">
                                                {date(line.entry_date)}
                                            </td>

                                            <td className="whitespace-nowrap p-3 font-medium">
                                                {line.journal_number}
                                            </td>

                                            <td className="p-3">
                                                {t('accounting.journal.source.' + line.source_type, {
                                                    defaultValue: line.source_type,
                                                })}
                                            </td>

                                            <td className="p-3">
                                                {line.description || '-'}
                                            </td>

                                            <td className="whitespace-nowrap p-3 text-right tabular-nums">
                                                {formatMoney(line.debit)}
                                            </td>

                                            <td className="whitespace-nowrap p-3 text-right tabular-nums">
                                                {formatMoney(line.credit)}
                                            </td>

                                            <td className="whitespace-nowrap p-3 text-right font-semibold tabular-nums">
                                                {formatMoney(line.running_balance)}
                                            </td>

                                            <td className="p-3 capitalize">
                                                {t('accounting.journal.status.' + line.journal_status, {
                                                    defaultValue: line.journal_status,
                                                })}
                                            </td>

                                            <td className="p-3">

                                                <button
                                                    type="button"
                                                    onClick={() =>
                                                        setSelectedJournalId(
                                                            line.journal_id,
                                                        )
                                                    }
                                                    className="font-medium text-blue-500 hover:underline"
                                                >
                                                    {t('accounting.ledger.viewJournal')}
                                                </button>

                                            </td>

                                        </tr>

                                    ))}

                                </tbody>

                            </table>

                        </div>

                        <div className="flex flex-wrap items-center justify-between gap-3 p-4">

                            <button
                                type="button"
                                disabled={
                                    !statement.has_previous ||
                                    statementQuery.isFetching
                                }
                                onClick={() => changePage(page - 1)}
                                className={`rounded-lg border px-3 py-2 text-sm disabled:opacity-50 ${button}`}
                            >
                                {t('accounting.ledger.previous')}
                            </button>

                            <span className={`text-sm ${muted}`}>

                                {t('accounting.ledger.page', {
                                    page: statement.page,
                                    total: Math.max(
                                        1,
                                        statement.total_pages,
                                    ),
                                })}

                            </span>

                            <button
                                type="button"
                                disabled={
                                    !statement.has_next ||
                                    statementQuery.isFetching
                                }
                                onClick={() => changePage(page + 1)}
                                className={`rounded-lg border px-3 py-2 text-sm disabled:opacity-50 ${button}`}
                            >
                                {t('accounting.ledger.next')}
                            </button>

                        </div>

                    </div>

                    {selectedJournalId !== null && (

                        <JournalDetailPanel
                            journalId={selectedJournalId}
                            onClose={() =>
                                setSelectedJournalId(null)
                            }
                            onSelectJournal={setSelectedJournalId}
                        />

                    )}

                </>

            )}

        </section>

    );
}

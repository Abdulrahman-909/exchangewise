import { useState } from 'react';

import {
    useExchangeTransactions,
    useExchangeTransaction,
    useExchangePermissions,
} from '../../../hooks/useExchange';

import { formatMoney } from '../../../lib/treasuryMoney';
import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    ExchangeTransactionType,
    ExchangeTransactionFilters,
} from '../../../types/exchange';


interface Props {
    darkMode: boolean;
}


export default function ExchangeTransactionHistory({
    darkMode,
}: Props) {

    const { canView } = useExchangePermissions();

    const [type, setType] =
        useState<ExchangeTransactionType | ''>('');

    const [dateFrom, setDateFrom] = useState('');
    const [dateTo, setDateTo] = useState('');

    const [reference, setReference] = useState('');
    const [referenceFilter, setReferenceFilter] = useState('');

    const [page, setPage] = useState(1);
    const [pageSize, setPageSize] = useState(25);

    const [selectedId, setSelectedId] = useState(0);

    const filters: ExchangeTransactionFilters = {
        page,
        page_size: pageSize,
        ...(type ? { transaction_type: type } : {}),
        ...(dateFrom ? { date_from: dateFrom } : {}),
        ...(dateTo ? { date_to: dateTo } : {}),
        ...(referenceFilter
            ? { reference: referenceFilter }
            : {}),
    };

    const historyQuery = useExchangeTransactions(filters);

    const detailQuery =
        useExchangeTransaction(selectedId);

    const history = historyQuery.data;
    const detail = detailQuery.data;

    const inputClass = [
        'w-full rounded-lg border px-3 py-2',
        darkMode
            ? 'border-slate-700 bg-slate-800 text-white'
            : 'border-slate-300 bg-white text-slate-900',
    ].join(' ');

    const buttonClass =
        'rounded-lg border px-3 py-2 disabled:opacity-40';

    function formatDate(value: string): string {

        return new Intl.DateTimeFormat('en-GB', {
            dateStyle: 'medium',
            timeStyle: 'short',
            timeZone: 'Asia/Kabul',
        }).format(new Date(value));
    }

    function resetFilters() {

        setType('');
        setDateFrom('');
        setDateTo('');
        setReference('');
        setReferenceFilter('');
        setSelectedId(0);
        setPage(1);
    }

    if (!canView) {
        return null;
    }

    return (
        <section className="space-y-5" dir="ltr">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">
                    Exchange transaction history
                </h2>

                <button
                    type="button"
                    className={buttonClass}
                    disabled={historyQuery.isFetching}
                    onClick={() => {
                        void historyQuery.refetch();

                        if (selectedId > 0) {
                            void detailQuery.refetch();
                        }
                    }}
                >
                    Refresh
                </button>

            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">

                <label className="space-y-2">

                    <span>Transaction type</span>

                    <select
                        className={inputClass}
                        value={type}
                        onChange={event => {
                            setType(
                                event.target.value as
                                    ExchangeTransactionType | '',
                            );
                            setPage(1);
                        }}
                    >
                        <option value="">All transactions</option>
                        <option value="buy">Buy</option>
                        <option value="sell">Sell</option>
                    </select>

                </label>

                <label className="space-y-2">

                    <span>From date</span>

                    <input
                        type="date"
                        className={inputClass}
                        value={dateFrom}
                        max={dateTo || undefined}
                        onChange={event => {
                            setDateFrom(event.target.value);
                            setPage(1);
                        }}
                    />

                </label>

                <label className="space-y-2">

                    <span>To date</span>

                    <input
                        type="date"
                        className={inputClass}
                        value={dateTo}
                        min={dateFrom || undefined}
                        onChange={event => {
                            setDateTo(event.target.value);
                            setPage(1);
                        }}
                    />

                </label>

                <label className="space-y-2">

                    <span>Rows per page</span>

                    <select
                        className={inputClass}
                        value={pageSize}
                        onChange={event => {
                            setPageSize(Number(event.target.value));
                            setPage(1);
                        }}
                    >
                        {[10, 25, 50, 100].map(size => (
                            <option key={size} value={size}>
                                {size}
                            </option>
                        ))}
                    </select>

                </label>

            </div>

            <form
                className="flex flex-wrap items-end gap-3"
                onSubmit={event => {
                    event.preventDefault();
                    setReferenceFilter(reference.trim());
                    setPage(1);
                }}
            >

                <label className="min-w-0 flex-1 space-y-2">

                    <span>Transaction reference</span>

                    <input
                        className={inputClass}
                        value={reference}
                        maxLength={36}
                        placeholder="Enter transaction UUID"
                        onChange={event =>
                            setReference(event.target.value)
                        }
                    />

                </label>

                <button
                    type="submit"
                    className={buttonClass}
                >
                    Search
                </button>

                <button
                    type="button"
                    className={buttonClass}
                    onClick={resetFilters}
                >
                    Reset filters
                </button>

            </form>

            {historyQuery.isPending && (
                <p>Loading exchange transactions...</p>
            )}

            {historyQuery.isError && (
                <div role="alert" className="space-y-2 text-red-500">

                    <p>
                        {getApiErrorMessage(historyQuery.error)}
                    </p>

                    <button
                        type="button"
                        className={buttonClass}
                        onClick={() => setPage(1)}
                    >
                        Return to first page
                    </button>

                </div>
            )}

            {history && !historyQuery.isError && (

                <>

                    <p className="text-sm">
                        Total transactions: {history.count}
                    </p>

                    <div className="overflow-x-auto rounded-lg border border-slate-500/30">

                        <table className="w-full whitespace-nowrap text-left text-sm">

                            <thead className={
                                darkMode
                                    ? 'bg-slate-800'
                                    : 'bg-slate-100'
                            }>

                                <tr>

                                    {[
                                        'ID',
                                        'Date',
                                        'Register',
                                        'Type',
                                        'Base amount',
                                        'Quote amount',
                                        'Rate',
                                        'Operator',
                                        'Details',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            className="px-4 py-3 font-semibold"
                                        >
                                            {label}
                                        </th>

                                    ))}

                                </tr>

                            </thead>

                            <tbody>

                                {history.results.map(item => (

                                    <tr
                                        key={item.id}
                                        className="border-t border-slate-500/20"
                                    >

                                        <td className="px-4 py-3">
                                            #{item.id}
                                        </td>

                                        <td className="px-4 py-3">
                                            {item.business_date}
                                        </td>

                                        <td className="px-4 py-3">
                                            {item.register_code}
                                        </td>

                                        <td className="px-4 py-3">

                                            <span className={
                                                item.transaction_type === 'buy'
                                                    ? 'font-semibold text-emerald-500'
                                                    : 'font-semibold text-blue-500'
                                            }>
                                                {item.transaction_type.toUpperCase()}
                                            </span>

                                        </td>

                                        <td className="px-4 py-3">

                                            {formatMoney(item.base_amount)}
                                            {' '}
                                            {item.base_currency}

                                        </td>

                                        <td className="px-4 py-3">

                                            {formatMoney(item.quote_amount)}
                                            {' '}
                                            {item.quote_currency}

                                        </td>

                                        <td className="px-4 py-3">

                                            {formatMoney(item.applied_rate)}
                                            {' / '}
                                            {item.unit_quantity}

                                        </td>

                                        <td className="px-4 py-3">
                                            {item.created_by}
                                        </td>

                                        <td className="px-4 py-3">

                                            <button
                                                type="button"
                                                className={buttonClass}
                                                onClick={() =>
                                                    setSelectedId(item.id)
                                                }
                                            >
                                                View
                                            </button>

                                        </td>

                                    </tr>

                                ))}

                                {history.results.length === 0 && (

                                    <tr>

                                        <td
                                            colSpan={9}
                                            className="p-8 text-center"
                                        >
                                            No exchange transactions found.
                                        </td>

                                    </tr>

                                )}

                            </tbody>

                        </table>

                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-3">

                        <button
                            type="button"
                            className={buttonClass}
                            disabled={
                                !history.has_previous ||
                                historyQuery.isFetching
                            }
                            onClick={() =>
                                setPage(value => Math.max(1, value - 1))
                            }
                        >
                            Previous
                        </button>

                        <span className="text-sm">
                            Page {history.page} of {history.total_pages}
                        </span>

                        <button
                            type="button"
                            className={buttonClass}
                            disabled={
                                !history.has_next ||
                                historyQuery.isFetching
                            }
                            onClick={() =>
                                setPage(value => value + 1)
                            }
                        >
                            Next
                        </button>

                    </div>

                </>

            )}

            {selectedId > 0 && (

                <div className="space-y-4 rounded-xl border border-slate-500/40 p-5">

                    <div className="flex items-center justify-between">

                        <h3 className="text-lg font-bold">
                            Transaction #{selectedId}
                        </h3>

                        <button
                            type="button"
                            className={buttonClass}
                            onClick={() => setSelectedId(0)}
                        >
                            Close
                        </button>

                    </div>

                    {detailQuery.isPending && (
                        <p>Loading transaction details...</p>
                    )}

                    {detailQuery.isError && (
                        <p role="alert" className="text-red-500">
                            {getApiErrorMessage(detailQuery.error)}
                        </p>
                    )}

                    {detail && !detailQuery.isError && (

                        <dl className="grid gap-4 sm:grid-cols-2">

                            {[
                                ['Type', detail.transaction_type.toUpperCase()],
                                ['Register', detail.register_code],
                                ['Session', `#${detail.session_id}`],
                                ['Business date', detail.business_date],
                                [
                                    'Base amount',
                                    `${formatMoney(detail.base_amount)} ${detail.base_currency}`,
                                ],
                                [
                                    'Quote amount',
                                    `${formatMoney(detail.quote_amount)} ${detail.quote_currency}`,
                                ],
                                [
                                    'Applied rate',
                                    `${detail.applied_rate} per ${detail.unit_quantity} ${detail.base_currency}`,
                                ],
                                ['Operator', detail.created_by],
                                ['Incoming movement', `#${detail.incoming_movement_id}`],
                                ['Outgoing movement', `#${detail.outgoing_movement_id}`],
                                ['Incoming journal', detail.incoming_journal_number],
                                ['Outgoing journal', detail.outgoing_journal_number],
                                ['Recorded at (Kabul)', formatDate(detail.created_at)],
                                ['Reference', detail.reference],
                                ['Notes', detail.notes || '-'],
                            ].map(([label, value]) => (

                                <div key={label} className="min-w-0">

                                    <dt className="text-sm opacity-70">
                                        {label}
                                    </dt>

                                    <dd className="break-words font-medium">
                                        {value}
                                    </dd>

                                </div>

                            ))}

                        </dl>

                    )}

                </div>

            )}

        </section>
    );
}

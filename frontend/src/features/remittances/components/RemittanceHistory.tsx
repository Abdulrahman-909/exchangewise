import RemittanceActions from './RemittanceActions';
import { useState } from 'react';

import {
    useRemittances,
    useRemittance,
} from '../../../hooks/useRemittances';

import {
    getApiErrorMessage,
} from '../../../lib/apiErrors';

import type {
    RemittanceDirection,
    RemittanceStatus,
    RemittanceFilters,
} from '../../../types/remittances';

import RemittanceDetailPanel from './RemittanceDetailPanel';


interface Props {
    darkMode: boolean;
}


export default function RemittanceHistory({
    darkMode,
}: Props) {

    const [direction, setDirection] =
        useState<RemittanceDirection | ''>('');

    const [status, setStatus] =
        useState<RemittanceStatus | ''>('');

    const [dateFrom, setDateFrom] = useState('');
    const [dateTo, setDateTo] = useState('');

    const [search, setSearch] = useState('');
    const [searchFilter, setSearchFilter] = useState('');

    const [page, setPage] = useState(1);
    const [pageSize, setPageSize] = useState(25);

    const [selectedId, setSelectedId] = useState(0);

    const filters: RemittanceFilters = {
        page,
        page_size: pageSize,
        ...(direction ? { direction } : {}),
        ...(status ? { status } : {}),
        ...(dateFrom ? { date_from: dateFrom } : {}),
        ...(dateTo ? { date_to: dateTo } : {}),
        ...(searchFilter ? { search: searchFilter } : {}),
    };

    const historyQuery = useRemittances(filters);

    const detailQuery = useRemittance(selectedId);

    const history = historyQuery.data;

    const inputClass = [
        'w-full rounded-lg border px-3 py-2',
        darkMode
            ? 'border-slate-700 bg-slate-800 text-white'
            : 'border-slate-300 bg-white text-slate-900',
    ].join(' ');

    const buttonClass =
        'rounded-lg border border-slate-500/40 px-3 py-2 disabled:opacity-40';

    function resetPage() {
        setPage(1);
        setSelectedId(0);
    }

    function resetFilters() {

        setDirection('');
        setStatus('');
        setDateFrom('');
        setDateTo('');
        setSearch('');
        setSearchFilter('');
        setPageSize(25);

        resetPage();
    }

    return (
        <div className="space-y-5" dir="ltr">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">
                    Remittance history
                </h2>

                <button
                    type="button"
                    className={buttonClass}
                    disabled={
                        historyQuery.isFetching ||
                        detailQuery.isFetching
                    }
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

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">

                <label className="space-y-2">

                    <span>Direction</span>

                    <select
                        value={direction}
                        className={inputClass}
                        onChange={event => {
                            setDirection(
                                event.target.value as RemittanceDirection | '',
                            );
                            resetPage();
                        }}
                    >
                        <option value="">All directions</option>
                        <option value="incoming">Incoming</option>
                        <option value="outgoing">Outgoing</option>
                    </select>

                </label>

                <label className="space-y-2">

                    <span>Status</span>

                    <select
                        value={status}
                        className={inputClass}
                        onChange={event => {
                            setStatus(
                                event.target.value as RemittanceStatus | '',
                            );
                            resetPage();
                        }}
                    >
                        <option value="">All statuses</option>
                        <option value="pending">Pending</option>
                        <option value="paid">Paid</option>
                        <option value="cancelled">Cancelled</option>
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
                            resetPage();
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
                            resetPage();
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
                            resetPage();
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
                    setSearchFilter(search.trim());
                    resetPage();
                }}
            >

                <label className="min-w-0 flex-1 space-y-2">

                    <span>Search remittances</span>

                    <input
                        className={inputClass}
                        value={search}
                        maxLength={100}
                        placeholder="Number, partner, sender, receiver or external reference"
                        onChange={event => setSearch(event.target.value)}
                    />

                </label>

                <button
                    type="submit"
                    className="rounded-lg bg-primary px-4 py-2 text-white"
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
                <p role="status">Loading remittances...</p>
            )}

            {historyQuery.isError && (

                <div role="alert" className="space-y-2 text-red-500">

                    <p>
                        {getApiErrorMessage(historyQuery.error)}
                    </p>

                    <button
                        type="button"
                        className={buttonClass}
                        onClick={resetPage}
                    >
                        Return to first page
                    </button>

                </div>

            )}

            {history && !historyQuery.isError && (

                <>

                    <p className="text-sm">
                        Total remittances: {history.count}
                    </p>

                    <div className="overflow-x-auto rounded-lg border border-slate-500/30">

                        <table className="w-full whitespace-nowrap text-left text-sm">

                            <thead className={
                                darkMode ? 'bg-slate-800' : 'bg-slate-100'
                            }>

                                <tr>
                                    {[
                                        'Number',
                                        'Date',
                                        'Direction',
                                        'Partner',
                                        'Sender',
                                        'Receiver',
                                        'Principal',
                                        'Payout',
                                        'Status',
                                        'Details',
                                    ].map(label => (

                                        <th key={label} className="px-4 py-3 font-semibold">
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

                                        <td className="px-4 py-3 font-semibold">
                                            {item.number}
                                        </td>

                                        <td className="px-4 py-3">
                                            {item.business_date}
                                        </td>

                                        <td className="px-4 py-3">
                                            <span className={
                                                item.direction === 'incoming'
                                                    ? 'font-semibold text-emerald-600'
                                                    : 'font-semibold text-blue-500'
                                            }>
                                                {item.direction.toUpperCase()}
                                            </span>
                                        </td>

                                        <td className="px-4 py-3">
                                            {item.partner_name}
                                        </td>

                                        <td className="px-4 py-3">
                                            {item.sender_name}
                                        </td>

                                        <td className="px-4 py-3">
                                            {item.receiver_name}
                                        </td>

                                        <td className="px-4 py-3">
                                            {item.amount} {item.currency_code}
                                        </td>

                                        <td className="px-4 py-3">
                                            {item.payout_amount} {item.currency_code}
                                        </td>

                                        <td className="px-4 py-3">

                                            <span className={
                                                item.status === 'paid'
                                                    ? 'font-semibold text-emerald-600'
                                                    : item.status === 'cancelled'
                                                        ? 'font-semibold text-red-500'
                                                        : 'font-semibold text-amber-600'
                                            }>
                                                {item.status.toUpperCase()}
                                            </span>

                                        </td>

                                        <td className="px-4 py-3">

                                            <button
                                                type="button"
                                                className={buttonClass}
                                                onClick={() => setSelectedId(item.id)}
                                            >
                                                View
                                            </button>

                                        </td>

                                    </tr>

                                ))}

                                {history.results.length === 0 && (

                                    <tr>
                                        <td
                                            colSpan={10}
                                            className="p-8 text-center"
                                        >
                                            No remittances found.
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
                            disabled={!history.has_previous || historyQuery.isFetching}
                            onClick={() => {
                                setSelectedId(0);
                                setPage(value => Math.max(1, value - 1));
                            }}
                        >
                            Previous
                        </button>

                        <span className="text-sm">
                            Page {history.page} of {history.total_pages}
                        </span>

                        <button
                            type="button"
                            className={buttonClass}
                            disabled={!history.has_next || historyQuery.isFetching}
                            onClick={() => {
                                setSelectedId(0);
                                setPage(value => value + 1);
                            }}
                        >
                            Next
                        </button>

                    </div>

                </>

            )}

            {selectedId > 0 && (

                <div className="space-y-5 rounded-xl border border-slate-500/40 p-5">

                    <div className="flex items-center justify-between gap-3">

                        <h3 className="text-lg font-bold">
                            Remittance details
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
                        <p role="status">Loading details...</p>
                    )}

                    {detailQuery.isError && (
                        <p role="alert" className="text-red-500">
                            {getApiErrorMessage(detailQuery.error)}
                        </p>
                    )}

                    {detailQuery.data && !detailQuery.isError && (

                        <>
                            <RemittanceDetailPanel
                                detail={detailQuery.data}
                                darkMode={darkMode}
                            />

                            <RemittanceActions
                                key={detailQuery.data.id}
                                detail={detailQuery.data}
                                darkMode={darkMode}
                            />
                        </>

                    )}

                </div>

            )}

        </div>
    );
}

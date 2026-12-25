import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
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

    const {
        t,
        direction: layoutDirection,
        date,
        status: statusLabel,
        errorText,
    } = useExchangeLocalization();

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
        <div className="space-y-5" dir={layoutDirection}>

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">
                    {t('remittance.read.history')}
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
                    {t('remittance.read.refresh')}
                </button>

            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">

                <label className="space-y-2">

                    <span>{t('remittance.read.direction')}</span>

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
                        <option value="">{t('remittance.read.allDirections')}</option>
                        <option value="incoming">{t('remittance.read.incoming')}</option>
                        <option value="outgoing">{t('remittance.read.outgoing')}</option>
                    </select>

                </label>

                <label className="space-y-2">

                    <span>{t('remittance.read.status')}</span>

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
                        <option value="">{t('remittance.read.allStatuses')}</option>
                        <option value="pending">{t('remittance.read.pending')}</option>
                        <option value="paid">{t('remittance.read.paid')}</option>
                        <option value="cancelled">{t('remittance.read.cancelled')}</option>
                    </select>

                </label>

                <label className="space-y-2">

                    <span>{t('remittance.read.fromDate')}</span>

                    <input
                        type="date"
                        dir="ltr"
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

                    <span>{t('remittance.read.toDate')}</span>

                    <input
                        type="date"
                        dir="ltr"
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

                    <span>{t('remittance.read.rowsPerPage')}</span>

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

                    <span>{t('remittance.read.searchRemittances')}</span>

                    <input
                        className={inputClass}
                        value={search}
                        maxLength={100}
                        placeholder={t('remittance.read.searchPlaceholder')}
                        onChange={event => setSearch(event.target.value)}
                    />

                </label>

                <button
                    type="submit"
                    className="rounded-lg bg-primary px-4 py-2 text-white"
                >
                    {t('remittance.read.search')}
                </button>

                <button
                    type="button"
                    className={buttonClass}
                    onClick={resetFilters}
                >
                    {t('remittance.read.resetFilters')}
                </button>

            </form>

            {historyQuery.isPending && (
                <p role="status">{t('remittance.read.loading')}</p>
            )}

            {historyQuery.isError && (

                <div role="alert" className="space-y-2 text-red-500">

                    <p>
                        {errorText(getApiErrorMessage(historyQuery.error))}
                    </p>

                    <button
                        type="button"
                        className={buttonClass}
                        onClick={resetPage}
                    >
                        {t('remittance.read.firstPage')}
                    </button>

                </div>

            )}

            {history && !historyQuery.isError && (

                <>

                    <p className="text-sm">
                        {t('remittance.read.total', { count: history.count })}
                    </p>

                    <div className="overflow-x-auto rounded-lg border border-slate-500/30">

                        <table className="w-full whitespace-nowrap text-start text-sm">

                            <thead className={
                                darkMode ? 'bg-slate-800' : 'bg-slate-100'
                            }>

                                <tr>
                                    {[
                                        'remittance.read.number',
                                        'remittance.read.date',
                                        'remittance.read.direction',
                                        'remittance.read.partner',
                                        'remittance.read.sender',
                                        'remittance.read.receiver',
                                        'remittance.read.principal',
                                        'remittance.read.payout',
                                        'remittance.read.status',
                                        'remittance.read.details',
                                    ].map(label => (

                                        <th key={label} className="px-4 py-3 font-semibold">
                                            {t(label)}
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
                                            {date(item.business_date)}
                                        </td>

                                        <td className="px-4 py-3">
                                            <span className={
                                                item.direction === 'incoming'
                                                    ? 'font-semibold text-emerald-600'
                                                    : 'font-semibold text-blue-500'
                                            }>
                                                {statusLabel(item.direction)}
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
                                            <bdi dir="ltr">{item.amount} {item.currency_code}</bdi>
                                        </td>

                                        <td className="px-4 py-3">
                                            <bdi dir="ltr">{item.payout_amount} {item.currency_code}</bdi>
                                        </td>

                                        <td className="px-4 py-3">

                                            <span className={
                                                item.status === 'paid'
                                                    ? 'font-semibold text-emerald-600'
                                                    : item.status === 'cancelled'
                                                        ? 'font-semibold text-red-500'
                                                        : 'font-semibold text-amber-600'
                                            }>
                                                {statusLabel(item.status)}
                                            </span>

                                        </td>

                                        <td className="px-4 py-3">

                                            <button
                                                type="button"
                                                className={buttonClass}
                                                onClick={() => setSelectedId(item.id)}
                                            >
                                                {t('remittance.read.view')}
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
                                            {t('remittance.read.empty')}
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
                            {t('remittance.read.previous')}
                        </button>

                        <span className="text-sm">
                            {t('remittance.read.pagination', {
                                page: history.page,
                                totalPages: history.total_pages,
                            })}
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
                            {t('remittance.read.next')}
                        </button>

                    </div>

                </>

            )}

            {selectedId > 0 && (

                <div className="space-y-5 rounded-xl border border-slate-500/40 p-5">

                    <div className="flex items-center justify-between gap-3">

                        <h3 className="text-lg font-bold">
                            {t('remittance.read.detailTitle')}
                        </h3>

                        <button
                            type="button"
                            className={buttonClass}
                            onClick={() => setSelectedId(0)}
                        >
                            {t('remittance.read.close')}
                        </button>

                    </div>

                    {detailQuery.isPending && (
                        <p role="status">{t('remittance.read.loadingDetails')}</p>
                    )}

                    {detailQuery.isError && (
                        <p role="alert" className="text-red-500">
                            {errorText(getApiErrorMessage(detailQuery.error))}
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

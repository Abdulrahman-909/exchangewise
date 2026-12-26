import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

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
    const { t, direction, date, dateTime, status, errorText } = useExchangeLocalization();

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
        <section className="space-y-5" dir={direction}>

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">
                    {t('exchangeTx.history')}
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
                    {t('exchangeTx.refresh')}
                </button>

            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">

                <label className="space-y-2">

                    <span>{t('exchangeTx.transactionType')}</span>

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
                        <option value="">{t('exchangeTx.allTransactions')}</option>
                        <option value="buy">{t('exchangeTx.buy')}</option>
                        <option value="sell">{t('exchangeTx.sell')}</option>
                    </select>

                </label>

                <label className="space-y-2">

                    <span>{t('exchangeTx.fromDate')}</span>

                    <input
                        type="date"
                        dir="ltr"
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

                    <span>{t('exchangeTx.toDate')}</span>

                    <input
                        type="date"
                        dir="ltr"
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

                    <span>{t('exchangeTx.rowsPerPage')}</span>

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

                    <span>{t('exchangeTx.transactionReference')}</span>

                    <input
                        className={inputClass}
                        dir="ltr"
                        value={reference}
                        maxLength={36}
                        placeholder={t('exchangeTx.enterReference')}
                        onChange={event =>
                            setReference(event.target.value)
                        }
                    />

                </label>

                <button
                    type="submit"
                    className={buttonClass}
                >
                    {t('exchangeTx.search')}
                </button>

                <button
                    type="button"
                    className={buttonClass}
                    onClick={resetFilters}
                >
                    {t('exchangeTx.resetFilters')}
                </button>

            </form>

            {historyQuery.isPending && (
                <p>{t('exchangeTx.loading')}</p>
            )}

            {historyQuery.isError && (
                <div role="alert" className="space-y-2 text-red-500">

                    <p>
                        {errorText(getApiErrorMessage(historyQuery.error))}
                    </p>

                    <button
                        type="button"
                        className={buttonClass}
                        onClick={() => setPage(1)}
                    >
                        {t('exchangeTx.firstPage')}
                    </button>

                </div>
            )}

            {history && !historyQuery.isError && (

                <>

                    <p className="text-sm">
                        {t('exchangeTx.total', { count: history.count })}
                    </p>

                    <div className="overflow-x-auto rounded-lg border border-slate-500/30">

                        <table className="w-full whitespace-nowrap text-start text-sm">

                            <thead className={
                                darkMode
                                    ? 'bg-slate-800'
                                    : 'bg-slate-100'
                            }>

                                <tr>

                                    {[
                                        t('exchangeTx.id'),
                                        t('exchangeTx.date'),
                                        t('exchangeTx.register'),
                                        t('exchangeTx.type'),
                                        t('exchangeTx.baseAmount'),
                                        t('exchangeTx.quoteAmount'),
                                        t('exchangeTx.rate'),
                                        t('exchangeTx.operator'),
                                        t('exchangeTx.details'),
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
                                            {date(item.business_date)}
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
                                                {status(item.transaction_type)}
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
                                                {t('exchangeTx.view')}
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
                                            {t('exchangeTx.empty')}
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
                            {t('exchangeTx.previous')}
                        </button>

                        <span className="text-sm">
                            {t('exchangeTx.pageOf', { page: history.page, total: history.total_pages })}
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
                            {t('exchangeTx.next')}
                        </button>

                    </div>

                </>

            )}

            {selectedId > 0 && (

                <div className="space-y-4 rounded-xl border border-slate-500/40 p-5">

                    <div className="flex items-center justify-between">

                        <h3 className="text-lg font-bold">
                            {t('exchangeTx.transactionNumber', { id: selectedId })}
                        </h3>

                        <button
                            type="button"
                            className={buttonClass}
                            onClick={() => setSelectedId(0)}
                        >
                            {t('exchangeTx.close')}
                        </button>

                    </div>

                    {detailQuery.isPending && (
                        <p>{t('exchangeTx.loadingDetails')}</p>
                    )}

                    {detailQuery.isError && (
                        <p role="alert" className="text-red-500">
                            {errorText(getApiErrorMessage(detailQuery.error))}
                        </p>
                    )}

                    {detail && !detailQuery.isError && (

                        <dl className="grid gap-4 sm:grid-cols-2">

                            {[
                                [t('exchangeTx.type'), status(detail.transaction_type)],
                                [t('exchangeTx.register'), detail.register_code],
                                [t('exchangeTx.session'), `#${detail.session_id}`],
                                [t('exchangeTx.businessDate'), date(detail.business_date)],
                                [
                                    t('exchangeTx.baseAmount'),
                                    `${formatMoney(detail.base_amount)} ${detail.base_currency}`,
                                ],
                                [
                                    t('exchangeTx.quoteAmount'),
                                    `${formatMoney(detail.quote_amount)} ${detail.quote_currency}`,
                                ],
                                [
                                    t('exchangeTx.appliedRate'),
                                    t('exchangeTx.rateDetail', { rate: detail.applied_rate, quantity: detail.unit_quantity, currency: detail.base_currency }),
                                ],
                                [t('exchangeTx.operator'), detail.created_by],
                                [t('exchangeTx.incomingMovement'), `#${detail.incoming_movement_id}`],
                                [t('exchangeTx.outgoingMovement'), `#${detail.outgoing_movement_id}`],
                                [t('exchangeTx.incomingJournal'), detail.incoming_journal_number],
                                [t('exchangeTx.outgoingJournal'), detail.outgoing_journal_number],
                                [t('exchangeTx.recordedAt'), dateTime(detail.created_at)],
                                [t('exchangeTx.reference'), detail.reference],
                                [t('exchangeTx.notes'), detail.notes || '-'],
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

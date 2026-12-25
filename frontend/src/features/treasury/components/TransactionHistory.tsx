import { useState } from 'react';
import type { FormEvent } from 'react';
import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

import {
    History,
    RefreshCw,
    ChevronLeft,
    ChevronRight,
    Eye,
    X,
} from 'lucide-react';

import {
    useCashRegisters,
    useRegisterAccounts,
    useCashTransactions,
    useCashTransaction,
    useTreasuryPermissions,
} from '../../../hooks/useTreasury';

import { formatMoney } from '../../../lib/treasuryMoney';
import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    CashTransactionFilters,
    CashTransactionType,
} from '../../../types/treasury';


interface Props {
    darkMode: boolean;
}


const transactionLabels: Record<CashTransactionType, string> = {
    cash_in: 'treasury.history.cashIn',
    cash_out: 'treasury.history.cashOut',
    transfer: 'treasury.history.transfer',
};


const initialFilters: CashTransactionFilters = {
    page: 1,
    page_size: 25,
};


export default function TransactionHistory({
    darkMode,
}: Props) {

    const {
        t,
        language,
        direction,
        date,
        dateTime,
        errorText,
    } = useExchangeLocalization();

    const permissions = useTreasuryPermissions();

    const registers = useCashRegisters({
        include_inactive: true,
    });

    const accounts = useRegisterAccounts({
        include_inactive: true,
    });

    const [registerId, setRegisterId] = useState('');
    const [currencyId, setCurrencyId] = useState('');
    const [transactionType, setTransactionType] = useState('');
    const [dateFrom, setDateFrom] = useState('');
    const [dateTo, setDateTo] = useState('');

    const [filters, setFilters] =
        useState<CashTransactionFilters>(initialFilters);

    const [selectedId, setSelectedId] = useState(0);
    const [filterError, setFilterError] = useState('');

    const transactions = useCashTransactions(filters);

    const detail = useCashTransaction(selectedId);

    const result = transactions.data;

    const currencies = Array.from(
        new Map(
            (accounts.data ?? []).map(account => [
                account.currency_id,
                account.currency,
            ] as const),
        ).entries(),
    ).sort((a, b) => a[1].localeCompare(b[1]));


    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const mutedClass = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    const dividerClass = darkMode
        ? 'divide-slate-700'
        : 'divide-slate-200';

    const inputClass =
        `w-full rounded-lg border px-3 py-2.5 text-sm ${
            darkMode
                ? 'border-slate-700 bg-slate-800 text-white'
                : 'border-slate-300 bg-white text-slate-900'
        }`;

    const buttonClass =
        'inline-flex items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50';

    const secondaryButton =
        `inline-flex items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm disabled:opacity-50 ${panelClass}`;


    function applyFilters(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        setFilterError('');

        if (dateFrom && dateTo && dateFrom > dateTo) {

            setFilterError(
                'Start date cannot be later than end date.'
            );

            return;
        }

        setSelectedId(0);

        setFilters({
            page: 1,
            page_size: filters.page_size ?? 25,

            ...(registerId
                ? { register_id: Number(registerId) }
                : {}),

            ...(currencyId
                ? { currency_id: Number(currencyId) }
                : {}),

            ...(transactionType
                ? {
                    transaction_type:
                        transactionType as CashTransactionType,
                  }
                : {}),

            ...(dateFrom
                ? { date_from: dateFrom }
                : {}),

            ...(dateTo
                ? { date_to: dateTo }
                : {}),
        });
    }


    function resetFilters() {

        setRegisterId('');
        setCurrencyId('');
        setTransactionType('');
        setDateFrom('');
        setDateTo('');
        setSelectedId(0);
        setFilterError('');
        setFilters({ ...initialFilters });
    }


    function changePage(page: number) {

        if (
            page < 1 ||
            transactions.isFetching
        ) {
            return;
        }

        setSelectedId(0);

        setFilters(previous => ({
            ...previous,
            page,
        }));
    }


    async function refresh() {

        await Promise.all([
            registers.refetch(),
            accounts.refetch(),
            transactions.refetch(),
            ...(selectedId > 0
                ? [detail.refetch()]
                : []),
        ]);
    }


    if (!permissions.canView) {
        return null;
    }


    return (

        <section
            dir={direction}
            className={`space-y-5 rounded-2xl border p-6 ${panelClass}`}
        >

            <div className="flex flex-wrap items-center justify-between gap-3">

                <div className="flex items-center gap-3">

                    <History
                        size={24}
                        className="text-primary"
                    />

                    <div>

                        <h2 className="text-lg font-bold">
                            {t('treasury.history.title')}
                        </h2>

                        <p className={`mt-1 text-sm ${mutedClass}`}>
                            {t('treasury.history.description')}
                        </p>

                    </div>

                </div>

                <button
                    type="button"
                    disabled={transactions.isFetching}
                    onClick={() => void refresh()}
                    className={secondaryButton}
                >

                    <RefreshCw
                        size={16}
                        className={
                            transactions.isFetching
                                ? 'animate-spin'
                                : ''
                        }
                    />

                    {t('treasury.history.refresh')}

                </button>

            </div>


            <form
                onSubmit={applyFilters}
                className={`space-y-4 rounded-xl border p-4 ${panelClass}`}
            >

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.history.register')}</span>

                        <select
                            value={registerId}
                            className={inputClass}
                            onChange={event =>
                                setRegisterId(event.target.value)
                            }
                        >

                            <option value="">
                                {t('treasury.history.allRegisters')}
                            </option>

                            {(registers.data ?? []).map(register => (

                                <option
                                    key={register.id}
                                    value={register.id}
                                >

                                    {register.code}
                                    {' - '}
                                    {language === 'fa'
                                        ? register.name_fa || register.name_en
                                        : register.name_en || register.name_fa}

                                    {!register.is_active
                                        ? ' (' + t('treasury.history.inactive') + ')'
                                        : ''}

                                </option>

                            ))}

                        </select>

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.history.currency')}</span>

                        <select
                            value={currencyId}
                            className={inputClass}
                            onChange={event =>
                                setCurrencyId(event.target.value)
                            }
                        >

                            <option value="">
                                {t('treasury.history.allCurrencies')}
                            </option>

                            {currencies.map(([id, code]) => (

                                <option key={id} value={id}>
                                    {code}
                                </option>

                            ))}

                        </select>

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.history.transactionType')}</span>

                        <select
                            value={transactionType}
                            className={inputClass}
                            onChange={event =>
                                setTransactionType(event.target.value)
                            }
                        >

                            <option value="">{t('treasury.history.allTypes')}</option>
                            <option value="cash_in">{t('treasury.history.cashIn')}</option>
                            <option value="cash_out">{t('treasury.history.cashOut')}</option>
                            <option value="transfer">{t('treasury.history.transfer')}</option>

                        </select>

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.history.fromDate')}</span>

                        <input
                            type="date"
                            dir="ltr"
                            value={dateFrom}
                            className={inputClass}
                            onChange={event =>
                                setDateFrom(event.target.value)
                            }
                        />

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.history.toDate')}</span>

                        <input
                            type="date"
                            dir="ltr"
                            value={dateTo}
                            className={inputClass}
                            onChange={event =>
                                setDateTo(event.target.value)
                            }
                        />

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.history.pageSize')}</span>

                        <select
                            value={filters.page_size ?? 25}
                            className={inputClass}
                            onChange={event => {

                                setSelectedId(0);

                                setFilters(previous => ({
                                    ...previous,
                                    page: 1,
                                    page_size: Number(event.target.value),
                                }));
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


                {filterError && (

                    <p role="alert" className="text-sm text-red-500">
                        {t('treasury.history.invalidDate')}
                    </p>

                )}


                {(registers.isError || accounts.isError) && (

                    <p role="alert" className="text-sm text-amber-600">
                        {t('treasury.history.filterLoadError')}
                    </p>

                )}


                <div className="flex flex-wrap gap-3">

                    <button
                        type="submit"
                        className={buttonClass}
                    >
                        {t('treasury.history.apply')}
                    </button>

                    <button
                        type="button"
                        onClick={resetFilters}
                        className={secondaryButton}
                    >
                        {t('treasury.history.reset')}
                    </button>

                </div>

            </form>


            {transactions.isPending && (

                <p role="status" className={`text-sm ${mutedClass}`}>
                    {t('treasury.history.loading')}
                </p>

            )}


            {transactions.isError && (

                <div
                    role="alert"
                    className="space-y-3 rounded-lg bg-red-500/10 p-4 text-sm text-red-500"
                >

                    <p>
                        {errorText(getApiErrorMessage(transactions.error))}
                    </p>

                    <button
                        type="button"
                        onClick={() => changePage(1)}
                        disabled={transactions.isFetching}
                        className={secondaryButton}
                    >
                        {t('treasury.history.firstPage')}
                    </button>

                </div>

            )}


            {transactions.isSuccess && !transactions.isError && result && (

                <>

                    <p className={`text-sm ${mutedClass}`}>

                        {t('treasury.history.total', { count: result.count })}

                        {transactions.isFetching
                            ? t('treasury.history.refreshing')
                            : ''}

                    </p>


                    {result.results.length === 0 ? (

                        <p className={`rounded-lg border p-5 text-center text-sm ${panelClass} ${mutedClass}`}>
                            {t('treasury.history.empty')}
                        </p>

                    ) : (

                        <div className="overflow-x-auto">

                            <table className="w-full whitespace-nowrap text-sm">

                                <thead className={mutedClass}>

                                    <tr>

                                        {[
                                            'treasury.history.date',
                                            'treasury.history.operation',
                                            'treasury.history.source',
                                            'treasury.history.destination',
                                            'treasury.history.amount',
                                            'treasury.history.journal',
                                            'treasury.history.recordedBy',
                                            'treasury.history.details',
                                        ].map(label => (

                                            <th
                                                key={label}
                                                scope="col"
                                                className="px-4 py-3 text-start font-medium"
                                            >
                                                {t(label)}
                                            </th>

                                        ))}

                                    </tr>

                                </thead>

                                <tbody className={`divide-y ${dividerClass}`}>

                                    {result.results.map(item => (

                                        <tr key={item.id}>

                                            <td className="px-4 py-3">
                                                {date(item.transaction_date)}
                                            </td>

                                            <td className="px-4 py-3">

                                                <span className={`font-medium ${
                                                    item.transaction_type === 'cash_in'
                                                        ? 'text-emerald-600'
                                                        : item.transaction_type === 'cash_out'
                                                            ? 'text-red-500'
                                                            : 'text-blue-500'
                                                }`}>

                                                    {t(transactionLabels[item.transaction_type])}

                                                </span>

                                            </td>

                                            <td className="px-4 py-3">
                                                {item.source_register_code ?? '-'}
                                            </td>

                                            <td className="px-4 py-3">
                                                {item.destination_register_code ?? '-'}
                                            </td>

                                            <td
                                                dir="ltr"
                                                className="px-4 py-3 font-semibold tabular-nums"
                                            >
                                                {formatMoney(item.amount)}
                                                {' '}{item.currency}
                                            </td>

                                            <td className="px-4 py-3">
                                                {item.journal_entry_number}
                                            </td>

                                            <td className="px-4 py-3">
                                                {item.created_by}
                                            </td>

                                            <td className="px-4 py-3">

                                                <button
                                                    type="button"
                                                    aria-label={t('treasury.history.viewTransaction', { id: item.id })}
                                                    className={secondaryButton}
                                                    onClick={() =>
                                                        setSelectedId(item.id)
                                                    }
                                                >

                                                    <Eye size={16} />

                                                    {t('treasury.history.view')}

                                                </button>

                                            </td>

                                        </tr>

                                    ))}

                                </tbody>

                            </table>

                        </div>

                    )}


                    <div className="flex flex-wrap items-center justify-between gap-3">

                        <p className={`text-sm ${mutedClass}`}>

                            {t('treasury.history.page', {
                                page: result.page,
                                total: Math.max(1, result.total_pages),
                            })}

                        </p>

                        <div className="flex gap-2">

                            <button
                                type="button"
                                disabled={
                                    !result.has_previous ||
                                    transactions.isFetching
                                }
                                className={secondaryButton}
                                onClick={() =>
                                    changePage(result.page - 1)
                                }
                            >

                                <ChevronLeft size={16} className={direction === 'rtl' ? 'rotate-180' : ''} />

                                {t('treasury.history.previous')}

                            </button>

                            <button
                                type="button"
                                disabled={
                                    !result.has_next ||
                                    transactions.isFetching
                                }
                                className={secondaryButton}
                                onClick={() =>
                                    changePage(result.page + 1)
                                }
                            >

                                {t('treasury.history.next')}

                                <ChevronRight size={16} className={direction === 'rtl' ? 'rotate-180' : ''} />

                            </button>

                        </div>

                    </div>

                </>

            )}


            {selectedId > 0 && (

                <section
                    aria-label={t('treasury.history.detailRegion')}
                    className={`space-y-4 rounded-xl border p-5 ${panelClass}`}
                >

                    <div className="flex items-center justify-between gap-3">

                        <h3 className="font-bold">
                            {t('treasury.history.detailTitle', { id: selectedId })}
                        </h3>

                        <button
                            type="button"
                            aria-label={t('treasury.history.closeDetails')}
                            className={secondaryButton}
                            onClick={() => setSelectedId(0)}
                        >

                            <X size={18} />

                        </button>

                    </div>


                    {detail.isPending && (

                        <p role="status" className={mutedClass}>
                            {t('treasury.history.loadingDetail')}
                        </p>

                    )}


                    {detail.isError && (

                        <p role="alert" className="text-sm text-red-500">
                            {errorText(getApiErrorMessage(detail.error))}
                        </p>

                    )}


                    {detail.isSuccess && !detail.isError && (

                        <>

                            <dl className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

                                {([
                                    ['treasury.history.reference', detail.data.reference],
                                    ['treasury.history.operation', t(transactionLabels[detail.data.transaction_type])],
                                    ['treasury.history.businessDate', date(detail.data.transaction_date)],
                                    ['treasury.history.amount', `${formatMoney(detail.data.amount)} ${detail.data.currency}`],
                                    ['treasury.history.sourceRegister', detail.data.source_register_code ?? '-'],
                                    ['treasury.history.destinationRegister', detail.data.destination_register_code ?? '-'],
                                    ['treasury.history.sourceSession', detail.data.source_session_id ?? '-'],
                                    ['treasury.history.destinationSession', detail.data.destination_session_id ?? '-'],
                                    ['treasury.history.sourceAccount', detail.data.source_account_id ?? '-'],
                                    ['treasury.history.destinationAccount', detail.data.destination_account_id ?? '-'],
                                    ['treasury.history.journalNumber', detail.data.journal_entry_number],
                                    ['treasury.history.journalId', detail.data.journal_entry_id],
                                    ['treasury.history.recordedBy', detail.data.created_by],
                                    ['treasury.history.recordedAt', dateTime(detail.data.created_at)],
                                ] as const).map(([label, value]) => (

                                    <div key={label}>

                                        <dt className={`text-xs ${mutedClass}`}>
                                            {t(label)}
                                        </dt>

                                        <dd dir="auto" className="mt-1 break-all text-sm font-medium">
                                            {value}
                                        </dd>

                                    </div>

                                ))}

                            </dl>


                            <div>

                                <p className={`text-xs ${mutedClass}`}>
                                    {t('treasury.history.detailDescription')}
                                </p>

                                <p className="mt-2 whitespace-pre-wrap break-words text-sm">
                                    {detail.data.description}
                                </p>

                            </div>


                            <p className={`text-xs ${mutedClass}`}>
                                {t('treasury.history.readOnly')}
                            </p>

                        </>

                    )}

                </section>

            )}

        </section>

    );
}

import { useState } from 'react';
import type { FormEvent } from 'react';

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
    cash_in: 'Cash In',
    cash_out: 'Cash Out',
    transfer: 'Transfer',
};


const initialFilters: CashTransactionFilters = {
    page: 1,
    page_size: 25,
};


export default function TransactionHistory({
    darkMode,
}: Props) {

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
                            Transaction History
                        </h2>

                        <p className={`mt-1 text-sm ${mutedClass}`}>
                            Review recorded cash movements and journal references.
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

                    Refresh

                </button>

            </div>


            <form
                onSubmit={applyFilters}
                className={`space-y-4 rounded-xl border p-4 ${panelClass}`}
            >

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

                    <label className="space-y-1 text-sm">

                        <span>Cash register</span>

                        <select
                            value={registerId}
                            className={inputClass}
                            onChange={event =>
                                setRegisterId(event.target.value)
                            }
                        >

                            <option value="">
                                All registers
                            </option>

                            {(registers.data ?? []).map(register => (

                                <option
                                    key={register.id}
                                    value={register.id}
                                >

                                    {register.code}
                                    {' - '}
                                    {register.name_en}

                                    {!register.is_active
                                        ? ' (Inactive)'
                                        : ''}

                                </option>

                            ))}

                        </select>

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>Currency</span>

                        <select
                            value={currencyId}
                            className={inputClass}
                            onChange={event =>
                                setCurrencyId(event.target.value)
                            }
                        >

                            <option value="">
                                All currencies
                            </option>

                            {currencies.map(([id, code]) => (

                                <option key={id} value={id}>
                                    {code}
                                </option>

                            ))}

                        </select>

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>Transaction type</span>

                        <select
                            value={transactionType}
                            className={inputClass}
                            onChange={event =>
                                setTransactionType(event.target.value)
                            }
                        >

                            <option value="">All types</option>
                            <option value="cash_in">Cash In</option>
                            <option value="cash_out">Cash Out</option>
                            <option value="transfer">Transfer</option>

                        </select>

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>From date</span>

                        <input
                            type="date"
                            value={dateFrom}
                            className={inputClass}
                            onChange={event =>
                                setDateFrom(event.target.value)
                            }
                        />

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>To date</span>

                        <input
                            type="date"
                            value={dateTo}
                            className={inputClass}
                            onChange={event =>
                                setDateTo(event.target.value)
                            }
                        />

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>Results per page</span>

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
                        {filterError}
                    </p>

                )}


                {(registers.isError || accounts.isError) && (

                    <p role="alert" className="text-sm text-amber-600">
                        Some filter options could not be loaded.
                        Refresh to try again.
                    </p>

                )}


                <div className="flex flex-wrap gap-3">

                    <button
                        type="submit"
                        className={buttonClass}
                    >
                        Apply Filters
                    </button>

                    <button
                        type="button"
                        onClick={resetFilters}
                        className={secondaryButton}
                    >
                        Reset Filters
                    </button>

                </div>

            </form>


            {transactions.isPending && (

                <p role="status" className={`text-sm ${mutedClass}`}>
                    Loading transaction history...
                </p>

            )}


            {transactions.isError && (

                <div
                    role="alert"
                    className="space-y-3 rounded-lg bg-red-500/10 p-4 text-sm text-red-500"
                >

                    <p>
                        {getApiErrorMessage(transactions.error)}
                    </p>

                    <button
                        type="button"
                        onClick={() => changePage(1)}
                        disabled={transactions.isFetching}
                        className={secondaryButton}
                    >
                        Return to first page
                    </button>

                </div>

            )}


            {transactions.isSuccess && !transactions.isError && result && (

                <>

                    <p className={`text-sm ${mutedClass}`}>

                        {result.count} transaction(s) found

                        {transactions.isFetching
                            ? ' - Refreshing...'
                            : ''}

                    </p>


                    {result.results.length === 0 ? (

                        <p className={`rounded-lg border p-5 text-center text-sm ${panelClass} ${mutedClass}`}>
                            No transactions match the selected filters.
                        </p>

                    ) : (

                        <div className="overflow-x-auto">

                            <table className="w-full whitespace-nowrap text-sm">

                                <thead className={mutedClass}>

                                    <tr>

                                        {[
                                            'Date',
                                            'Operation',
                                            'Source',
                                            'Destination',
                                            'Amount',
                                            'Journal',
                                            'Recorded by',
                                            'Details',
                                        ].map(label => (

                                            <th
                                                key={label}
                                                scope="col"
                                                className="px-4 py-3 text-start font-medium"
                                            >
                                                {label}
                                            </th>

                                        ))}

                                    </tr>

                                </thead>

                                <tbody className={`divide-y ${dividerClass}`}>

                                    {result.results.map(item => (

                                        <tr key={item.id}>

                                            <td className="px-4 py-3">
                                                {item.transaction_date}
                                            </td>

                                            <td className="px-4 py-3">

                                                <span className={`font-medium ${
                                                    item.transaction_type === 'cash_in'
                                                        ? 'text-emerald-600'
                                                        : item.transaction_type === 'cash_out'
                                                            ? 'text-red-500'
                                                            : 'text-blue-500'
                                                }`}>

                                                    {transactionLabels[item.transaction_type]}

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
                                                    aria-label={`View transaction ${item.id}`}
                                                    className={secondaryButton}
                                                    onClick={() =>
                                                        setSelectedId(item.id)
                                                    }
                                                >

                                                    <Eye size={16} />

                                                    View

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

                            Page {result.page} of {Math.max(1, result.total_pages)}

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

                                <ChevronLeft size={16} />

                                Previous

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

                                Next

                                <ChevronRight size={16} />

                            </button>

                        </div>

                    </div>

                </>

            )}


            {selectedId > 0 && (

                <section
                    aria-label="Transaction details"
                    className={`space-y-4 rounded-xl border p-5 ${panelClass}`}
                >

                    <div className="flex items-center justify-between gap-3">

                        <h3 className="font-bold">
                            Transaction #{selectedId}
                        </h3>

                        <button
                            type="button"
                            aria-label="Close transaction details"
                            className={secondaryButton}
                            onClick={() => setSelectedId(0)}
                        >

                            <X size={18} />

                        </button>

                    </div>


                    {detail.isPending && (

                        <p role="status" className={mutedClass}>
                            Loading transaction details...
                        </p>

                    )}


                    {detail.isError && (

                        <p role="alert" className="text-sm text-red-500">
                            {getApiErrorMessage(detail.error)}
                        </p>

                    )}


                    {detail.isSuccess && !detail.isError && (

                        <>

                            <dl className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

                                {[
                                    ['Reference', detail.data.reference],
                                    ['Operation', transactionLabels[detail.data.transaction_type]],
                                    ['Business date', detail.data.transaction_date],
                                    ['Amount', `${formatMoney(detail.data.amount)} ${detail.data.currency}`],
                                    ['Source register', detail.data.source_register_code ?? '-'],
                                    ['Destination register', detail.data.destination_register_code ?? '-'],
                                    ['Source session', detail.data.source_session_id ?? '-'],
                                    ['Destination session', detail.data.destination_session_id ?? '-'],
                                    ['Source register account ID', detail.data.source_account_id ?? '-'],
                                    ['Destination register account ID', detail.data.destination_account_id ?? '-'],
                                    ['Journal number', detail.data.journal_entry_number],
                                    ['Journal ID', detail.data.journal_entry_id],
                                    ['Recorded by', detail.data.created_by],
                                    ['Recorded at (Kabul)', new Date(detail.data.created_at).toLocaleString(
                                        'en-GB',
                                        { timeZone: 'Asia/Kabul' },
                                    )],
                                ].map(([label, value]) => (

                                    <div key={label}>

                                        <dt className={`text-xs ${mutedClass}`}>
                                            {label}
                                        </dt>

                                        <dd className="mt-1 break-all text-sm font-medium">
                                            {value}
                                        </dd>

                                    </div>

                                ))}

                            </dl>


                            <div>

                                <p className={`text-xs ${mutedClass}`}>
                                    Description
                                </p>

                                <p className="mt-2 whitespace-pre-wrap break-words text-sm">
                                    {detail.data.description}
                                </p>

                            </div>


                            <p className={`text-xs ${mutedClass}`}>
                                Recorded transactions are read-only.
                            </p>

                        </>

                    )}

                </section>

            )}

        </section>

    );
}

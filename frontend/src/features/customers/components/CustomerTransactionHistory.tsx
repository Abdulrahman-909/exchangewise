import { useState } from 'react';

import {
    useCustomerTransactions,
    useCustomerPermissions,
} from '../../../hooks/useCustomers';

import { formatMoney } from '../../../lib/treasuryMoney';
import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    CustomerOperation,
} from '../../../types/customers';


interface Props {
    accountId: number;
    darkMode: boolean;
    locked: boolean;
    onReverse: (id: number) => void;
}


const operationLabels: Record<CustomerOperation, string> = {

    deposit: 'Deposit',

    withdrawal: 'Withdrawal',

    loan: 'Loan',

    repayment: 'Repayment',

    reversal: 'Reversal',
};


export default function CustomerTransactionHistory({
    accountId,
    darkMode,
    locked,
    onReverse,
}: Props) {

    const { canManage } = useCustomerPermissions();

    const [operation, setOperation] =
        useState<CustomerOperation | ''>('');

    const [dateFrom, setDateFrom] = useState('');

    const [dateTo, setDateTo] = useState('');

    const [page, setPage] = useState(1);

    const [outstandingOnly, setOutstandingOnly] =
        useState(false);

    const history = useCustomerTransactions({

        customer_account_id: accountId,

        operation: outstandingOnly
            ? 'loan'
            : operation || undefined,

        outstanding_only: outstandingOnly || undefined,

        date_from: dateFrom || undefined,

        date_to: dateTo || undefined,

        page,

        page_size: 25,
    });

    const inputClass = `rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const buttonClass =
        'rounded-lg border px-4 py-2 disabled:opacity-40';


    function reset() {

        setOperation('');

        setDateFrom('');

        setDateTo('');

        setOutstandingOnly(false);

        setPage(1);
    }


    return (

        <section className="space-y-5 rounded-xl border border-slate-500/30 p-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h3 className="text-xl font-bold">
                    Customer Transaction History
                </h3>

                <button
                    type="button"
                    className={buttonClass}
                    disabled={history.isFetching}
                    onClick={() => void history.refetch()}
                >
                    Refresh
                </button>

            </div>

            <div className="grid gap-4 md:grid-cols-3">

                <label className="space-y-1">

                    <span>Operation</span>

                    <select
                        className={`w-full ${inputClass}`}
                        value={operation}
                        disabled={outstandingOnly}
                        onChange={event => {
                            setOperation(
                                event.target.value as CustomerOperation | '',
                            );
                            setPage(1);
                        }}
                    >

                        <option value="">All operations</option>

                        {Object.entries(operationLabels).map(
                            ([value, label]) => (

                                <option key={value} value={value}>
                                    {label}
                                </option>

                            ),
                        )}

                    </select>

                </label>

                <label className="space-y-1">

                    <span>From date</span>

                    <input
                        type="date"
                        className={`w-full ${inputClass}`}
                        value={dateFrom}
                        max={dateTo || undefined}
                        onChange={event => {
                            setDateFrom(event.target.value);
                            setPage(1);
                        }}
                    />

                </label>

                <label className="space-y-1">

                    <span>To date</span>

                    <input
                        type="date"
                        className={`w-full ${inputClass}`}
                        value={dateTo}
                        min={dateFrom || undefined}
                        onChange={event => {
                            setDateTo(event.target.value);
                            setPage(1);
                        }}
                    />

                </label>

            </div>

            <div className="flex flex-wrap items-center gap-4">

                <label className="flex items-center gap-2">

                    <input
                        type="checkbox"
                        checked={outstandingOnly}
                        onChange={event => {
                            setOutstandingOnly(event.target.checked);
                            setOperation('');
                            setPage(1);
                        }}
                    />

                    Outstanding loans only

                </label>

                <button
                    type="button"
                    className={buttonClass}
                    onClick={reset}
                >
                    Reset filters
                </button>

            </div>

            {history.isPending && (
                <p>Loading transactions...</p>
            )}

            {history.isError && (

                <div className="space-y-3">

                    <p role="alert" className="text-red-500">

                        {getApiErrorMessage(history.error)}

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

            {history.data && (

                <>

                    <p className="text-sm opacity-70">
                        Total transactions: {history.data.count}
                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-left text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'ID',
                                        'Date',
                                        'Operation',
                                        'Amount',
                                        'Outstanding loan',
                                        'Cash register',
                                        'Journal',
                                        'Status',
                                        'Actions',
                                    ].map(label => (

                                        <th key={label} className="p-3">
                                            {label}
                                        </th>

                                    ))}

                                </tr>

                            </thead>

                            <tbody>

                                {history.data.results.map(item => (

                                    <tr
                                        key={item.id}
                                        className="border-b border-slate-500/20"
                                    >

                                        <td className="p-3 font-medium">
                                            #{item.id}
                                        </td>

                                        <td className="p-3 whitespace-nowrap">
                                            {item.business_date}
                                        </td>

                                        <td className="p-3">
                                            {operationLabels[item.operation]}
                                        </td>

                                        <td className="p-3 whitespace-nowrap">

                                            {formatMoney(item.amount)}
                                            {' '}{item.currency_code}

                                        </td>

                                        <td className="p-3 whitespace-nowrap">

                                            {item.outstanding_amount !== null
                                                ? formatMoney(item.outstanding_amount)
                                                : '-'}

                                        </td>

                                        <td className="p-3">
                                            {item.register_code}
                                        </td>

                                        <td className="p-3">
                                            {item.journal_number}
                                        </td>

                                        <td className="p-3">

                                            {item.operation === 'reversal' ? (

                                                <span className="text-amber-500">
                                                    Reversal of #{item.reversal_of_id}
                                                </span>

                                            ) : item.reversal_transaction_id ? (

                                                <span className="text-red-500">
                                                    Reversed by #{item.reversal_transaction_id}
                                                </span>

                                            ) : (

                                                <span className="text-emerald-500">
                                                    Recorded
                                                </span>

                                            )}

                                        </td>

                                        <td className="p-3">

                                            {canManage &&
                                                item.operation !== 'reversal' &&
                                                !item.reversal_transaction_id && (

                                                <button
                                                    type="button"
                                                    disabled={locked}
                                                    className="text-red-500 disabled:opacity-40"
                                                    onClick={() => onReverse(item.id)}
                                                >
                                                    Reverse
                                                </button>

                                            )}

                                        </td>

                                    </tr>
                                ))}

                            </tbody>

                        </table>

                    </div>

                    {!history.data.results.length && (

                        <p className="py-4 opacity-70">
                            No transactions found.
                        </p>

                    )}

                    <div className="flex flex-wrap items-center gap-4">

                        <button
                            type="button"
                            disabled={!history.data.has_previous || history.isFetching}
                            className={buttonClass}
                            onClick={() => setPage(value => value - 1)}
                        >
                            Previous
                        </button>

                        <span>

                            Page {history.data.page} of {history.data.total_pages}

                        </span>

                        <button
                            type="button"
                            disabled={!history.data.has_next || history.isFetching}
                            className={buttonClass}
                            onClick={() => setPage(value => value + 1)}
                        >
                            Next
                        </button>

                    </div>

                </>
            )}

        </section>
    );
}

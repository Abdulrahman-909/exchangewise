import ExpenseReversalForm from './ExpenseReversalForm';
import { useState } from 'react';

import {
    useExpenseTransactions,
    useExpenseTransaction,
} from '../../../hooks/useExpenses';

import { useCurrencies } from '../../../hooks/useCurrencies';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import { formatMoney } from '../../../lib/treasuryMoney';

import type {
    ExpenseTransactionFilters,
    ExpenseTransaction,
    ExpenseOperation,
    ExpenseCategoryKind,
} from '../../../types/expenses';


function operationLabel(
    operation: ExpenseOperation,
): string {

    switch (operation) {

        case 'income':
            return 'Income';

        case 'expense':
            return 'Expense';

        case 'reversal':
            return 'Reversal';
    }
}


function transactionStatus(
    transaction: ExpenseTransaction,
): string {

    if (transaction.reversal_of_id) {

        return `Reversal of #${transaction.reversal_of_id}`;
    }

    if (transaction.reversal_transaction_id) {

        return `Reversed by #${transaction.reversal_transaction_id}`;
    }

    return 'Recorded';
}


const initialFilters: ExpenseTransactionFilters = {

    page: 1,

    page_size: 25,
};


export default function ExpenseTransactionHistory({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const [draft, setDraft] =
        useState<ExpenseTransactionFilters>({
            ...initialFilters,
        });

    const [filters, setFilters] =
        useState<ExpenseTransactionFilters>({
            ...initialFilters,
        });

    const [currencyPage, setCurrencyPage] =
        useState(1);

    const [selectedId, setSelectedId] =
        useState(0);

    const [error, setError] =
        useState('');

    const transactions =
        useExpenseTransactions(filters);

    const detail =
        useExpenseTransaction(selectedId);

    const currencies = useCurrencies({

        page: currencyPage,
    });

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const secondaryButton =
        'rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-40';


    function applyFilters() {

        setError('');

        if (

            draft.date_from &&

            draft.date_to &&

            draft.date_from > draft.date_to

        ) {

            setError(
                'The start date cannot be after the end date.',
            );

            return;
        }

        setSelectedId(0);

        setFilters({

            ...draft,

            search:
                draft.search?.trim() || undefined,

            page: 1,
        });
    }


    function resetFilters() {

        setDraft({
            ...initialFilters,
        });

        setFilters({
            ...initialFilters,
        });

        setCurrencyPage(1);

        setSelectedId(0);

        setError('');
    }


    function changePage(page: number) {

        setSelectedId(0);

        setFilters(previous => ({

            ...previous,

            page,
        }));
    }


    return (
        <div className="space-y-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">
                    Income and Expense History
                </h2>

                <button
                    type="button"
                    className={secondaryButton}
                    disabled={transactions.isFetching || detail.isFetching}
                    onClick={() => {

                        void transactions.refetch();

                        if (selectedId) {

                            void detail.refetch();
                        }
                    }}
                >
                    Refresh
                </button>

            </div>

            <form
                className="space-y-4"
                onSubmit={event => {

                    event.preventDefault();

                    applyFilters();
                }}
            >

                <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

                    <label className="space-y-1">

                        <span>Operation</span>

                        <select
                            className={inputClass}
                            value={draft.operation ?? ''}
                            onChange={event => {

                                const value =
                                    event.target.value;

                                setDraft(previous => ({

                                    ...previous,

                                    operation:
                                        value
                                            ? value as ExpenseOperation
                                            : undefined,
                                }));
                            }}
                        >
                            <option value="">
                                All operations
                            </option>

                            <option value="income">
                                Income
                            </option>

                            <option value="expense">
                                Expense
                            </option>

                            <option value="reversal">
                                Reversal
                            </option>

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>Category type</span>

                        <select
                            className={inputClass}
                            value={draft.category_kind ?? ''}
                            onChange={event => {

                                const value =
                                    event.target.value;

                                setDraft(previous => ({

                                    ...previous,

                                    category_kind:
                                        value
                                            ? value as ExpenseCategoryKind
                                            : undefined,
                                }));
                            }}
                        >

                            <option value="">
                                All category types
                            </option>

                            <option value="income">
                                Income
                            </option>

                            <option value="expense">
                                Expense
                            </option>

                        </select>

                    </label>

                    <div className="space-y-2">

                        <label className="block space-y-1">

                            <span>Currency</span>

                            <select
                                className={inputClass}
                                value={draft.currency_id ?? ''}
                                onChange={event =>
                                    setDraft(previous => ({

                                        ...previous,

                                        currency_id:
                                            Number(event.target.value)
                                                || undefined,
                                    }))
                                }
                            >

                                <option value="">
                                    All currencies
                                </option>

                                {currencies.data?.results.map(currency => (

                                    <option
                                        key={currency.id}
                                        value={currency.id}
                                    >
                                        {currency.code}
                                    </option>

                                ))}

                            </select>

                        </label>

                        <div className="flex flex-wrap items-center gap-2 text-sm">

                            <button
                                type="button"
                                className={secondaryButton}
                                disabled={!currencies.data?.previous || currencies.isFetching}
                                onClick={() => {

                                    setDraft(previous => ({

                                        ...previous,

                                        currency_id: undefined,
                                    }));

                                    setCurrencyPage(value => value - 1);
                                }}
                            >
                                Previous
                            </button>

                            <span>
                                Page {currencyPage}
                            </span>

                            <button
                                type="button"
                                className={secondaryButton}
                                disabled={!currencies.data?.next || currencies.isFetching}
                                onClick={() => {

                                    setDraft(previous => ({

                                        ...previous,

                                        currency_id: undefined,
                                    }));

                                    setCurrencyPage(value => value + 1);
                                }}
                            >
                                Next
                            </button>

                        </div>

                    </div>

                    <label className="space-y-1">

                        <span>From date</span>

                        <input
                            type="date"
                            className={inputClass}
                            value={draft.date_from ?? ''}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    date_from:
                                        event.target.value || undefined,
                                }))
                            }
                        />

                    </label>

                    <label className="space-y-1">

                        <span>To date</span>

                        <input
                            type="date"
                            className={inputClass}
                            value={draft.date_to ?? ''}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    date_to:
                                        event.target.value || undefined,
                                }))
                            }
                        />

                    </label>

                    <label className="space-y-1">

                        <span>Rows per page</span>

                        <select
                            className={inputClass}
                            value={draft.page_size ?? 25}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    page_size:
                                        Number(event.target.value),
                                }))
                            }
                        >

                            {[10, 25, 50, 100].map(size => (

                                <option
                                    key={size}
                                    value={size}
                                >
                                    {size}
                                </option>

                            ))}

                        </select>

                    </label>

                </div>

                <label className="block space-y-1">

                    <span>Search transactions</span>

                    <input
                        className={inputClass}
                        placeholder="Category, external reference, journal or notes"
                        maxLength={150}
                        value={draft.search ?? ''}
                        onChange={event =>
                            setDraft(previous => ({

                                ...previous,

                                search:
                                    event.target.value,
                            }))
                        }
                    />

                </label>

                <div className="flex flex-wrap gap-3">

                    <button
                        type="submit"
                        className="rounded-lg bg-blue-600 px-4 py-2 text-white"
                    >
                        Apply Filters
                    </button>

                    <button
                        type="button"
                        className={secondaryButton}
                        onClick={resetFilters}
                    >
                        Reset Filters
                    </button>

                </div>

            </form>

            {error && (

                <p role="alert" className="text-red-500">
                    {error}
                </p>

            )}

            {currencies.isError && (

                <p role="alert" className="text-red-500">
                    Currency filters could not be loaded.
                </p>

            )}

            {transactions.isPending && (

                <p>Loading transactions...</p>

            )}

            {transactions.isError && (

                <p role="alert" className="text-red-500">
                    {getApiErrorMessage(transactions.error)}
                </p>

            )}

            {transactions.data && (

                <>

                    <p className="text-sm opacity-70">

                        Total matching transactions: {transactions.data.count}

                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-left text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'ID',
                                        'Date',
                                        'Operation',
                                        'Category',
                                        'Amount',
                                        'Cash movement',
                                        'Register',
                                        'Journal',
                                        'Status',
                                        'Details',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            className="whitespace-nowrap p-3"
                                        >
                                            {label}
                                        </th>

                                    ))}

                                </tr>

                            </thead>

                            <tbody>

                                {transactions.data.results.map(transaction => (

                                    <tr
                                        key={transaction.id}
                                        className={`border-b border-slate-500/20 ${
                                            selectedId === transaction.id
                                                ? 'bg-blue-500/10'
                                                : ''
                                        }`}
                                    >

                                        <td className="p-3 font-medium">
                                            #{transaction.id}
                                        </td>

                                        <td className="whitespace-nowrap p-3">
                                            {transaction.business_date}
                                        </td>

                                        <td className="p-3">
                                            {operationLabel(transaction.operation)}
                                        </td>

                                        <td className="p-3">
                                            {transaction.category_name_en}
                                        </td>

                                        <td className="whitespace-nowrap p-3 font-medium">
                                            {formatMoney(transaction.amount)}{' '}
                                            {transaction.currency_code}
                                        </td>

                                        <td className={`whitespace-nowrap p-3 ${
                                            transaction.cash_operation === 'cash_in'
                                                ? 'text-emerald-500'
                                                : 'text-red-500'
                                        }`}>

                                            {transaction.cash_operation === 'cash_in'
                                                ? 'Cash In'
                                                : 'Cash Out'}

                                        </td>

                                        <td className="p-3">
                                            {transaction.register_code}
                                        </td>

                                        <td className="whitespace-nowrap p-3">
                                            {transaction.journal_number}
                                        </td>

                                        <td className="whitespace-nowrap p-3">
                                            {transactionStatus(transaction)}
                                        </td>

                                        <td className="p-3">

                                            <button
                                                type="button"
                                                className="text-blue-500"
                                                onClick={() =>
                                                    setSelectedId(
                                                        transaction.id,
                                                    )
                                                }
                                            >
                                                View
                                            </button>

                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>

                    {!transactions.data.results.length && (

                        <p className="py-4 opacity-70">
                            No transactions found.
                        </p>

                    )}

                    <div className="flex flex-wrap items-center gap-3">

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={!transactions.data.has_previous || transactions.isFetching}
                            onClick={() =>
                                changePage(
                                    Math.max(1, (filters.page ?? 1) - 1),
                                )
                            }
                        >
                            Previous
                        </button>

                        <span>

                            Page {transactions.data.page} of {transactions.data.total_pages}

                        </span>

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={!transactions.data.has_next || transactions.isFetching}
                            onClick={() =>
                                changePage(
                                    (filters.page ?? 1) + 1,
                                )
                            }
                        >
                            Next
                        </button>

                    </div>

                </>

            )}

            {selectedId > 0 && (

                <section
                    className="space-y-4 rounded-xl border border-slate-500/30 p-5"
                >

                    <div className="flex flex-wrap items-center justify-between gap-3">

                        <h3 className="text-lg font-bold">
                            Transaction Details
                        </h3>

                        <button
                            type="button"
                            className={secondaryButton}
                            onClick={() =>
                                setSelectedId(0)
                            }
                        >
                            Close
                        </button>

                    </div>

                    {detail.isPending && (

                        <p>Loading transaction details...</p>

                    )}

                    {detail.isError && (

                        <p role="alert" className="text-red-500">
                            {getApiErrorMessage(detail.error)}
                        </p>

                    )}

                    {detail.data && (

                        <>

                            <ExpenseTransactionDetails
                                transaction={detail.data}
                            />

                            <ExpenseReversalForm
                                key={detail.data.id}
                                transaction={detail.data}
                                darkMode={darkMode}
                            />

                        </>

                    )}

                </section>

            )}

        </div>
    );
}


function ExpenseTransactionDetails({
    transaction,
}: {
    transaction: ExpenseTransaction;
}) {

    const fields: [string, string][] = [

        [
            'Transaction ID',
            `#${transaction.id}`,
        ],

        [
            'Operation',
            operationLabel(transaction.operation),
        ],

        [
            'Status',
            transactionStatus(transaction),
        ],

        [
            'Category code',
            transaction.category_code,
        ],

        [
            'Category',
            transaction.category_name_en,
        ],

        [
            'Dari category name',
            transaction.category_name_fa || '-',
        ],

        [
            'Category type',
            transaction.category_kind === 'income'
                ? 'Income'
                : 'Expense',
        ],

        [
            'Amount',
            `${formatMoney(transaction.amount)} ${transaction.currency_code}`,
        ],

        [
            'Cash movement',
            transaction.cash_operation === 'cash_in'
                ? 'Cash In'
                : 'Cash Out',
        ],

        [
            'Cash register',
            transaction.register_code,
        ],

        [
            'Cash session',
            `#${transaction.session_id}`,
        ],

        [
            'Cash transaction',
            `#${transaction.cash_transaction_id}`,
        ],

        [
            'Journal',
            transaction.journal_number,
        ],

        [
            'Business date',
            transaction.business_date,
        ],

        [
            'External reference',
            transaction.external_reference || '-',
        ],

        [
            'Operator',
            transaction.created_by,
        ],

        [
            'Transaction reference',
            transaction.reference,
        ],

        [
            'Recorded at (Kabul)',
            new Intl.DateTimeFormat('en-GB', {

                timeZone: 'Asia/Kabul',

                dateStyle: 'medium',

                timeStyle: 'short',

            }).format(new Date(transaction.created_at)),
        ],

        [
            'Notes',
            transaction.notes || '-',
        ],
    ];

    return (

        <dl className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

            {fields.map(([label, value]) => (

                <div
                    key={label}
                    className="min-w-0 rounded-lg border border-slate-500/20 p-3"
                >

                    <dt className="text-sm opacity-70">
                        {label}
                    </dt>

                    <dd className="mt-1 break-words font-medium">
                        {value}
                    </dd>

                </div>

            ))}

        </dl>

    );
}

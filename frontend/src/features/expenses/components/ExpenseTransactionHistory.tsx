import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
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
    t: ReturnType<typeof useExchangeLocalization>['t'],
): string {

    switch (operation) {

        case 'income':
            return t('expense.history.income');

        case 'expense':
            return t('expense.history.expense');

        case 'reversal':
            return t('expense.history.reversal');
    }
}


function transactionStatus(
    transaction: ExpenseTransaction,
    t: ReturnType<typeof useExchangeLocalization>['t'],
): string {

    if (transaction.reversal_of_id) {

        return t('expense.history.reversalOf', {
            id: transaction.reversal_of_id,
        });
    }

    if (transaction.reversal_transaction_id) {

        return t('expense.history.reversedBy', {
            id: transaction.reversal_transaction_id,
        });
    }

    return t('expense.history.recorded');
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

    const {
        t,
        language,
        date,
        errorText,
    } = useExchangeLocalization();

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
                'expense.history.invalidDates',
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
                    {t('expense.history.title')}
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
                    {t('expense.history.refresh')}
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

                        <span>{t('expense.history.operation')}</span>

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
                                {t('expense.history.allOperations')}
                            </option>

                            <option value="income">
                                {t('expense.history.income')}
                            </option>

                            <option value="expense">
                                {t('expense.history.expense')}
                            </option>

                            <option value="reversal">
                                {t('expense.history.reversal')}
                            </option>

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>{t('expense.history.categoryKind')}</span>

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
                                {t('expense.history.allCategoryKinds')}
                            </option>

                            <option value="income">
                                {t('expense.history.income')}
                            </option>

                            <option value="expense">
                                {t('expense.history.expense')}
                            </option>

                        </select>

                    </label>

                    <div className="space-y-2">

                        <label className="block space-y-1">

                            <span>{t('expense.history.currency')}</span>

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
                                    {t('expense.history.allCurrencies')}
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
                                {t('expense.history.previous')}
                            </button>

                            <span>
                                {t('expense.history.currencyPage', {
                                    page: currencyPage,
                                })}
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
                                {t('expense.history.next')}
                            </button>

                        </div>

                    </div>

                    <label className="space-y-1">

                        <span>{t('expense.history.fromDate')}</span>

                        <input
                            type="date"
                            dir="ltr"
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

                        <span>{t('expense.history.toDate')}</span>

                        <input
                            type="date"
                            dir="ltr"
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

                        <span>{t('expense.history.pageSize')}</span>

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

                    <span>{t('expense.history.search')}</span>

                    <input
                        className={inputClass}
                        placeholder={t('expense.history.searchPlaceholder')}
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
                        {t('expense.history.apply')}
                    </button>

                    <button
                        type="button"
                        className={secondaryButton}
                        onClick={resetFilters}
                    >
                        {t('expense.history.reset')}
                    </button>

                </div>

            </form>

            {error && (

                <p role="alert" className="text-red-500">
                    {t(error)}
                </p>

            )}

            {currencies.isError && (

                <p role="alert" className="text-red-500">
                    {t('expense.history.currencyError')}
                </p>

            )}

            {transactions.isPending && (

                <p>{t('expense.history.loading')}</p>

            )}

            {transactions.isError && (

                <p role="alert" className="text-red-500">
                    {errorText(getApiErrorMessage(transactions.error))}
                </p>

            )}

            {transactions.data && (

                <>

                    <p className="text-sm opacity-70">

                        {t('expense.history.total', {
                            count: transactions.data.count,
                        })}

                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-start text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'expense.history.id',
                                        'expense.history.date',
                                        'expense.history.operation',
                                        'expense.history.category',
                                        'expense.history.amount',
                                        'expense.history.cashMovement',
                                        'expense.history.register',
                                        'expense.history.journal',
                                        'expense.history.status',
                                        'expense.history.details',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            className="whitespace-nowrap p-3"
                                        >
                                            {t(label)}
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
                                            {date(transaction.business_date)}
                                        </td>

                                        <td className="p-3">
                                            {operationLabel(transaction.operation, t)}
                                        </td>

                                        <td className="p-3">
                                            {language === 'fa'
                                                ? transaction.category_name_fa
                                                    || transaction.category_name_en
                                                : transaction.category_name_en}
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
                                                ? t('expense.history.cashIn')
                                                : t('expense.history.cashOut')}

                                        </td>

                                        <td className="p-3">
                                            {transaction.register_code}
                                        </td>

                                        <td className="whitespace-nowrap p-3">
                                            {transaction.journal_number}
                                        </td>

                                        <td className="whitespace-nowrap p-3">
                                            {transactionStatus(transaction, t)}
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
                                                {t('expense.history.view')}
                                            </button>

                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>

                    {!transactions.data.results.length && (

                        <p className="py-4 opacity-70">
                            {t('expense.history.empty')}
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
                            {t('expense.history.previous')}
                        </button>

                        <span>

                            {t('expense.history.page', {
                                page: transactions.data.page,
                                total: transactions.data.total_pages,
                            })}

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
                            {t('expense.history.next')}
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
                            {t('expense.history.detailTitle')}
                        </h3>

                        <button
                            type="button"
                            className={secondaryButton}
                            onClick={() =>
                                setSelectedId(0)
                            }
                        >
                            {t('expense.history.close')}
                        </button>

                    </div>

                    {detail.isPending && (

                        <p>{t('expense.history.loadingDetails')}</p>

                    )}

                    {detail.isError && (

                        <p role="alert" className="text-red-500">
                            {errorText(getApiErrorMessage(detail.error))}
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

    const { t, date, dateTime } = useExchangeLocalization();

    const fields: [string, string][] = [

        [
            'expense.history.transactionId',
            `#${transaction.id}`,
        ],

        [
            'expense.history.operation',
            operationLabel(transaction.operation, t),
        ],

        [
            'expense.history.status',
            transactionStatus(transaction, t),
        ],

        [
            'expense.history.categoryCode',
            transaction.category_code,
        ],

        [
            'expense.history.categoryEnglish',
            transaction.category_name_en,
        ],

        [
            'expense.history.categoryDari',
            transaction.category_name_fa || '-',
        ],

        [
            'expense.history.categoryKind',
            transaction.category_kind === 'income'
                ? t('expense.history.income')
                : t('expense.history.expense'),
        ],

        [
            'expense.history.amount',
            `${formatMoney(transaction.amount)} ${transaction.currency_code}`,
        ],

        [
            'expense.history.cashMovement',
            transaction.cash_operation === 'cash_in'
                ? t('expense.history.cashIn')
                : t('expense.history.cashOut'),
        ],

        [
            'expense.history.cashRegister',
            transaction.register_code,
        ],

        [
            'expense.history.cashSession',
            `#${transaction.session_id}`,
        ],

        [
            'expense.history.cashTransaction',
            `#${transaction.cash_transaction_id}`,
        ],

        [
            'expense.history.journal',
            transaction.journal_number,
        ],

        [
            'expense.history.businessDate',
            date(transaction.business_date),
        ],

        [
            'expense.history.externalReference',
            transaction.external_reference || '-',
        ],

        [
            'expense.history.operator',
            transaction.created_by,
        ],

        [
            'expense.history.reference',
            transaction.reference,
        ],

        [
            'expense.history.recordedAt',
            dateTime(transaction.created_at),
        ],

        [
            'expense.history.notes',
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
                        {t(label)}
                    </dt>

                    <dd className="mt-1 break-words font-medium">
                        {value}
                    </dd>

                </div>

            ))}

        </dl>

    );
}

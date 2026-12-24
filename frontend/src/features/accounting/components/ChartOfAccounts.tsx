import { useState } from 'react';

import {
    useLedgerAccounts,
    useLedgerAccount,
    useLedgerAccountBalance,
} from '../../../hooks/useAccounting';

import { useCurrencies } from '../../../hooks/useCurrencies';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import { formatMoney } from '../../../lib/treasuryMoney';

import type {
    AccountFilters,
    AccountType,
} from '../../../types/accounting';


const accountTypes: AccountType[] = [

    'asset',

    'liability',

    'equity',

    'revenue',

    'expense',
];


const initialFilters: AccountFilters = {

    page: 1,

    ordering: 'code',
};


export default function ChartOfAccounts({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const [draft, setDraft] =
        useState<AccountFilters>({
            ...initialFilters,
        });

    const [filters, setFilters] =
        useState<AccountFilters>({
            ...initialFilters,
        });

    const [currencyPage, setCurrencyPage] =
        useState(1);

    const [selectedId, setSelectedId] =
        useState(0);

    const accounts =
        useLedgerAccounts(filters);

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


    function resetFilters() {

        setDraft({
            ...initialFilters,
        });

        setFilters({
            ...initialFilters,
        });

        setCurrencyPage(1);

        setSelectedId(0);
    }


    function applyFilters() {

        setSelectedId(0);

        setFilters({

            ...draft,

            page: 1,

            search: draft.search?.trim() || undefined,
        });
    }


    return (

        <div className="space-y-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">

                    Chart of Accounts

                </h2>

                <button
                    type="button"
                    className={secondaryButton}
                    disabled={accounts.isFetching}
                    onClick={() => {
                        void accounts.refetch();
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

                        <span>Account type</span>

                        <select
                            className={inputClass}
                            value={draft.account_type ?? ''}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    account_type: event.target.value
                                        ? event.target.value as AccountType
                                        : undefined,
                                }))
                            }
                        >

                            <option value="">

                                All account types

                            </option>

                            {accountTypes.map(type => (

                                <option
                                    key={type}
                                    value={type}
                                >

                                    {type[0].toUpperCase() + type.slice(1)}

                                </option>

                            ))}

                        </select>

                    </label>

                    <div className="space-y-2">

                        <label className="block space-y-1">

                            <span>Currency</span>

                            <select
                                className={inputClass}
                                value={draft.currency ?? ''}
                                onChange={event =>
                                    setDraft(previous => ({

                                        ...previous,

                                        currency:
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

                        <div className="flex items-center gap-2 text-sm">

                            <button
                                type="button"
                                className={secondaryButton}
                                disabled={!currencies.data?.previous || currencies.isFetching}
                                onClick={() => {

                                    setDraft(previous => ({

                                        ...previous,

                                        currency: undefined,
                                    }));

                                    setCurrencyPage(value => value - 1);
                                }}
                            >

                                Previous

                            </button>

                            <span>Page {currencyPage}</span>

                            <button
                                type="button"
                                className={secondaryButton}
                                disabled={!currencies.data?.next || currencies.isFetching}
                                onClick={() => {

                                    setDraft(previous => ({

                                        ...previous,

                                        currency: undefined,
                                    }));

                                    setCurrencyPage(value => value + 1);
                                }}
                            >

                                Next

                            </button>

                        </div>

                    </div>

                    <label className="space-y-1">

                        <span>Account status</span>

                        <select
                            className={inputClass}
                            value={
                                draft.is_active === undefined
                                    ? ''
                                    : String(draft.is_active)
                            }
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    is_active:
                                        event.target.value === ''
                                            ? undefined
                                            : event.target.value === 'true',
                                }))
                            }
                        >

                            <option value="">All statuses</option>

                            <option value="true">Active</option>

                            <option value="false">Inactive</option>

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>Account level</span>

                        <select
                            className={inputClass}
                            value={
                                draft.is_postable === undefined
                                    ? ''
                                    : String(draft.is_postable)
                            }
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    is_postable:
                                        event.target.value === ''
                                            ? undefined
                                            : event.target.value === 'true',
                                }))
                            }
                        >

                            <option value="">All levels</option>

                            <option value="true">

                                Posting accounts

                            </option>

                            <option value="false">

                                Account groups

                            </option>

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>Search accounts</span>

                        <input
                            className={inputClass}
                            maxLength={150}
                            placeholder="Account code or name"
                            value={draft.search ?? ''}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    search: event.target.value,
                                }))
                            }
                        />

                    </label>

                </div>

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

            {currencies.isError && (

                <p role="alert" className="text-red-500">

                    Currency filters could not be loaded.

                </p>

            )}

            {accounts.isPending && (

                <p>Loading accounts...</p>

            )}

            {accounts.isError && (

                <p role="alert" className="text-red-500">

                    {getApiErrorMessage(accounts.error)}

                </p>

            )}

            {accounts.data && (

                <>

                    <p className="text-sm opacity-70">

                        Total matching accounts: {accounts.data.count}

                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-left text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'Code',
                                        'Account',
                                        'Type',
                                        'Parent',
                                        'Currency',
                                        'Level',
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

                                {accounts.data.results.map(account => (

                                    <tr
                                        key={account.id}
                                        className={`border-b border-slate-500/20 ${
                                            selectedId === account.id
                                                ? 'bg-blue-500/10'
                                                : ''
                                        }`}
                                    >

                                        <td className="whitespace-nowrap p-3 font-medium">

                                            {account.code}

                                        </td>

                                        <td className="p-3">

                                            <p>{account.name_en}</p>

                                            <p className="text-xs opacity-70">

                                                {account.name_fa}

                                            </p>

                                        </td>

                                        <td className="p-3 capitalize">

                                            {account.account_type}

                                        </td>

                                        <td className="p-3">

                                            {account.parent_code || '-'}

                                        </td>

                                        <td className="p-3">

                                            {account.currency_code || '-'}

                                        </td>

                                        <td className="whitespace-nowrap p-3">

                                            {account.is_postable
                                                ? 'Posting account'
                                                : 'Group'}

                                        </td>

                                        <td className="p-3">

                                            <span className={
                                                account.is_active
                                                    ? 'text-emerald-500'
                                                    : 'text-slate-500'
                                            }>

                                                {account.is_active
                                                    ? 'Active'
                                                    : 'Inactive'}

                                            </span>

                                        </td>

                                        <td className="p-3">

                                            <button
                                                type="button"
                                                className="text-blue-500"
                                                onClick={() =>
                                                    setSelectedId(account.id)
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

                    {!accounts.data.results.length && (

                        <p className="opacity-70">

                            No accounts found.

                        </p>

                    )}

                    <div className="flex flex-wrap items-center gap-3">

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={!accounts.data.previous || accounts.isFetching}
                            onClick={() => {

                                setSelectedId(0);

                                setFilters(previous => ({

                                    ...previous,

                                    page: Math.max(
                                        1,
                                        (previous.page ?? 1) - 1,
                                    ),
                                }));
                            }}
                        >

                            Previous

                        </button>

                        <span>Page {filters.page ?? 1}</span>

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={!accounts.data.next || accounts.isFetching}
                            onClick={() => {

                                setSelectedId(0);

                                setFilters(previous => ({

                                    ...previous,

                                    page: (previous.page ?? 1) + 1,
                                }));
                            }}
                        >

                            Next

                        </button>

                    </div>

                </>

            )}

            {selectedId > 0 && (

                <AccountDetails
                    key={selectedId}
                    accountId={selectedId}
                    darkMode={darkMode}
                    onClose={() => setSelectedId(0)}
                />

            )}

        </div>

    );
}


function AccountDetails({
    accountId,
    darkMode,
    onClose,
}: {
    accountId: number;
    darkMode: boolean;
    onClose: () => void;
}) {

    const [date, setDate] =
        useState('');

    const [asOf, setAsOf] =
        useState<string | undefined>();

    const accountQuery =
        useLedgerAccount(accountId);

    const account = accountQuery.data;

    const balanceQuery =
        useLedgerAccountBalance(

            account?.is_postable && account.currency !== null
                ? accountId
                : 0,

            asOf,
        );

    const balance = balanceQuery.data;

    const inputClass = `rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const secondaryButton =
        'rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-40';

    return (

        <section className="space-y-5 rounded-xl border border-slate-500/30 p-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h3 className="text-lg font-bold">

                    Account Details

                </h3>

                <button
                    type="button"
                    className={secondaryButton}
                    onClick={onClose}
                >

                    Close

                </button>

            </div>

            {accountQuery.isPending && (

                <p>Loading account...</p>

            )}

            {accountQuery.isError && (

                <p role="alert" className="text-red-500">

                    {getApiErrorMessage(accountQuery.error)}

                </p>

            )}

            {account && (

                <>

                    <dl className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

                        {[
                            ['Account code', account.code],
                            ['English name', account.name_en],
                            ['Dari name', account.name_fa || '-'],
                            ['Account type', account.account_type],
                            ['Parent account', account.parent_code || '-'],
                            ['Currency', account.currency_code || '-'],
                            ['Normal balance', account.normal_balance],
                            ['Account level', account.is_postable ? 'Posting account' : 'Group'],
                            ['Status', account.is_active ? 'Active' : 'Inactive'],
                            ['System account', account.is_system ? 'Yes' : 'No'],
                            ['Description', account.description || '-'],
                        ].map(([label, value]) => (

                            <div
                                key={label}
                                className="rounded-lg border border-slate-500/20 p-3"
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

                    {account.is_postable &&
                     account.currency !== null ? (

                        <>

                            <div className="flex flex-wrap items-end gap-3">

                                <label className="space-y-1">

                                    <span className="block">

                                        Balance as of

                                    </span>

                                    <input
                                        type="date"
                                        className={inputClass}
                                        value={date}
                                        onChange={event =>
                                            setDate(event.target.value)
                                        }
                                    />

                                </label>

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    onClick={() =>
                                        setAsOf(date || undefined)
                                    }
                                >

                                    Apply Date

                                </button>

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    onClick={() => {

                                        setDate('');

                                        setAsOf(undefined);
                                    }}
                                >

                                    Current Balance

                                </button>

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    disabled={balanceQuery.isFetching}
                                    onClick={() => {

                                        void balanceQuery.refetch();
                                    }}
                                >

                                    Refresh

                                </button>

                            </div>

                            {balanceQuery.isPending && (

                                <p>Loading balance...</p>

                            )}

                            {balanceQuery.isError && (

                                <p role="alert" className="text-red-500">

                                    {getApiErrorMessage(balanceQuery.error)}

                                </p>

                            )}

                            {balance && (

                                <>

                                    <p className="text-sm opacity-70">

                                        {balance.as_of
                                            ? `Balance as of ${balance.as_of}`
                                            : 'Current ledger balance'}

                                        {' '} - {balance.normal_balance}-normal account

                                    </p>

                                    <div className="grid gap-3 md:grid-cols-3">

                                        {[
                                            ['Total debit', balance.total_debit],
                                            ['Total credit', balance.total_credit],
                                            ['Account balance', balance.balance],
                                        ].map(([label, value]) => (

                                            <div
                                                key={label}
                                                className="rounded-xl border border-slate-500/30 p-4"
                                            >

                                                <p className="text-sm opacity-70">

                                                    {label}

                                                </p>

                                                <p className="mt-2 break-words text-xl font-bold">

                                                    {formatMoney(value)}

                                                </p>

                                                <p className="text-sm">

                                                    {balance.currency}

                                                </p>

                                            </div>

                                        ))}

                                    </div>

                                </>

                            )}

                        </>

                    ) : (

                        <p className="rounded-lg border border-slate-500/30 p-4">

                            This account is a grouping account.
                            View an individual posting account
                            to see its currency balance.

                        </p>

                    )}

                </>

            )}

        </section>

    );
}

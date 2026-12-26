import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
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

    const {
        t,
        language,
        errorText,
    } = useExchangeLocalization();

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

                    {t('accounting.accounts.title')}

                </h2>

                <button
                    type="button"
                    className={secondaryButton}
                    disabled={accounts.isFetching}
                    onClick={() => {
                        void accounts.refetch();
                    }}
                >

                    {t('accounting.accounts.refresh')}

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

                        <span>{t('accounting.accounts.accountType')}</span>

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

                                {t('accounting.accounts.allTypes')}

                            </option>

                            {accountTypes.map(type => (

                                <option
                                    key={type}
                                    value={type}
                                >

                                    {t('accounting.accounts.type.' + type, { defaultValue: type })}

                                </option>

                            ))}

                        </select>

                    </label>

                    <div className="space-y-2">

                        <label className="block space-y-1">

                            <span>{t('accounting.accounts.currency')}</span>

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

                                    {t('accounting.accounts.allCurrencies')}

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

                                {t('accounting.accounts.previous')}

                            </button>

                            <span>{t('accounting.accounts.page', { page: currencyPage })}</span>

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

                                {t('accounting.accounts.next')}

                            </button>

                        </div>

                    </div>

                    <label className="space-y-1">

                        <span>{t('accounting.accounts.accountStatus')}</span>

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

                            <option value="">{t('accounting.accounts.allStatuses')}</option>

                            <option value="true">{t('accounting.accounts.active')}</option>

                            <option value="false">{t('accounting.accounts.inactive')}</option>

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>{t('accounting.accounts.accountLevel')}</span>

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

                            <option value="">{t('accounting.accounts.allLevels')}</option>

                            <option value="true">

                                {t('accounting.accounts.postingAccounts')}

                            </option>

                            <option value="false">

                                {t('accounting.accounts.groups')}

                            </option>

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>{t('accounting.accounts.search')}</span>

                        <input
                            className={inputClass}
                            maxLength={150}
                            placeholder={t('accounting.accounts.searchPlaceholder')}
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

                        {t('accounting.accounts.apply')}

                    </button>

                    <button
                        type="button"
                        className={secondaryButton}
                        onClick={resetFilters}
                    >

                        {t('accounting.accounts.reset')}

                    </button>

                </div>

            </form>

            {currencies.isError && (

                <p role="alert" className="text-red-500">

                    {t('accounting.accounts.currencyError')}

                </p>

            )}

            {accounts.isPending && (

                <p>{t('accounting.accounts.loading')}</p>

            )}

            {accounts.isError && (

                <p role="alert" className="text-red-500">

                    {errorText(getApiErrorMessage(accounts.error))}

                </p>

            )}

            {accounts.data && (

                <>

                    <p className="text-sm opacity-70">

                        {t('accounting.accounts.total', { count: accounts.data.count })}

                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-start text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'accounting.accounts.code',
                                        'accounting.accounts.account',
                                        'accounting.accounts.type',
                                        'accounting.accounts.parent',
                                        'accounting.accounts.currency',
                                        'accounting.accounts.level',
                                        'accounting.accounts.status',
                                        'accounting.accounts.details',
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

                                            <p>
                                                {language === 'fa'
                                                    ? account.name_fa || account.name_en
                                                    : account.name_en}
                                            </p>

                                            <p className="text-xs opacity-70">

                                                {language === 'fa'
                                                    ? account.name_fa
                                                        ? account.name_en
                                                        : ''
                                                    : account.name_fa}

                                            </p>

                                        </td>

                                        <td className="p-3 capitalize">

                                            {t('accounting.accounts.type.' + account.account_type, {
                                                defaultValue: account.account_type,
                                            })}

                                        </td>

                                        <td className="p-3">

                                            {account.parent_code || '-'}

                                        </td>

                                        <td className="p-3">

                                            {account.currency_code || '-'}

                                        </td>

                                        <td className="whitespace-nowrap p-3">

                                            {account.is_postable
                                                ? t('accounting.accounts.postingAccount')
                                                : t('accounting.accounts.group')}

                                        </td>

                                        <td className="p-3">

                                            <span className={
                                                account.is_active
                                                    ? 'text-emerald-500'
                                                    : 'text-slate-500'
                                            }>

                                                {account.is_active
                                                    ? t('accounting.accounts.active')
                                                    : t('accounting.accounts.inactive')}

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

                                                {t('accounting.accounts.view')}

                                            </button>

                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>

                    {!accounts.data.results.length && (

                        <p className="opacity-70">

                            {t('accounting.accounts.empty')}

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

                            {t('accounting.accounts.previous')}

                        </button>

                        <span>{t('accounting.accounts.page', { page: filters.page ?? 1 })}</span>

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

                            {t('accounting.accounts.next')}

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

    const {
        t,
        date: formatDate,
        errorText,
    } = useExchangeLocalization();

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

                    {t('accounting.accounts.detailTitle')}

                </h3>

                <button
                    type="button"
                    className={secondaryButton}
                    onClick={onClose}
                >

                    {t('accounting.accounts.close')}

                </button>

            </div>

            {accountQuery.isPending && (

                <p>{t('accounting.accounts.loadingAccount')}</p>

            )}

            {accountQuery.isError && (

                <p role="alert" className="text-red-500">

                    {errorText(getApiErrorMessage(accountQuery.error))}

                </p>

            )}

            {account && (

                <>

                    <dl className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

                        {[
                            ['accounting.accounts.accountCode', account.code],
                            ['accounting.accounts.englishName', account.name_en],
                            ['accounting.accounts.dariName', account.name_fa || '-'],
                            ['accounting.accounts.accountType',
                                t('accounting.accounts.type.' + account.account_type, {
                                    defaultValue: account.account_type,
                                })],
                            ['accounting.accounts.parentAccount', account.parent_code || '-'],
                            ['accounting.accounts.currency', account.currency_code || '-'],
                            ['accounting.accounts.normalBalance',
                                t('accounting.accounts.side.' + account.normal_balance, {
                                    defaultValue: account.normal_balance,
                                })],
                            ['accounting.accounts.accountLevel', account.is_postable ? t('accounting.accounts.postingAccount') : t('accounting.accounts.group')],
                            ['accounting.accounts.status', account.is_active ? t('accounting.accounts.active') : t('accounting.accounts.inactive')],
                            ['accounting.accounts.systemAccount', account.is_system ? t('accounting.accounts.yes') : t('accounting.accounts.no')],
                            ['accounting.accounts.description', account.description || '-'],
                        ].map(([label, value]) => (

                            <div
                                key={label}
                                className="rounded-lg border border-slate-500/20 p-3"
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

                    {account.is_postable &&
                     account.currency !== null ? (

                        <>

                            <div className="flex flex-wrap items-end gap-3">

                                <label className="space-y-1">

                                    <span className="block">

                                        {t('accounting.accounts.balanceDate')}

                                    </span>

                                    <input
                                        type="date"
                                        dir="ltr"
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

                                    {t('accounting.accounts.applyDate')}

                                </button>

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    onClick={() => {

                                        setDate('');

                                        setAsOf(undefined);
                                    }}
                                >

                                    {t('accounting.accounts.currentBalance')}

                                </button>

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    disabled={balanceQuery.isFetching}
                                    onClick={() => {

                                        void balanceQuery.refetch();
                                    }}
                                >

                                    {t('accounting.accounts.refresh')}

                                </button>

                            </div>

                            {balanceQuery.isPending && (

                                <p>{t('accounting.accounts.loadingBalance')}</p>

                            )}

                            {balanceQuery.isError && (

                                <p role="alert" className="text-red-500">

                                    {errorText(getApiErrorMessage(balanceQuery.error))}

                                </p>

                            )}

                            {balance && (

                                <>

                                    <p className="text-sm opacity-70">

                                        {balance.as_of
                                            ? t('accounting.accounts.balanceAsOf', {
                                                date: formatDate(balance.as_of),
                                            })
                                            : t('accounting.accounts.currentLedgerBalance')}

                                        {' '} - {t('accounting.accounts.normalAccount', {
                                            side: t('accounting.accounts.side.' + balance.normal_balance, {
                                                defaultValue: balance.normal_balance,
                                            }),
                                        })}

                                    </p>

                                    <div className="grid gap-3 md:grid-cols-3">

                                        {[
                                            ['accounting.accounts.totalDebit', balance.total_debit],
                                            ['accounting.accounts.totalCredit', balance.total_credit],
                                            ['accounting.accounts.accountBalance', balance.balance],
                                        ].map(([label, value]) => (

                                            <div
                                                key={label}
                                                className="rounded-xl border border-slate-500/30 p-4"
                                            >

                                                <p className="text-sm opacity-70">

                                                    {t(label)}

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

                            {t('accounting.accounts.groupExplanation')}

                        </p>

                    )}

                </>

            )}

        </section>

    );
}

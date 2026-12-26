import CustomerFinancialForm from './CustomerFinancialForm';
import { useState, useRef } from 'react';
import type { FormEvent } from 'react';
import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

import {
    useCustomerAccounts,
    useCreateCustomerAccount,
    useCustomerPermissions,
} from '../../../hooks/useCustomers';

import { useCurrencies } from '../../../hooks/useCurrencies';
import { getApiErrorMessage } from '../../../lib/apiErrors';

import CustomerBalance from './CustomerBalance';
import CustomerStatement from './CustomerStatement';

import type { Customer } from '../../../types/customers';

interface Props {
    customer: Customer;
    darkMode: boolean;
}

export default function CustomerAccountManagement({
    customer,
    darkMode,
}: Props) {

    const {
        t,
        direction,
        currencyName,
        errorText,
    } = useExchangeLocalization();

    const { canManage } = useCustomerPermissions();

    const [page, setPage] = useState(1);
    const [currencyPage, setCurrencyPage] = useState(1);
    const [currencyId, setCurrencyId] = useState('');
    const [selectedId, setSelectedId] = useState(0);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    const lock = useRef(false);

    const accounts = useCustomerAccounts({
        customer_id: customer.id,
        page,
        page_size: 25,
    });

    const currencies = useCurrencies({
        is_active: true,
        page: currencyPage,
    });

    const create = useCreateCustomerAccount();

    const inputClass = `rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const existingCurrencies = new Set(
        accounts.data?.results.map(
            account => account.currency_id
        ) ?? []
    );

    const availableCurrencies =
        currencies.data?.results.filter(
            currency =>
                currency.is_active &&
                !existingCurrencies.has(currency.id)
        ) ?? [];

    async function submit(event: FormEvent) {

        event.preventDefault();

        if (
            !canManage ||
            !customer.is_active ||
            lock.current ||
            !availableCurrencies.some(
                currency => currency.id === Number(currencyId)
            )
        ) return;

        lock.current = true;
        setError('');
        setMessage('');

        try {

            const result = await create.mutateAsync({
                customer_id: customer.id,
                currency_id: Number(currencyId),
            });

            setSelectedId(result.id);
            setCurrencyId('');
            setMessage('customer.accounts.created');

        } catch (err) {

            setError(getApiErrorMessage(err));

        } finally {

            lock.current = false;

        }
    }

    return (
        <div dir={direction} className="space-y-6">

            <div>
                <h2 className="text-xl font-bold">
                    {t('customer.accounts.title')}
                </h2>

                <p className="mt-2 opacity-70">
                    {customer.code} - {customer.name}
                </p>

                <p className="text-sm opacity-70">
                    {customer.province}
                    {customer.city ? ` / ${customer.city}` : ''}
                </p>
            </div>

            {canManage && customer.is_active && (
                <form
                    onSubmit={submit}
                    className="space-y-4 rounded-xl border border-slate-500/30 p-4"
                >
                    <h3 className="font-bold">
                        {t('customer.accounts.createTitle')}
                    </h3>

                    <div className="flex flex-wrap items-center gap-3">

                        <select
                            aria-label={t('customer.accounts.currency')}
                            value={currencyId}
                            required
                            disabled={
                                create.isPending ||
                                currencies.isPending ||
                                currencies.isError ||
                                accounts.isError ||
                                accounts.isPending
                            }
                            onChange={event =>
                                setCurrencyId(event.target.value)
                            }
                            className={inputClass}
                        >
                            <option value="">
                                {t('customer.accounts.selectCurrency')}
                            </option>

                            {availableCurrencies.map(currency => (
                                <option
                                    key={currency.id}
                                    value={currency.id}
                                >
                                    {currency.code} - {currencyName(currency.code, currency.name_en)}
                                </option>
                            ))}
                        </select>

                        <button
                            disabled={
                                create.isPending ||
                                !currencyId ||
                                currencies.isError ||
                                accounts.isError ||
                                accounts.isPending
                            }
                            className="rounded-lg bg-blue-600 px-4 py-3 text-white disabled:opacity-40"
                        >
                            {create.isPending
                                ? t('customer.accounts.creating')
                                : t('customer.accounts.create')}
                        </button>

                    </div>

                    {currencies.isError && (
                        <p role="alert" className="text-red-500">
                            {errorText(getApiErrorMessage(currencies.error))}
                        </p>
                    )}

                    {currencies.data && (
                        <div className="flex items-center gap-3 text-sm">

                            <button
                                type="button"
                                disabled={
                                    !currencies.data.previous ||
                                    create.isPending
                                }
                                onClick={() => {
                                    setCurrencyId('');
                                    setCurrencyPage(value => value - 1);
                                }}
                                className="rounded border px-3 py-2 disabled:opacity-40"
                            >
                                {t('customer.accounts.previousCurrencies')}
                            </button>

                            <span>{t('customer.accounts.currencyPage', { page: currencyPage })}</span>

                            <button
                                type="button"
                                disabled={
                                    !currencies.data.next ||
                                    create.isPending
                                }
                                onClick={() => {
                                    setCurrencyId('');
                                    setCurrencyPage(value => value + 1);
                                }}
                                className="rounded border px-3 py-2 disabled:opacity-40"
                            >
                                {t('customer.accounts.nextCurrencies')}
                            </button>

                        </div>
                    )}

                    <p className="text-sm opacity-70">
                        {t('customer.accounts.explanation')}
                    </p>

                </form>
            )}

            {error && (
                <p role="alert" className="text-red-500">
                    {errorText(error)}
                </p>
            )}

            {message && (
                <p role="status" className="text-emerald-500">
                    {t(message)}
                </p>
            )}

            {accounts.isPending && <p>{t('customer.accounts.loading')}</p>}

            {accounts.isError && (
                <p role="alert" className="text-red-500">
                    {errorText(getApiErrorMessage(accounts.error))}
                </p>
            )}

            {accounts.data && (
                <>
                    <p className="text-sm opacity-70">
                        {t('customer.accounts.total', { count: accounts.data.count })}
                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-start text-sm">

                            <thead>
                                <tr className="border-b border-slate-500/30">
                                    {[
                                        'customer.accounts.currency',
                                        'customer.accounts.receivable',
                                        'customer.accounts.payable',
                                        'customer.accounts.status',
                                        'customer.accounts.actions',
                                    ].map(label => (
                                        <th key={label} className="p-3">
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
                                        <td className="p-3 font-bold">
                                            {account.currency}
                                        </td>

                                        <td dir="ltr" className="p-3">
                                            {account.receivable_account_code}
                                        </td>

                                        <td dir="ltr" className="p-3">
                                            {account.payable_account_code}
                                        </td>

                                        <td className="p-3">
                                            {account.is_active
                                                ? t('customer.accounts.active')
                                                : t('customer.accounts.inactive')}
                                        </td>

                                        <td className="p-3">
                                            <button
                                                type="button"
                                                onClick={() =>
                                                    setSelectedId(account.id)
                                                }
                                                className="text-blue-500"
                                            >
                                                {t('customer.accounts.view')}
                                            </button>
                                        </td>

                                    </tr>
                                ))}
                            </tbody>

                        </table>

                    </div>

                    {!accounts.data.results.length && (
                        <p className="py-4 opacity-70">
                            {t('customer.accounts.empty')}
                        </p>
                    )}

                    <div className="flex items-center gap-4">

                        <button
                            disabled={!accounts.data.has_previous}
                            onClick={() => setPage(value => value - 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            {t('customer.accounts.previous')}
                        </button>

                        <span>
                            {t('customer.accounts.page', {
                                page: accounts.data.page,
                                total: accounts.data.total_pages,
                            })}
                        </span>

                        <button
                            disabled={!accounts.data.has_next}
                            onClick={() => setPage(value => value + 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            {t('customer.accounts.next')}
                        </button>

                    </div>

                </>
            )}

            {selectedId > 0 && (
                <div className="space-y-6">

                    <section className="rounded-xl border border-slate-500/30 p-5">
                        <CustomerBalance
                            key={selectedId}
                            accountId={selectedId}
                        />
                    </section>

                    <CustomerFinancialForm
                        key={`financial-${selectedId}`}
                        accountId={selectedId}
                        customerActive={customer.is_active}
                        darkMode={darkMode}
                    />

                    <section className="rounded-xl border border-slate-500/30 p-5">
                        <CustomerStatement
                            key={selectedId}
                            accountId={selectedId}
                        />
                    </section>

                </div>
            )}

        </div>
    );
}

import { useState, useRef } from 'react';
import type { FormEvent } from 'react';
import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

import {
    useCustomers,
    useCreateCustomer,
    useUpdateCustomer,
    useCustomerPermissions,
} from '../../../hooks/useCustomers';

import { getApiErrorMessage } from '../../../lib/apiErrors';
import type { Customer, CustomerCreate } from '../../../types/customers';

interface Props {
    darkMode: boolean;
    selectedId: number;
    onSelect: (id: number) => void;
}

const emptyForm: CustomerCreate = {
    code: '',
    name: '',
    province: '',
    city: '',
    phone: '',
    address: '',
    notes: '',
};

export default function CustomerManagement({
    darkMode,
    selectedId,
    onSelect,
}: Props) {

    const { t, direction, errorText } = useExchangeLocalization();

    const { canManage } = useCustomerPermissions();

    const [search, setSearch] = useState('');
    const [page, setPage] = useState(1);
    const [showForm, setShowForm] = useState(false);
    const [editingId, setEditingId] = useState(0);
    const [form, setForm] = useState<CustomerCreate>(emptyForm);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    const lock = useRef(false);

    const customers = useCustomers({
        search: search.trim() || undefined,
        page,
        page_size: 25,
    });

    const create = useCreateCustomer();
    const update = useUpdateCustomer();

    const busy = create.isPending || update.isPending;

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    function openNew() {
        setEditingId(0);
        setForm({ ...emptyForm });
        setError('');
        setMessage('');
        setShowForm(true);
    }

    function openEdit(customer: Customer) {
        setEditingId(customer.id);
        setForm({
            code: customer.code,
            name: customer.name,
            province: customer.province,
            city: customer.city,
            phone: customer.phone,
            address: customer.address,
            notes: customer.notes,
        });
        setError('');
        setMessage('');
        setShowForm(true);
    }

    async function submit(event: FormEvent) {

        event.preventDefault();

        if (!canManage || lock.current) return;

        lock.current = true;
        setError('');
        setMessage('');

        try {
            const { code, ...details } = form;

            const result = editingId
                ? await update.mutateAsync({
                    id: editingId,
                    data: details,
                })
                : await create.mutateAsync({
                    ...details,
                    code: code.trim().toUpperCase(),
                });

            onSelect(result.id);
            setMessage(editingId
                ? 'customer.management.updated'
                : 'customer.management.created');
            setShowForm(false);

        } catch (err) {
            setError(getApiErrorMessage(err));
        } finally {
            lock.current = false;
        }
    }

    const fields = [
        ['code', 'customer.management.codeField', 12],
        ['name', 'customer.management.nameField', 150],
        ['province', 'customer.management.province', 100],
        ['city', 'customer.management.city', 100],
        ['phone', 'customer.management.phone', 30],
        ['address', 'customer.management.address', 1000],
        ['notes', 'customer.management.notes', 2000],
    ] as const;

    return (
        <div dir={direction} className="space-y-5">

            <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-xl font-bold">
                    {t('customer.management.listTitle')}
                </h2>

                {canManage && (
                    <button
                        type="button"
                        disabled={busy}
                        onClick={openNew}
                        className="rounded-lg bg-blue-600 px-4 py-2 text-white"
                    >
                        {t('customer.management.add')}
                    </button>
                )}
            </div>

            {message && (
                <p role="status" className="text-emerald-500">
                    {t(message)}
                </p>
            )}

            {error && (
                <p role="alert" className="text-red-500">
                    {errorText(error)}
                </p>
            )}

            {showForm && canManage && (
                <form
                    onSubmit={submit}
                    className="space-y-4 rounded-xl border border-slate-500/30 p-4"
                >
                    <h3 className="font-bold">
                        {editingId ? t('customer.management.editTitle') : t('customer.management.new')}
                    </h3>

                    <div className="grid gap-4 md:grid-cols-2">
                        {fields.map(([key, label, maxLength]) => (
                            <label key={key} className="space-y-1">
                                <span className="text-sm">{t(label)}</span>
                                <input
                                    className={inputClass}
                                    dir={key === 'code' || key === 'phone' ? 'ltr' : 'auto'}
                                    value={form[key] ?? ''}
                                    maxLength={maxLength}
                                    required={['code', 'name'].includes(key)}
                                    disabled={busy || (key === 'code' && editingId > 0)}
                                    onChange={event => setForm(previous => ({
                                        ...previous,
                                        [key]: event.target.value,
                                    }))}
                                />
                            </label>
                        ))}
                    </div>

                    <div className="flex gap-3">
                        <button
                            disabled={busy}
                            className="rounded-lg bg-blue-600 px-4 py-2 text-white"
                        >
                            {busy ? t('customer.management.saving') : t('customer.management.save')}
                        </button>

                        <button
                            type="button"
                            disabled={busy}
                            onClick={() => setShowForm(false)}
                            className="rounded-lg border px-4 py-2"
                        >
                            {t('customer.management.cancel')}
                        </button>
                    </div>
                </form>
            )}

            <input
                className={inputClass}
                aria-label={t('customer.management.search')}
                placeholder={t('customer.management.searchPlaceholder')}
                maxLength={150}
                value={search}
                onChange={event => {
                    setSearch(event.target.value);
                    setPage(1);
                }}
            />

            {customers.isPending && <p>{t('customer.management.loading')}</p>}

            {customers.isError && (
                <p className="text-red-500">
                    {errorText(getApiErrorMessage(customers.error))}
                </p>
            )}

            {customers.data && (
                <>
                    <p className="text-sm opacity-70">
                        {t('customer.management.total', { count: customers.data.count })}
                    </p>

                    <div className="overflow-x-auto">
                        <table className="w-full text-start text-sm">
                            <thead>
                                <tr className="border-b border-slate-500/30">
                                    {['customer.management.code', 'customer.management.name', 'customer.management.province', 'customer.management.phone', 'customer.management.status', 'customer.management.actions'].map(label => (
                                        <th key={label} className="p-3">{t(label)}</th>
                                    ))}
                                </tr>
                            </thead>
                            <tbody>
                                {customers.data.results.map(customer => (
                                    <tr
                                        key={customer.id}
                                        className={`border-b border-slate-500/20 ${
                                            selectedId === customer.id ? 'bg-blue-500/10' : ''
                                        }`}
                                    >
                                        <td dir="ltr" className="p-3 font-medium">{customer.code}</td>
                                        <td className="p-3">{customer.name}</td>
                                        <td className="p-3">{customer.province}</td>
                                        <td dir="ltr" className="p-3">{customer.phone || '-'}</td>
                                        <td className="p-3">
                                            {customer.is_active ? t('customer.management.active') : t('customer.management.inactive')}
                                        </td>
                                        <td className="space-x-3 whitespace-nowrap p-3 rtl:space-x-reverse">
                                            <button
                                                onClick={() => onSelect(customer.id)}
                                                className="text-blue-500"
                                            >
                                                {t('customer.management.view')}
                                            </button>

                                            {canManage && (
                                                <button
                                                    disabled={busy}
                                                    onClick={() => openEdit(customer)}
                                                    className="text-blue-500"
                                                >
                                                    {t('customer.management.edit')}
                                                </button>
                                            )}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    {!customers.data.results.length && (
                        <p className="py-4 opacity-70">{t('customer.management.empty')}</p>
                    )}

                    <div className="flex items-center gap-4">
                        <button
                            disabled={!customers.data.has_previous}
                            onClick={() => setPage(value => value - 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            {t('customer.management.previous')}
                        </button>

                        <span>
                            {t('customer.management.page', {
                                page: customers.data.page,
                                total: customers.data.total_pages,
                            })}
                        </span>

                        <button
                            disabled={!customers.data.has_next}
                            onClick={() => setPage(value => value + 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            {t('customer.management.next')}
                        </button>
                    </div>
                </>
            )}
        </div>
    );
}

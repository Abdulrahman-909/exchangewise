import { useState, useRef } from 'react';
import type { FormEvent } from 'react';

import {
    usePartners,
    useCreatePartner,
    useUpdatePartner,
    usePartnerPermissions,
} from '../../../hooks/usePartners';

import { getApiErrorMessage } from '../../../lib/apiErrors';
import type { Partner, PartnerCreate } from '../../../types/partners';

interface Props {
    darkMode: boolean;
    selectedId: number;
    onSelect: (id: number) => void;
}

const emptyForm: PartnerCreate = {
    code: '',
    name: '',
    province: '',
    city: '',
    contact_person: '',
    phone: '',
    address: '',
    notes: '',
};

export default function PartnerManagement({
    darkMode,
    selectedId,
    onSelect,
}: Props) {

    const { canManage } = usePartnerPermissions();

    const [search, setSearch] = useState('');
    const [page, setPage] = useState(1);
    const [showForm, setShowForm] = useState(false);
    const [editingId, setEditingId] = useState(0);
    const [form, setForm] = useState<PartnerCreate>(emptyForm);
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');

    const lock = useRef(false);

    const partners = usePartners({
        search: search.trim() || undefined,
        page,
        page_size: 25,
    });

    const create = useCreatePartner();
    const update = useUpdatePartner();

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

    function openEdit(partner: Partner) {
        setEditingId(partner.id);
        setForm({
            code: partner.code,
            name: partner.name,
            province: partner.province,
            city: partner.city,
            contact_person: partner.contact_person,
            phone: partner.phone,
            address: partner.address,
            notes: partner.notes,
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
                ? 'Partner updated successfully.'
                : 'Partner created successfully.');
            setShowForm(false);

        } catch (err) {
            setError(getApiErrorMessage(err));
        } finally {
            lock.current = false;
        }
    }

    const fields = [
        ['code', 'Partner Code', 12],
        ['name', 'Partner Name', 150],
        ['province', 'Province', 100],
        ['city', 'City', 100],
        ['contact_person', 'Contact Person', 150],
        ['phone', 'Phone', 30],
        ['address', 'Address', 1000],
        ['notes', 'Notes', 2000],
    ] as const;

    return (
        <div className="space-y-5">

            <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-xl font-bold">
                    Exchange Partners
                </h2>

                {canManage && (
                    <button
                        type="button"
                        disabled={busy}
                        onClick={openNew}
                        className="rounded-lg bg-blue-600 px-4 py-2 text-white"
                    >
                        + New Partner
                    </button>
                )}
            </div>

            {message && (
                <p role="status" className="text-emerald-500">
                    {message}
                </p>
            )}

            {error && (
                <p role="alert" className="text-red-500">
                    {error}
                </p>
            )}

            {showForm && canManage && (
                <form
                    onSubmit={submit}
                    className="space-y-4 rounded-xl border border-slate-500/30 p-4"
                >
                    <h3 className="font-bold">
                        {editingId ? 'Edit Partner' : 'New Partner'}
                    </h3>

                    <div className="grid gap-4 md:grid-cols-2">
                        {fields.map(([key, label, maxLength]) => (
                            <label key={key} className="space-y-1">
                                <span className="text-sm">{label}</span>
                                <input
                                    className={inputClass}
                                    value={form[key] ?? ''}
                                    maxLength={maxLength}
                                    required={['code', 'name', 'province'].includes(key)}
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
                            {busy ? 'Saving...' : 'Save Partner'}
                        </button>

                        <button
                            type="button"
                            disabled={busy}
                            onClick={() => setShowForm(false)}
                            className="rounded-lg border px-4 py-2"
                        >
                            Cancel
                        </button>
                    </div>
                </form>
            )}

            <input
                className={inputClass}
                placeholder="Search by code, name or province..."
                maxLength={150}
                value={search}
                onChange={event => {
                    setSearch(event.target.value);
                    setPage(1);
                }}
            />

            {partners.isPending && <p>Loading partners...</p>}

            {partners.isError && (
                <p className="text-red-500">
                    {getApiErrorMessage(partners.error)}
                </p>
            )}

            {partners.data && (
                <>
                    <p className="text-sm opacity-70">
                        Total matching partners: {partners.data.count}
                    </p>

                    <div className="overflow-x-auto">
                        <table className="w-full text-left text-sm">
                            <thead>
                                <tr className="border-b border-slate-500/30">
                                    {['Code', 'Name', 'Province', 'Phone', 'Status', 'Actions'].map(label => (
                                        <th key={label} className="p-3">{label}</th>
                                    ))}
                                </tr>
                            </thead>
                            <tbody>
                                {partners.data.results.map(partner => (
                                    <tr
                                        key={partner.id}
                                        className={`border-b border-slate-500/20 ${
                                            selectedId === partner.id ? 'bg-blue-500/10' : ''
                                        }`}
                                    >
                                        <td className="p-3 font-medium">{partner.code}</td>
                                        <td className="p-3">{partner.name}</td>
                                        <td className="p-3">{partner.province}</td>
                                        <td className="p-3">{partner.phone || '-'}</td>
                                        <td className="p-3">
                                            {partner.is_active ? 'Active' : 'Inactive'}
                                        </td>
                                        <td className="space-x-3 whitespace-nowrap p-3">
                                            <button
                                                onClick={() => onSelect(partner.id)}
                                                className="text-blue-500"
                                            >
                                                View
                                            </button>

                                            {canManage && (
                                                <button
                                                    disabled={busy}
                                                    onClick={() => openEdit(partner)}
                                                    className="text-blue-500"
                                                >
                                                    Edit
                                                </button>
                                            )}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    {!partners.data.results.length && (
                        <p className="py-4 opacity-70">No partners found.</p>
                    )}

                    <div className="flex items-center gap-4">
                        <button
                            disabled={!partners.data.has_previous}
                            onClick={() => setPage(value => value - 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            Previous
                        </button>

                        <span>
                            Page {partners.data.page} of {partners.data.total_pages}
                        </span>

                        <button
                            disabled={!partners.data.has_next}
                            onClick={() => setPage(value => value + 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            Next
                        </button>
                    </div>
                </>
            )}
        </div>
    );
}

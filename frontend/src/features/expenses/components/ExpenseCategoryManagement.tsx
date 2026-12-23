import {
    useRef,
    useState,
} from 'react';

import type { FormEvent } from 'react';

import {
    useExpenseCategories,
    useCreateExpenseCategory,
    useUpdateExpenseCategory,
    useExpensePermissions,
} from '../../../hooks/useExpenses';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    ExpenseCategory,
    ExpenseCategoryCreate,
    ExpenseCategoryKind,
} from '../../../types/expenses';


type CategoryForm =
    Required<ExpenseCategoryCreate> & {
        is_active: boolean;
    };


function emptyForm(): CategoryForm {

    return {
        code: '',
        name_en: '',
        name_fa: '',
        kind: 'expense',
        description: '',
        is_active: true,
    };
}


function kindLabel(
    kind: ExpenseCategoryKind,
): string {

    return kind === 'income'
        ? 'Income'
        : 'Expense';
}


export default function ExpenseCategoryManagement({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const { canManage } =
        useExpensePermissions();

    const [showForm, setShowForm] = useState(false);

    const [editingId, setEditingId] = useState(0);

    const [form, setForm] =
        useState<CategoryForm>(emptyForm);

    const [search, setSearch] = useState('');

    const [kind, setKind] =
        useState<ExpenseCategoryKind | ''>('');

    const [status, setStatus] =
        useState<'all' | 'active' | 'inactive'>('all');

    const [page, setPage] = useState(1);

    const [error, setError] = useState('');

    const [message, setMessage] = useState('');

    const lock = useRef(false);

    const categories = useExpenseCategories({

        search: search.trim() || undefined,

        kind: kind || undefined,

        is_active:
            status === 'all'
                ? undefined
                : status === 'active',

        page,
        page_size: 25,
    });

    const create = useCreateExpenseCategory();

    const update = useUpdateExpenseCategory();

    const busy =
        create.isPending || update.isPending;

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const primaryButton =
        'rounded-lg bg-blue-600 px-4 py-2 text-white disabled:opacity-40';

    const secondaryButton =
        'rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-40';


    function openNew() {

        setEditingId(0);
        setForm(emptyForm());
        setError('');
        setMessage('');
        setShowForm(true);
    }


    function openEdit(
        category: ExpenseCategory,
    ) {

        setEditingId(category.id);

        setForm({

            code: category.code,

            name_en: category.name_en,

            name_fa: category.name_fa,

            kind: category.kind,

            description: category.description,

            is_active: category.is_active,
        });

        setError('');
        setMessage('');
        setShowForm(true);
    }


    function resetFilters() {

        setSearch('');
        setKind('');
        setStatus('all');
        setPage(1);
    }


    async function submit(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (!canManage || lock.current) {
            return;
        }

        setError('');
        setMessage('');

        const code =
            form.code.trim().toUpperCase();

        const name_en =
            form.name_en.trim();

        if (!/^[A-Z0-9][A-Z0-9_-]{0,19}$/.test(code)) {

            setError(
                'Enter a valid category code using up to 20 letters, numbers, underscores or hyphens.',
            );

            return;
        }

        if (!name_en) {

            setError(
                'The English category name is required.',
            );

            return;
        }

        lock.current = true;

        try {

            const details = {

                name_en,

                name_fa: form.name_fa.trim(),

                description: form.description.trim(),
            };

            if (editingId) {

                await update.mutateAsync({

                    id: editingId,

                    data: {
                        ...details,
                        is_active: form.is_active,
                    },
                });

                setMessage(
                    'Category updated successfully.',
                );

            } else {

                await create.mutateAsync({

                    ...details,

                    code,

                    kind: form.kind,
                });

                setMessage(
                    'Category created successfully.',
                );
            }

            setShowForm(false);

            setForm(emptyForm());

            setEditingId(0);

            resetFilters();

        } catch (err) {

            setError(
                getApiErrorMessage(err),
            );

        } finally {

            lock.current = false;
        }
    }


    return (
        <div className="space-y-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">
                    Income and Expense Categories
                </h2>

                <div className="flex flex-wrap gap-2">

                    <button
                        type="button"
                        className={secondaryButton}
                        disabled={busy || categories.isFetching}
                        onClick={() => {
                            void categories.refetch();
                        }}
                    >
                        Refresh
                    </button>

                    {canManage && (
                        <button
                            type="button"
                            className={primaryButton}
                            disabled={busy}
                            onClick={openNew}
                        >
                            + New Category
                        </button>
                    )}

                </div>

            </div>

            {message && (
                <p
                    role="status"
                    className="text-emerald-500"
                >
                    {message}
                </p>
            )}

            {error && (
                <p
                    role="alert"
                    className="text-red-500"
                >
                    {error}
                </p>
            )}

            {showForm && canManage && (

                <form
                    onSubmit={submit}
                    className="space-y-4 rounded-xl border border-slate-500/30 p-4"
                >

                    <h3 className="font-bold">
                        {editingId
                            ? 'Edit Category'
                            : 'Create Category'}
                    </h3>

                    <div className="grid gap-4 md:grid-cols-2">

                        <label className="space-y-1">

                            <span>Category code</span>

                            <input
                                className={inputClass}
                                required
                                maxLength={20}
                                disabled={busy || editingId > 0}
                                value={form.code}
                                onChange={event =>
                                    setForm(previous => ({
                                        ...previous,
                                        code: event.target.value.toUpperCase(),
                                    }))
                                }
                            />

                        </label>

                        <label className="space-y-1">

                            <span>Category type</span>

                            <select
                                className={inputClass}
                                disabled={busy || editingId > 0}
                                value={form.kind}
                                onChange={event =>
                                    setForm(previous => ({
                                        ...previous,
                                        kind: event.target.value as ExpenseCategoryKind,
                                    }))
                                }
                            >
                                <option value="expense">
                                    Expense
                                </option>

                                <option value="income">
                                    Income
                                </option>

                            </select>

                        </label>

                        <label className="space-y-1">

                            <span>English name</span>

                            <input
                                className={inputClass}
                                required
                                maxLength={150}
                                disabled={busy}
                                value={form.name_en}
                                onChange={event =>
                                    setForm(previous => ({
                                        ...previous,
                                        name_en: event.target.value,
                                    }))
                                }
                            />

                        </label>

                        <label className="space-y-1">

                            <span>Dari name</span>

                            <input
                                className={inputClass}
                                dir="rtl"
                                maxLength={150}
                                disabled={busy}
                                value={form.name_fa}
                                onChange={event =>
                                    setForm(previous => ({
                                        ...previous,
                                        name_fa: event.target.value,
                                    }))
                                }
                            />

                        </label>

                    </div>

                    <label className="block space-y-1">

                        <span>Description</span>

                        <textarea
                            className={inputClass}
                            rows={3}
                            maxLength={1000}
                            disabled={busy}
                            value={form.description}
                            onChange={event =>
                                setForm(previous => ({
                                    ...previous,
                                    description: event.target.value,
                                }))
                            }
                        />

                    </label>

                    {editingId > 0 && (

                        <>

                            <label className="flex items-center gap-2">

                                <input
                                    type="checkbox"
                                    checked={form.is_active}
                                    disabled={busy}
                                    onChange={event =>
                                        setForm(previous => ({
                                            ...previous,
                                            is_active: event.target.checked,
                                        }))
                                    }
                                />

                                Category is active

                            </label>

                            <p className="text-sm opacity-70">
                                Category code and type cannot
                                be changed after creation.
                                Inactive categories remain
                                available in historical records.
                            </p>

                        </>

                    )}

                    <div className="flex flex-wrap gap-3">

                        <button
                            type="submit"
                            disabled={busy}
                            className={primaryButton}
                        >
                            {busy
                                ? 'Saving...'
                                : 'Save Category'}
                        </button>

                        <button
                            type="button"
                            disabled={busy}
                            className={secondaryButton}
                            onClick={() => {
                                setShowForm(false);
                                setError('');
                            }}
                        >
                            Cancel
                        </button>

                    </div>

                </form>

            )}

            <div className="grid gap-3 md:grid-cols-3">

                <label className="space-y-1">

                    <span>Search categories</span>

                    <input
                        className={inputClass}
                        placeholder="Code or name"
                        maxLength={150}
                        value={search}
                        onChange={event => {
                            setSearch(event.target.value);
                            setPage(1);
                        }}
                    />

                </label>

                <label className="space-y-1">

                    <span>Category type</span>

                    <select
                        className={inputClass}
                        value={kind}
                        onChange={event => {

                            setKind(
                                event.target.value as ExpenseCategoryKind | '',
                            );

                            setPage(1);
                        }}
                    >
                        <option value="">All types</option>

                        <option value="income">
                            Income
                        </option>

                        <option value="expense">
                            Expense
                        </option>

                    </select>

                </label>

                <label className="space-y-1">

                    <span>Category status</span>

                    <select
                        className={inputClass}
                        value={status}
                        onChange={event => {

                            setStatus(
                                event.target.value as
                                    'all' | 'active' | 'inactive',
                            );

                            setPage(1);
                        }}
                    >
                        <option value="all">
                            All statuses
                        </option>

                        <option value="active">
                            Active
                        </option>

                        <option value="inactive">
                            Inactive
                        </option>

                    </select>

                </label>

            </div>

            <button
                type="button"
                className={secondaryButton}
                onClick={resetFilters}
            >
                Reset Filters
            </button>

            {categories.isPending && (
                <p>Loading categories...</p>
            )}

            {categories.isError && (
                <p
                    role="alert"
                    className="text-red-500"
                >
                    {getApiErrorMessage(categories.error)}
                </p>
            )}

            {categories.data && (

                <>

                    <p className="text-sm opacity-70">
                        Total matching categories: {categories.data.count}
                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-left text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'Code',
                                        'English name',
                                        'Dari name',
                                        'Type',
                                        'Status',
                                        'Actions',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            className="p-3"
                                        >
                                            {label}
                                        </th>

                                    ))}

                                </tr>

                            </thead>

                            <tbody>

                                {categories.data.results.map(category => (

                                    <tr
                                        key={category.id}
                                        className="border-b border-slate-500/20"
                                    >

                                        <td className="p-3 font-medium">
                                            {category.code}
                                        </td>

                                        <td className="p-3">
                                            {category.name_en}
                                        </td>

                                        <td className="p-3">
                                            {category.name_fa || '-'}
                                        </td>

                                        <td className="p-3">

                                            <span
                                                className={`rounded-full px-3 py-1 ${
                                                    category.kind === 'income'
                                                        ? 'bg-emerald-500/10 text-emerald-600'
                                                        : 'bg-amber-500/10 text-amber-600'
                                                }`}
                                            >
                                                {kindLabel(category.kind)}
                                            </span>

                                        </td>

                                        <td className="p-3">

                                            <span
                                                className={
                                                    category.is_active
                                                        ? 'text-emerald-500'
                                                        : 'text-slate-500'
                                                }
                                            >
                                                {category.is_active
                                                    ? 'Active'
                                                    : 'Inactive'}
                                            </span>

                                        </td>

                                        <td className="p-3">

                                            {canManage && (

                                                <button
                                                    type="button"
                                                    disabled={busy}
                                                    onClick={() =>
                                                        openEdit(category)
                                                    }
                                                    className="text-blue-500 disabled:opacity-40"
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

                    {!categories.data.results.length && (
                        <p className="py-4 opacity-70">
                            No categories found.
                        </p>
                    )}

                    <div className="flex flex-wrap items-center gap-3">

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={
                                !categories.data.has_previous ||
                                categories.isFetching
                            }
                            onClick={() =>
                                setPage(previous =>
                                    Math.max(1, previous - 1)
                                )
                            }
                        >
                            Previous
                        </button>

                        <span>
                            Page {categories.data.page} of {categories.data.total_pages}
                        </span>

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={
                                !categories.data.has_next ||
                                categories.isFetching
                            }
                            onClick={() =>
                                setPage(previous => previous + 1)
                            }
                        >
                            Next
                        </button>

                    </div>

                </>

            )}

        </div>
    );
}

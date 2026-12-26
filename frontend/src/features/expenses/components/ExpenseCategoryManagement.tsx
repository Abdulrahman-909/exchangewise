import {
    useRef,
    useState,
} from 'react';

import type { FormEvent } from 'react';
import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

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
        ? 'expense.categories.income'
        : 'expense.categories.expense';
}


export default function ExpenseCategoryManagement({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const { t, direction, errorText } =
        useExchangeLocalization();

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
                'expense.categories.invalidCode',
            );

            return;
        }

        if (!name_en) {

            setError(
                'expense.categories.englishRequired',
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
                    'expense.categories.updated',
                );

            } else {

                await create.mutateAsync({

                    ...details,

                    code,

                    kind: form.kind,
                });

                setMessage(
                    'expense.categories.created',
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
        <div dir={direction} className="space-y-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">
                    {t('expense.categories.title')}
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
                        {t('expense.categories.refresh')}
                    </button>

                    {canManage && (
                        <button
                            type="button"
                            className={primaryButton}
                            disabled={busy}
                            onClick={openNew}
                        >
                            {t('expense.categories.new')}
                        </button>
                    )}

                </div>

            </div>

            {message && (
                <p
                    role="status"
                    className="text-emerald-500"
                >
                    {t(message)}
                </p>
            )}

            {error && (
                <p
                    role="alert"
                    className="text-red-500"
                >
                    {error === 'expense.categories.invalidCode' ||
                        error === 'expense.categories.englishRequired'
                        ? t(error)
                        : errorText(error)}
                </p>
            )}

            {showForm && canManage && (

                <form
                    onSubmit={submit}
                    className="space-y-4 rounded-xl border border-slate-500/30 p-4"
                >

                    <h3 className="font-bold">
                        {editingId
                            ? t('expense.categories.editTitle')
                            : t('expense.categories.createTitle')}
                    </h3>

                    <div className="grid gap-4 md:grid-cols-2">

                        <label className="space-y-1">

                            <span>{t('expense.categories.categoryCode')}</span>

                            <input
                                className={inputClass}
                                required
                                maxLength={20}
                                disabled={busy || editingId > 0}
                                dir="ltr"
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

                            <span>{t('expense.categories.categoryType')}</span>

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
                                    {t('expense.categories.expense')}
                                </option>

                                <option value="income">
                                    {t('expense.categories.income')}
                                </option>

                            </select>

                        </label>

                        <label className="space-y-1">

                            <span>{t('expense.categories.englishName')}</span>

                            <input
                                className={inputClass}
                                required
                                maxLength={150}
                                disabled={busy}
                                dir="ltr"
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

                            <span>{t('expense.categories.dariName')}</span>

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

                        <span>{t('expense.categories.description')}</span>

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

                                {t('expense.categories.activeCategory')}

                            </label>

                            <p className="text-sm opacity-70">
                                {t('expense.categories.editExplanation')}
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
                                ? t('expense.categories.saving')
                                : t('expense.categories.save')}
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
                            {t('expense.categories.cancel')}
                        </button>

                    </div>

                </form>

            )}

            <div className="grid gap-3 md:grid-cols-3">

                <label className="space-y-1">

                    <span>{t('expense.categories.search')}</span>

                    <input
                        className={inputClass}
                        placeholder={t('expense.categories.searchPlaceholder')}
                        maxLength={150}
                        value={search}
                        onChange={event => {
                            setSearch(event.target.value);
                            setPage(1);
                        }}
                    />

                </label>

                <label className="space-y-1">

                    <span>{t('expense.categories.categoryType')}</span>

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
                        <option value="">{t('expense.categories.allTypes')}</option>

                        <option value="income">
                            {t('expense.categories.income')}
                        </option>

                        <option value="expense">
                            {t('expense.categories.expense')}
                        </option>

                    </select>

                </label>

                <label className="space-y-1">

                    <span>{t('expense.categories.categoryStatus')}</span>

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
                            {t('expense.categories.allStatuses')}
                        </option>

                        <option value="active">
                            {t('expense.categories.active')}
                        </option>

                        <option value="inactive">
                            {t('expense.categories.inactive')}
                        </option>

                    </select>

                </label>

            </div>

            <button
                type="button"
                className={secondaryButton}
                onClick={resetFilters}
            >
                {t('expense.categories.reset')}
            </button>

            {categories.isPending && (
                <p>{t('expense.categories.loading')}</p>
            )}

            {categories.isError && (
                <p
                    role="alert"
                    className="text-red-500"
                >
                    {errorText(getApiErrorMessage(categories.error))}
                </p>
            )}

            {categories.data && (

                <>

                    <p className="text-sm opacity-70">
                        {t('expense.categories.total', { count: categories.data.count })}
                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-start text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'expense.categories.code',
                                        'expense.categories.englishName',
                                        'expense.categories.dariName',
                                        'expense.categories.type',
                                        'expense.categories.status',
                                        'expense.categories.actions',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            className="p-3"
                                        >
                                            {t(label)}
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

                                        <td dir="ltr" className="p-3 font-medium">
                                            {category.code}
                                        </td>

                                        <td dir="ltr" className="p-3">
                                            {category.name_en}
                                        </td>

                                        <td dir="rtl" className="p-3">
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
                                                {t(kindLabel(category.kind))}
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
                                                    ? t('expense.categories.active')
                                                    : t('expense.categories.inactive')}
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
                                                    {t('expense.categories.edit')}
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
                            {t('expense.categories.empty')}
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
                            {t('expense.categories.previous')}
                        </button>

                        <span>
                            {t('expense.categories.page', {
                                page: categories.data.page,
                                total: categories.data.total_pages,
                            })}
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
                            {t('expense.categories.next')}
                        </button>

                    </div>

                </>

            )}

        </div>
    );
}

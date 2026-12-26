import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
import { useState } from 'react';

import {
    useJournalEntries,
    useAllLedgerAccounts,
} from '../../../hooks/useAccounting';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    JournalFilters,
    JournalStatus,
    JournalSourceType,
} from '../../../types/accounting';

import JournalDetailPanel from './JournalDetailPanel';


const sources: JournalSourceType[] = [

    'manual',

    'opening',

    'exchange',

    'remittance',

    'treasury',

    'customer',

    'partner',

    'expense',

    'settlement',

    'reversal',
];


const initialFilters: JournalFilters = {

    page: 1,

    ordering: '-entry_date,-id',
};


export default function JournalHistory({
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
        useState<JournalFilters>({
            ...initialFilters,
        });

    const [filters, setFilters] =
        useState<JournalFilters>({
            ...initialFilters,
        });

    const [selectedId, setSelectedId] =
        useState(0);

    const [error, setError] =
        useState('');

    const journals =
        useJournalEntries(filters);

    const accounts =
        useAllLedgerAccounts({
            is_postable: true,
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
                'accounting.journal.invalidDates',
            );

            return;
        }

        setSelectedId(0);

        setFilters({

            ...draft,

            search: draft.search?.trim() || undefined,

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

                    {t('accounting.journal.title')}

                </h2>

                <button
                    type="button"
                    className={secondaryButton}
                    disabled={journals.isFetching}
                    onClick={() => {
                        void journals.refetch();
                    }}
                >
                    {t('accounting.journal.refresh')}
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

                        <span>{t('accounting.journal.journalStatus')}</span>

                        <select
                            className={inputClass}
                            value={draft.status ?? ''}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    status: event.target.value
                                        ? event.target.value as JournalStatus
                                        : undefined,
                                }))
                            }
                        >

                            <option value="">{t('accounting.journal.allStatuses')}</option>

                            <option value="posted">{t('accounting.journal.status.posted')}</option>

                            <option value="draft">{t('accounting.journal.status.draft')}</option>

                            <option value="reversed">{t('accounting.journal.status.reversed')}</option>

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>{t('accounting.journal.transactionSource')}</span>

                        <select
                            className={inputClass}
                            value={draft.source_type ?? ''}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    source_type: event.target.value
                                        ? event.target.value as JournalSourceType
                                        : undefined,
                                }))
                            }
                        >

                            <option value="">{t('accounting.journal.allSources')}</option>

                            {sources.map(source => (

                                <option
                                    key={source}
                                    value={source}
                                >

                                    {t('accounting.journal.source.' + source, { defaultValue: source })}

                                </option>

                            ))}

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>{t('accounting.journal.ledgerAccount')}</span>

                        <select
                            className={inputClass}
                            value={draft.account ?? ''}
                            disabled={accounts.isPending || accounts.isError}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    account:
                                        Number(event.target.value)
                                        || undefined,
                                }))
                            }
                        >

                            <option value="">{t('accounting.journal.allAccounts')}</option>

                            {accounts.data?.map(account => (

                                <option
                                    key={account.id}
                                    value={account.id}
                                >

                                    {account.code} - {language === 'fa'
                                        ? account.name_fa || account.name_en
                                        : account.name_en}

                                    {!account.is_active ? ' (' + t('accounting.journal.inactive') + ')' : ''}

                                </option>

                            ))}

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>{t('accounting.journal.fromDate')}</span>

                        <input
                            type="date"
                            dir="ltr"
                            className={inputClass}
                            value={draft.date_from ?? ''}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    date_from: event.target.value || undefined,
                                }))
                            }
                        />

                    </label>

                    <label className="space-y-1">

                        <span>{t('accounting.journal.toDate')}</span>

                        <input
                            type="date"
                            dir="ltr"
                            className={inputClass}
                            value={draft.date_to ?? ''}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    date_to: event.target.value || undefined,
                                }))
                            }
                        />

                    </label>

                    <label className="space-y-1">

                        <span>{t('accounting.journal.ordering')}</span>

                        <select
                            className={inputClass}
                            value={draft.ordering ?? '-entry_date,-id'}
                            onChange={event =>
                                setDraft(previous => ({

                                    ...previous,

                                    ordering: event.target.value,
                                }))
                            }
                        >

                            <option value="-entry_date,-id">

                                {t('accounting.journal.newest')}

                            </option>

                            <option value="entry_date,id">

                                {t('accounting.journal.oldest')}

                            </option>

                        </select>

                    </label>

                </div>

                <label className="block space-y-1">

                    <span>{t('accounting.journal.search')}</span>

                    <input
                        className={inputClass}
                        maxLength={150}
                        placeholder={t('accounting.journal.searchPlaceholder')}
                        value={draft.search ?? ''}
                        onChange={event =>
                            setDraft(previous => ({

                                ...previous,

                                search: event.target.value,
                            }))
                        }
                    />

                </label>

                <div className="flex flex-wrap gap-3">

                    <button
                        type="submit"
                        className="rounded-lg bg-blue-600 px-4 py-2 text-white"
                    >
                        {t('accounting.journal.apply')}
                    </button>

                    <button
                        type="button"
                        className={secondaryButton}
                        onClick={resetFilters}
                    >
                        {t('accounting.journal.reset')}
                    </button>

                </div>

            </form>

            {error && (

                <p role="alert" className="text-red-500">

                    {t(error)}

                </p>

            )}

            {accounts.isError && (

                <p role="alert" className="text-red-500">

                    {t('accounting.journal.accountFilterError')}

                </p>

            )}

            {journals.isPending && (

                <p>{t('accounting.journal.loading')}</p>

            )}

            {journals.isError && (

                <p role="alert" className="text-red-500">

                    {errorText(getApiErrorMessage(journals.error))}

                </p>

            )}

            {journals.data && (

                <>

                    <p className="text-sm opacity-70">

                        {t('accounting.journal.total', {
                            count: journals.data.count,
                        })}

                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-start text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'accounting.journal.journal',
                                        'accounting.journal.date',
                                        'accounting.journal.description',
                                        'accounting.journal.source',
                                        'accounting.journal.status',
                                        'accounting.journal.operator',
                                        'accounting.journal.details',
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

                                {journals.data.results.map(journal => (

                                    <tr
                                        key={journal.id}
                                        className={`border-b border-slate-500/20 ${
                                            selectedId === journal.id
                                                ? 'bg-blue-500/10'
                                                : ''
                                        }`}
                                    >

                                        <td className="whitespace-nowrap p-3 font-medium">

                                            {journal.entry_number}

                                        </td>

                                        <td className="whitespace-nowrap p-3">

                                            {date(journal.entry_date)}

                                        </td>

                                        <td className="p-3">

                                            {journal.description || '-'}

                                        </td>

                                        <td className="p-3 capitalize">

                                            {t('accounting.journal.source.' + journal.source_type, {
                                                defaultValue: journal.source_type,
                                            })}

                                        </td>

                                        <td className="p-3">

                                            <span className={`capitalize ${
                                                journal.status === 'posted'
                                                    ? 'text-emerald-500'
                                                    : journal.status === 'reversed'
                                                        ? 'text-amber-500'
                                                        : 'text-slate-500'
                                            }`}>

                                                {t('accounting.journal.status.' + journal.status, {
                                                    defaultValue: journal.status,
                                                })}

                                            </span>

                                        </td>

                                        <td className="p-3">

                                            {journal.created_by_username}

                                        </td>

                                        <td className="p-3">

                                            <button
                                                type="button"
                                                className="text-blue-500"
                                                onClick={() =>
                                                    setSelectedId(journal.id)
                                                }
                                            >

                                                {t('accounting.journal.view')}

                                            </button>

                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>

                    {!journals.data.results.length && (

                        <p className="py-4 opacity-70">

                            {t('accounting.journal.empty')}

                        </p>

                    )}

                    <div className="flex flex-wrap items-center gap-3">

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={!journals.data.previous || journals.isFetching}
                            onClick={() =>
                                changePage(
                                    Math.max(1, (filters.page ?? 1) - 1),
                                )
                            }
                        >

                            {t('accounting.journal.previous')}

                        </button>

                        <span>{t('accounting.journal.page', { page: filters.page ?? 1 })}</span>

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={!journals.data.next || journals.isFetching}
                            onClick={() =>
                                changePage(
                                    (filters.page ?? 1) + 1,
                                )
                            }
                        >

                            {t('accounting.journal.next')}

                        </button>

                    </div>

                </>

            )}

            {selectedId > 0 && (

                <JournalDetailPanel
                    key={selectedId}
                    journalId={selectedId}
                    onClose={() => setSelectedId(0)}
                    onSelectJournal={setSelectedId}
                />

            )}

        </div>

    );
}

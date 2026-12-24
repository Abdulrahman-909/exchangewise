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
                'The start date cannot be after the end date.',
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

                    General Journal

                </h2>

                <button
                    type="button"
                    className={secondaryButton}
                    disabled={journals.isFetching}
                    onClick={() => {
                        void journals.refetch();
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

                        <span>Journal status</span>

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

                            <option value="">All statuses</option>

                            <option value="posted">Posted</option>

                            <option value="draft">Draft</option>

                            <option value="reversed">Reversed</option>

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>Transaction source</span>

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

                            <option value="">All sources</option>

                            {sources.map(source => (

                                <option
                                    key={source}
                                    value={source}
                                >

                                    {source[0].toUpperCase() + source.slice(1)}

                                </option>

                            ))}

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>Ledger account</span>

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

                            <option value="">All accounts</option>

                            {accounts.data?.map(account => (

                                <option
                                    key={account.id}
                                    value={account.id}
                                >

                                    {account.code} - {account.name_en}

                                    {!account.is_active ? ' (Inactive)' : ''}

                                </option>

                            ))}

                        </select>

                    </label>

                    <label className="space-y-1">

                        <span>From date</span>

                        <input
                            type="date"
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

                        <span>To date</span>

                        <input
                            type="date"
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

                        <span>Ordering</span>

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

                                Newest first

                            </option>

                            <option value="entry_date,id">

                                Oldest first

                            </option>

                        </select>

                    </label>

                </div>

                <label className="block space-y-1">

                    <span>Search journals</span>

                    <input
                        className={inputClass}
                        maxLength={150}
                        placeholder="Journal number, description or reference"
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

            {accounts.isError && (

                <p role="alert" className="text-red-500">

                    Ledger account filters could not be loaded.

                </p>

            )}

            {journals.isPending && (

                <p>Loading journals...</p>

            )}

            {journals.isError && (

                <p role="alert" className="text-red-500">

                    {getApiErrorMessage(journals.error)}

                </p>

            )}

            {journals.data && (

                <>

                    <p className="text-sm opacity-70">

                        Total matching journals: {journals.data.count}

                    </p>

                    <div className="overflow-x-auto">

                        <table className="w-full text-left text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'Journal',
                                        'Date',
                                        'Description',
                                        'Source',
                                        'Status',
                                        'Operator',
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

                                            {journal.entry_date}

                                        </td>

                                        <td className="p-3">

                                            {journal.description || '-'}

                                        </td>

                                        <td className="p-3 capitalize">

                                            {journal.source_type}

                                        </td>

                                        <td className="p-3">

                                            <span className={`capitalize ${
                                                journal.status === 'posted'
                                                    ? 'text-emerald-500'
                                                    : journal.status === 'reversed'
                                                        ? 'text-amber-500'
                                                        : 'text-slate-500'
                                            }`}>

                                                {journal.status}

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

                                                View

                                            </button>

                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>

                    {!journals.data.results.length && (

                        <p className="py-4 opacity-70">

                            No journals found.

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

                            Previous

                        </button>

                        <span>Page {filters.page ?? 1}</span>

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

                            Next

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

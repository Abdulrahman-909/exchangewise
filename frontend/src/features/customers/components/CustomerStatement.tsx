import { useState } from 'react';

import { useCustomerStatement } from '../../../hooks/useCustomers';
import { formatMoney } from '../../../lib/treasuryMoney';
import { getApiErrorMessage } from '../../../lib/apiErrors';

interface Props {
    accountId: number;
}

export default function CustomerStatement({ accountId }: Props) {

    const [page, setPage] = useState(1);
    const [dateFrom, setDateFrom] = useState('');
    const [dateTo, setDateTo] = useState('');

    const statement = useCustomerStatement(accountId, {
        page,
        page_size: 25,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
    });

    return (
        <div className="space-y-4">

            <h3 className="text-lg font-bold">Account Statement</h3>

            <div className="flex flex-wrap items-center gap-4">
                <label className="space-y-1 text-sm">
                    <span>From</span>
                    <input
                        type="date"
                        value={dateFrom}
                        onChange={event => {
                            setDateFrom(event.target.value);
                            setPage(1);
                        }}
                        className="block rounded-lg border bg-transparent p-2"
                    />
                </label>

                <label className="space-y-1 text-sm">
                    <span>To</span>
                    <input
                        type="date"
                        value={dateTo}
                        onChange={event => {
                            setDateTo(event.target.value);
                            setPage(1);
                        }}
                        className="block rounded-lg border bg-transparent p-2"
                    />
                </label>

                <button
                    onClick={() => void statement.refetch()}
                    className="rounded-lg border px-4 py-2"
                >
                    Refresh
                </button>
            </div>

            {statement.isPending && <p>Loading statement...</p>}

            {statement.isError && (
                <p className="text-red-500">
                    {getApiErrorMessage(statement.error)}
                </p>
            )}

            {statement.data && (
                <>
                    <div className="overflow-x-auto">
                        <table className="w-full text-left text-sm">
                            <thead>
                                <tr className="border-b border-slate-500/30">
                                    {[
                                        'Date',
                                        'Journal',
                                        'Account',
                                        'Source',
                                        'Debit',
                                        'Credit',
                                        'Description',
                                    ].map(label => (
                                        <th key={label} className="p-3">
                                            {label}
                                        </th>
                                    ))}
                                </tr>
                            </thead>

                            <tbody>
                                {statement.data.results.map(line => (
                                    <tr
                                        key={line.id}
                                        className="border-b border-slate-500/20"
                                    >
                                        <td className="p-3">{line.entry_date}</td>
                                        <td className="p-3">{line.journal_number}</td>
                                        <td className="p-3">{line.account_type}</td>
                                        <td className="p-3">
                                            {line.source_type} ({line.journal_status})
                                        </td>
                                        <td className="p-3">{formatMoney(line.debit)}</td>
                                        <td className="p-3">{formatMoney(line.credit)}</td>
                                        <td className="p-3">{line.description || '-'}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    {!statement.data.results.length && (
                        <p className="py-4 opacity-70">
                            No journal entries found.
                        </p>
                    )}

                    <div className="flex items-center gap-4">
                        <button
                            disabled={!statement.data.has_previous}
                            onClick={() => setPage(value => value - 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            Previous
                        </button>

                        <span>
                            Page {statement.data.page} of {statement.data.total_pages}
                        </span>

                        <button
                            disabled={!statement.data.has_next}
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

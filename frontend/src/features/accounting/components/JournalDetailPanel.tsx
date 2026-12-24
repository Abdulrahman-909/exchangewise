import { useJournalEntry } from '../../../hooks/useAccounting';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import { formatMoney } from '../../../lib/treasuryMoney';

import type {
    JournalEntryLine,
} from '../../../types/accounting';


function decimalUnits(value: string): bigint {

    if (!/^[0-9]+([.][0-9]{1,6})?$/.test(value)) {

        throw new Error(
            'Invalid journal amount.',
        );
    }

    const [whole, fraction = ''] = value.split('.');

    return (

        BigInt(whole) * BigInt(1000000)

        + BigInt(fraction.padEnd(6, '0'))
    );
}


function displayUnits(units: bigint): string {

    const digits = units.toString().padStart(7, '0');

    return formatMoney(

        `${digits.slice(0, -6)}.${digits.slice(-6)}`,
    );
}


function CurrencyTotals({
    lines,
}: {
    lines: JournalEntryLine[];
}) {

    const totals = new Map<string, {

        debit: bigint;

        credit: bigint;
    }>();

    try {

        for (const line of lines) {

            if (!line.currency_code) {

                throw new Error(
                    'Missing journal currency.',
                );
            }

            const current = totals.get(line.currency_code) ?? {

                debit: BigInt(0),

                credit: BigInt(0),
            };

            current.debit += decimalUnits(line.debit);

            current.credit += decimalUnits(line.credit);

            totals.set(
                line.currency_code,
                current,
            );
        }

    } catch {

        return (

            <p role="alert" className="text-red-500">

                Journal totals could not be calculated.

            </p>

        );
    }

    if (!totals.size) {

        return null;
    }

    return (

        <div className="space-y-3">

            <h4 className="font-bold">

                Totals by currency

            </h4>

            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">

                {Array.from(totals.entries()).map(([currency, total]) => (

                    <div
                        key={currency}
                        className="space-y-2 rounded-xl border border-slate-500/30 p-4"
                    >

                        <p className="font-bold">

                            {currency}

                        </p>

                        <div className="flex justify-between gap-3">

                            <span>Debit</span>

                            <strong>{displayUnits(total.debit)}</strong>

                        </div>

                        <div className="flex justify-between gap-3">

                            <span>Credit</span>

                            <strong>{displayUnits(total.credit)}</strong>

                        </div>

                        <p className={
                            total.debit === total.credit
                                ? 'text-emerald-500'
                                : 'text-red-500'
                        }>

                            {total.debit === total.credit
                                ? 'Balanced'
                                : 'Unbalanced'}

                        </p>

                    </div>

                ))}

            </div>

        </div>

    );
}


export default function JournalDetailPanel({
    journalId,
    onClose,
    onSelectJournal,
}: {
    journalId: number;
    onClose: () => void;
    onSelectJournal: (id: number) => void;
}) {

    const detail = useJournalEntry(journalId);

    const journal = detail.data;

    return (

        <section className="space-y-5 rounded-xl border border-slate-500/30 p-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h3 className="text-lg font-bold">

                    Journal Details

                </h3>

                <button
                    type="button"
                    className="rounded-lg border border-slate-500/40 px-4 py-2"
                    onClick={onClose}
                >

                    Close

                </button>

            </div>

            {detail.isPending && (

                <p>Loading journal...</p>

            )}

            {detail.isError && (

                <p role="alert" className="text-red-500">

                    {getApiErrorMessage(detail.error)}

                </p>

            )}

            {journal && (

                <>

                    <dl className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

                        {[
                            ['Journal number', journal.entry_number],
                            ['Journal date', journal.entry_date],
                            ['Status', journal.status],
                            ['Transaction source', journal.source_type],
                            ['Source reference', journal.source_reference || '-'],
                            ['Operator', journal.created_by_username],
                            ['Posted by', journal.posted_by_username || '-'],
                            ['Description', journal.description || '-'],
                        ].map(([label, value]) => (

                            <div
                                key={label}
                                className="min-w-0 rounded-lg border border-slate-500/20 p-3"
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

                    {journal.reversal_of !== null && (

                        <div className="rounded-lg border border-amber-500/40 p-3">

                            Reversal of journal #{journal.reversal_of}

                            {' '}

                            <button
                                type="button"
                                className="text-blue-500"
                                onClick={() =>
                                    onSelectJournal(journal.reversal_of!)
                                }
                            >

                                View original journal

                            </button>

                        </div>

                    )}

                    <h4 className="font-bold">

                        Journal Lines

                    </h4>

                    <div className="overflow-x-auto">

                        <table className="w-full text-left text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'Line',
                                        'Account',
                                        'Currency',
                                        'Debit',
                                        'Credit',
                                        'Description',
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

                                {journal.lines.map(line => (

                                    <tr
                                        key={line.id}
                                        className="border-b border-slate-500/20"
                                    >

                                        <td className="p-3">

                                            {line.line_number}

                                        </td>

                                        <td className="p-3">

                                            <strong>{line.account_code}</strong>

                                            <p>{line.account_name}</p>

                                        </td>

                                        <td className="p-3">

                                            {line.currency_code || '-'}

                                        </td>

                                        <td className="whitespace-nowrap p-3">

                                            {formatMoney(line.debit)}

                                        </td>

                                        <td className="whitespace-nowrap p-3">

                                            {formatMoney(line.credit)}

                                        </td>

                                        <td className="p-3">

                                            {line.description || '-'}

                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>

                    {!journal.lines.length && (

                        <p className="opacity-70">

                            No journal lines found.

                        </p>

                    )}

                    <CurrencyTotals lines={journal.lines} />

                </>

            )}

        </section>

    );
}

import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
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

    const { t } = useExchangeLocalization();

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

                {t('accounting.journal.totalsError')}

            </p>

        );
    }

    if (!totals.size) {

        return null;
    }

    return (

        <div className="space-y-3">

            <h4 className="font-bold">

                {t('accounting.journal.totals')}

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

                            <span>{t('accounting.journal.debit')}</span>

                            <strong>{displayUnits(total.debit)}</strong>

                        </div>

                        <div className="flex justify-between gap-3">

                            <span>{t('accounting.journal.credit')}</span>

                            <strong>{displayUnits(total.credit)}</strong>

                        </div>

                        <p className={
                            total.debit === total.credit
                                ? 'text-emerald-500'
                                : 'text-red-500'
                        }>

                            {total.debit === total.credit
                                ? t('accounting.journal.balanced')
                                : t('accounting.journal.unbalanced')}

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

    const {
        t,
        date,
        errorText,
    } = useExchangeLocalization();

    const detail = useJournalEntry(journalId);

    const journal = detail.data;

    return (

        <section className="space-y-5 rounded-xl border border-slate-500/30 p-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h3 className="text-lg font-bold">

                    {t('accounting.journal.detailTitle')}

                </h3>

                <button
                    type="button"
                    className="rounded-lg border border-slate-500/40 px-4 py-2"
                    onClick={onClose}
                >

                    {t('accounting.journal.close')}

                </button>

            </div>

            {detail.isPending && (

                <p>{t('accounting.journal.loadingDetail')}</p>

            )}

            {detail.isError && (

                <p role="alert" className="text-red-500">

                    {errorText(getApiErrorMessage(detail.error))}

                </p>

            )}

            {journal && (

                <>

                    <dl className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

                        {[
                            ['accounting.journal.journalNumber', journal.entry_number],
                            ['accounting.journal.journalDate', date(journal.entry_date)],
                            ['accounting.journal.status',
                                t('accounting.journal.status.' + journal.status, {
                                    defaultValue: journal.status,
                                })],
                            ['accounting.journal.transactionSource',
                                t('accounting.journal.source.' + journal.source_type, {
                                    defaultValue: journal.source_type,
                                })],
                            ['accounting.journal.sourceReference', journal.source_reference || '-'],
                            ['accounting.journal.operator', journal.created_by_username],
                            ['accounting.journal.postedBy', journal.posted_by_username || '-'],
                            ['accounting.journal.description', journal.description || '-'],
                        ].map(([label, value]) => (

                            <div
                                key={label}
                                className="min-w-0 rounded-lg border border-slate-500/20 p-3"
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

                    {journal.reversal_of !== null && (

                        <div className="rounded-lg border border-amber-500/40 p-3">

                            {t('accounting.journal.reversalOf', {
                                id: journal.reversal_of,
                            })}

                            {' '}

                            <button
                                type="button"
                                className="text-blue-500"
                                onClick={() =>
                                    onSelectJournal(journal.reversal_of!)
                                }
                            >

                                {t('accounting.journal.viewOriginal')}

                            </button>

                        </div>

                    )}

                    <h4 className="font-bold">

                        {t('accounting.journal.lines')}

                    </h4>

                    <div className="overflow-x-auto">

                        <table className="w-full text-start text-sm">

                            <thead>

                                <tr className="border-b border-slate-500/30">

                                    {[
                                        'accounting.journal.line',
                                        'accounting.journal.account',
                                        'accounting.journal.currency',
                                        'accounting.journal.debit',
                                        'accounting.journal.credit',
                                        'accounting.journal.description',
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

                            {t('accounting.journal.emptyLines')}

                        </p>

                    )}

                    <CurrencyTotals lines={journal.lines} />

                </>

            )}

        </section>

    );
}

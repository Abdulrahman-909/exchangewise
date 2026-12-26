import { useState } from 'react';
import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

import { useCustomerStatement } from '../../../hooks/useCustomers';
import { formatMoney } from '../../../lib/treasuryMoney';
import { getApiErrorMessage } from '../../../lib/apiErrors';

interface Props {
    accountId: number;
}

export default function CustomerStatement({ accountId }: Props) {

    const { t, direction, date, errorText } = useExchangeLocalization();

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
        <div dir={direction} className="space-y-4">

            <h3 className="text-lg font-bold">{t('customer.statement.title')}</h3>

            <div className="flex flex-wrap items-center gap-4">
                <label className="space-y-1 text-sm">
                    <span>{t('customer.statement.from')}</span>
                    <input
                        type="date"
                        dir="ltr"
                        value={dateFrom}
                        onChange={event => {
                            setDateFrom(event.target.value);
                            setPage(1);
                        }}
                        className="block rounded-lg border bg-transparent p-2"
                    />
                </label>

                <label className="space-y-1 text-sm">
                    <span>{t('customer.statement.to')}</span>
                    <input
                        type="date"
                        dir="ltr"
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
                    {t('customer.statement.refresh')}
                </button>
            </div>

            {statement.isPending && <p role="status">{t('customer.statement.loading')}</p>}

            {statement.isError && (
                <p role="alert" className="text-red-500">
                    {errorText(getApiErrorMessage(statement.error))}
                </p>
            )}

            {statement.data && (
                <>
                    <div className="overflow-x-auto">
                        <table className="w-full text-start text-sm">
                            <thead>
                                <tr className="border-b border-slate-500/30">
                                    {[
                                        'customer.statement.date',
                                        'customer.statement.journal',
                                        'customer.statement.account',
                                        'customer.statement.source',
                                        'customer.statement.debit',
                                        'customer.statement.credit',
                                        'customer.statement.description',
                                    ].map(label => (
                                        <th key={label} className="p-3">
                                            {t(label)}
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
                                        <td className="p-3">{date(line.entry_date)}</td>
                                        <td dir="ltr" className="p-3">{line.journal_number}</td>
                                        <td className="p-3">{t('customer.statement.account.' + line.account_type, { defaultValue: line.account_type })}</td>
                                        <td className="p-3">
                                            {t('customer.statement.source.' + line.source_type, {
                                                defaultValue: line.source_type,
                                            })} ({t('customer.statement.status.' + line.journal_status, {
                                                defaultValue: line.journal_status,
                                            })})
                                        </td>
                                        <td dir="ltr" className="p-3">{formatMoney(line.debit)}</td>
                                        <td dir="ltr" className="p-3">{formatMoney(line.credit)}</td>
                                        <td className="p-3">{line.description || '-'}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    {!statement.data.results.length && (
                        <p className="py-4 opacity-70">
                            {t('customer.statement.empty')}
                        </p>
                    )}

                    <div className="flex items-center gap-4">
                        <button
                            disabled={!statement.data.has_previous}
                            onClick={() => setPage(value => value - 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            {t('customer.statement.previous')}
                        </button>

                        <span>
                            {t('customer.statement.page', {
                                page: statement.data.page,
                                total: statement.data.total_pages,
                            })}
                        </span>

                        <button
                            disabled={!statement.data.has_next}
                            onClick={() => setPage(value => value + 1)}
                            className="rounded border px-3 py-2 disabled:opacity-40"
                        >
                            {t('customer.statement.next')}
                        </button>
                    </div>
                </>
            )}
        </div>
    );
}

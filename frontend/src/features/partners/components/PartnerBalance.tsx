import { useState } from 'react';

import { usePartnerBalance } from '../../../hooks/usePartners';
import { formatMoney } from '../../../lib/treasuryMoney';
import { getApiErrorMessage } from '../../../lib/apiErrors';

interface Props {
    accountId: number;
}

export default function PartnerBalance({ accountId }: Props) {

    const [asOf, setAsOf] = useState('');

    const balance = usePartnerBalance(
        accountId,
        asOf || undefined,
    );

    return (
        <div className="space-y-4">

            <div className="flex flex-wrap items-center justify-between gap-3">
                <h3 className="text-lg font-bold">Account Balance</h3>

                <label className="flex items-center gap-2 text-sm">
                    As of
                    <input
                        type="date"
                        value={asOf}
                        onChange={event => setAsOf(event.target.value)}
                        className="rounded-lg border bg-transparent p-2"
                    />
                </label>
            </div>

            {balance.isPending && <p>Loading balance...</p>}

            {balance.isError && (
                <p className="text-red-500">
                    {getApiErrorMessage(balance.error)}
                </p>
            )}

            {balance.data && (
                <>
                    <div className="grid gap-4 md:grid-cols-3">
                        {[
                            ['Receivable', balance.data.receivable],
                            ['Payable', balance.data.payable],
                            ['Net Balance', balance.data.net_balance],
                        ].map(([label, amount]) => (
                            <div
                                key={label}
                                className="rounded-xl border border-slate-500/30 p-5"
                            >
                                <p className="text-sm opacity-70">{label}</p>

                                <p className="mt-2 break-all text-2xl font-bold">
                                    {formatMoney(amount)}
                                </p>

                                <p className="text-sm opacity-70">
                                    {balance.data.currency}
                                </p>
                            </div>
                        ))}
                    </div>

                    <p className="font-medium">
                        {balance.data.balance_type === 'receivable'
                            ? 'Partner owes us'
                            : balance.data.balance_type === 'payable'
                                ? 'We owe the partner'
                                : 'Account balanced'}
                    </p>
                </>
            )}
        </div>
    );
}

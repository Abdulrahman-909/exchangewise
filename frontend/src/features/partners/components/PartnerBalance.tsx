import { useState } from 'react';
import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

import { usePartnerBalance } from '../../../hooks/usePartners';
import { formatMoney } from '../../../lib/treasuryMoney';
import { getApiErrorMessage } from '../../../lib/apiErrors';

interface Props {
    accountId: number;
}

export default function PartnerBalance({ accountId }: Props) {

    const { t, direction, errorText } = useExchangeLocalization();

    const [asOf, setAsOf] = useState('');

    const balance = usePartnerBalance(
        accountId,
        asOf || undefined,
    );

    return (
        <div dir={direction} className="space-y-4">

            <div className="flex flex-wrap items-center justify-between gap-3">
                <h3 className="text-lg font-bold">{t('partner.balance.title')}</h3>

                <label className="flex items-center gap-2 text-sm">
                    {t('partner.balance.asOf')}
                    <input
                        type="date"
                        dir="ltr"
                        value={asOf}
                        onChange={event => setAsOf(event.target.value)}
                        className="rounded-lg border bg-transparent p-2"
                    />
                </label>
            </div>

            {balance.isPending && <p role="status">{t('partner.balance.loading')}</p>}

            {balance.isError && (
                <p role="alert" className="text-red-500">
                    {errorText(getApiErrorMessage(balance.error))}
                </p>
            )}

            {balance.data && (
                <>
                    <div className="grid gap-4 md:grid-cols-3">
                        {[
                            ['partner.balance.receivable', balance.data.receivable],
                            ['partner.balance.payable', balance.data.payable],
                            ['partner.balance.net', balance.data.net_balance],
                        ].map(([label, amount]) => (
                            <div
                                key={label}
                                className="rounded-xl border border-slate-500/30 p-5"
                            >
                                <p className="text-sm opacity-70">{t(label)}</p>

                                <p dir="ltr" className="mt-2 break-all text-2xl font-bold">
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
                            ? t('partner.balance.owesUs')
                            : balance.data.balance_type === 'payable'
                                ? t('partner.balance.weOwe')
                                : t('partner.balance.balanced')}
                    </p>
                </>
            )}
        </div>
    );
}

import { useLocalizedFormatting } from '../../../i18n/useLocalizedFormatting';
import type {
    RemittanceDetail,
} from '../../../types/remittances';


interface Props {
    detail: RemittanceDetail;
    darkMode: boolean;
}



export default function RemittanceDetailPanel({
    detail,
    darkMode,
}: Props) {

    const {
        t,
        date,
        dateTime,
        status: statusLabel,
    } = useLocalizedFormatting();

    const amount = (value: string) =>
        `${value} ${detail.currency_code}`;

    const headerClass = darkMode
        ? 'bg-slate-800'
        : 'bg-slate-100';

    const fields = [
        ['remittance.read.remittanceNumber', detail.number],
        ['remittance.read.direction', statusLabel(detail.direction)],
        ['remittance.read.status', statusLabel(detail.status)],
        ['remittance.read.partner', `${detail.partner_code} - ${detail.partner_name}`],
        ['remittance.read.sender', detail.sender_name],
        ['remittance.read.senderPhone', detail.sender_phone || '-'],
        ['remittance.read.receiver', detail.receiver_name],
        ['remittance.read.receiverPhone', detail.receiver_phone || '-'],
        ['remittance.read.principalAmount', amount(detail.amount)],
        ['remittance.read.commissionMode', t('remittance.read.mode.' + detail.commission_mode)],
        ['remittance.read.commissionMethod', t('remittance.read.method.' + detail.commission_method)],
        ['remittance.read.standardCommission', amount(detail.standard_commission)],
        ['remittance.read.senderCommission', amount(detail.sender_commission)],
        ['remittance.read.receiverCommission', amount(detail.receiver_commission)],
        ['remittance.read.commissionDiscount', amount(detail.commission_discount)],
        ['remittance.read.totalCommission', amount(detail.total_commission)],
        ['remittance.read.customerAmount', amount(detail.customer_amount)],
        ['remittance.read.payoutAmount', amount(detail.payout_amount)],
        ['remittance.read.commissionReason', detail.commission_reason || '-'],
        ['remittance.read.businessDate', date(detail.business_date)],
        ['remittance.read.operator', detail.operator],
        ['remittance.read.externalReference', detail.external_reference || '-'],
        ['remittance.read.transactionReference', detail.reference],
        ['remittance.read.recordedAt', dateTime(detail.created_at)],
        ['remittance.read.notes', detail.notes || '-'],
    ];

    return (
        <div className="space-y-6">

            <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

                {fields.map(([label, value]) => (

                    <div key={label} className="min-w-0">

                        <dt className="text-sm opacity-70">
                            {t(label)}
                        </dt>

                        <dd className="break-words font-medium">
                            {value}
                        </dd>

                    </div>

                ))}

            </dl>

            <div className="space-y-3">

                <h4 className="font-bold">
                    {t('remittance.read.paymentHistory')}
                </h4>

                <div className="overflow-x-auto rounded-lg border border-slate-500/30">

                    <table className="w-full whitespace-nowrap text-start text-sm">

                        <thead className={headerClass}>

                            <tr>

                                {[
                                    'remittance.read.operation',
                                    'remittance.read.amount',
                                    'remittance.read.date',
                                    'remittance.read.session',
                                    'remittance.read.journal',
                                    'remittance.read.allocationJournal',
                                    'remittance.read.operator',
                                ].map(label => (

                                    <th
                                        key={label}
                                        className="px-4 py-3 font-semibold"
                                    >
                                        {t(label)}
                                    </th>

                                ))}

                            </tr>

                        </thead>

                        <tbody>

                            {detail.payments.map(payment => (

                                <tr
                                    key={payment.id}
                                    className="border-t border-slate-500/20"
                                >

                                    <td className="px-4 py-3">
                                        {t('remittance.read.payment.' + payment.operation)}
                                    </td>

                                    <td className="px-4 py-3">
                                        <bdi dir="ltr">{amount(payment.amount)}</bdi>
                                    </td>

                                    <td className="px-4 py-3">
                                        {date(payment.business_date)}
                                    </td>

                                    <td className="px-4 py-3">
                                        {payment.session_id ?? '-'}
                                    </td>

                                    <td className="px-4 py-3">
                                        {payment.journal_number}
                                    </td>

                                    <td className="px-4 py-3">
                                        {payment.allocation_journal_number ?? '-'}
                                    </td>

                                    <td className="px-4 py-3">
                                        {payment.operator}
                                    </td>

                                </tr>

                            ))}

                            {detail.payments.length === 0 && (

                                <tr>
                                    <td colSpan={7} className="p-6 text-center">
                                        {t('remittance.read.noPayments')}
                                    </td>
                                </tr>

                            )}

                        </tbody>

                    </table>

                </div>

            </div>

            <div className="space-y-3">

                <h4 className="font-bold">
                    {t('remittance.read.transactionEvents')}
                </h4>

                {detail.events.map(event => (

                    <div
                        key={event.id}
                        className="rounded-lg border border-slate-500/30 p-4"
                    >

                        <div className="flex flex-wrap justify-between gap-2">

                            <span className="font-semibold">
                                {t('remittance.read.event.' + event.event_type)}
                            </span>

                            <span className="text-sm opacity-70">
                                {dateTime(event.performed_at)}
                            </span>

                        </div>

                        <p className="mt-2 text-sm">
                            {event.operator}
                            {' | '}
                            {event.previous_status
                                ? statusLabel(event.previous_status)
                                : t('remittance.read.new')}
                            {' -> '}
                            {statusLabel(event.new_status)}
                        </p>

                        {event.description && (

                            <p className="mt-2 break-words text-sm">
                                {event.description}
                            </p>

                        )}

                    </div>

                ))}

                {detail.events.length === 0 && (
                    <p className="text-sm opacity-70">
                        {t('remittance.read.noEvents')}
                    </p>
                )}

            </div>

        </div>
    );
}

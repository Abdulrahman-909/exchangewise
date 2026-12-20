import type {
    RemittanceDetail,
} from '../../../types/remittances';


interface Props {
    detail: RemittanceDetail;
    darkMode: boolean;
}


function formatDate(value: string): string {

    return new Intl.DateTimeFormat('en-GB', {
        dateStyle: 'medium',
        timeStyle: 'short',
        timeZone: 'Asia/Kabul',
    }).format(new Date(value));
}


export default function RemittanceDetailPanel({
    detail,
    darkMode,
}: Props) {

    const amount = (value: string) =>
        `${value} ${detail.currency_code}`;

    const headerClass = darkMode
        ? 'bg-slate-800'
        : 'bg-slate-100';

    const fields = [
        ['Remittance number', detail.number],
        ['Direction', detail.direction.toUpperCase()],
        ['Status', detail.status.toUpperCase()],
        ['Partner', `${detail.partner_code} - ${detail.partner_name}`],
        ['Sender', detail.sender_name],
        ['Sender phone', detail.sender_phone || '-'],
        ['Receiver', detail.receiver_name],
        ['Receiver phone', detail.receiver_phone || '-'],
        ['Principal amount', amount(detail.amount)],
        ['Commission mode', detail.commission_mode],
        ['Commission method', detail.commission_method],
        ['Standard commission', amount(detail.standard_commission)],
        ['Sender commission', amount(detail.sender_commission)],
        ['Receiver commission', amount(detail.receiver_commission)],
        ['Commission discount', amount(detail.commission_discount)],
        ['Total commission', amount(detail.total_commission)],
        ['Customer amount', amount(detail.customer_amount)],
        ['Payout amount', amount(detail.payout_amount)],
        ['Commission reason', detail.commission_reason || '-'],
        ['Business date', detail.business_date],
        ['Operator', detail.operator],
        ['External reference', detail.external_reference || '-'],
        ['Transaction reference', detail.reference],
        ['Recorded at (Kabul)', formatDate(detail.created_at)],
        ['Notes', detail.notes || '-'],
    ];

    return (
        <div className="space-y-6">

            <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

                {fields.map(([label, value]) => (

                    <div key={label} className="min-w-0">

                        <dt className="text-sm opacity-70">
                            {label}
                        </dt>

                        <dd className="break-words font-medium">
                            {value}
                        </dd>

                    </div>

                ))}

            </dl>

            <div className="space-y-3">

                <h4 className="font-bold">
                    Payment history
                </h4>

                <div className="overflow-x-auto rounded-lg border border-slate-500/30">

                    <table className="w-full whitespace-nowrap text-left text-sm">

                        <thead className={headerClass}>

                            <tr>

                                {[
                                    'Operation',
                                    'Amount',
                                    'Date',
                                    'Session',
                                    'Journal',
                                    'Allocation journal',
                                    'Operator',
                                ].map(label => (

                                    <th
                                        key={label}
                                        className="px-4 py-3 font-semibold"
                                    >
                                        {label}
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
                                        {payment.operation}
                                    </td>

                                    <td className="px-4 py-3">
                                        {amount(payment.amount)}
                                    </td>

                                    <td className="px-4 py-3">
                                        {payment.business_date}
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
                                        No payment records.
                                    </td>
                                </tr>

                            )}

                        </tbody>

                    </table>

                </div>

            </div>

            <div className="space-y-3">

                <h4 className="font-bold">
                    Transaction events
                </h4>

                {detail.events.map(event => (

                    <div
                        key={event.id}
                        className="rounded-lg border border-slate-500/30 p-4"
                    >

                        <div className="flex flex-wrap justify-between gap-2">

                            <span className="font-semibold">
                                {event.event_type.toUpperCase()}
                            </span>

                            <span className="text-sm opacity-70">
                                {formatDate(event.performed_at)}
                            </span>

                        </div>

                        <p className="mt-2 text-sm">
                            {event.operator}
                            {' | '}
                            {event.previous_status || 'New'}
                            {' -> '}
                            {event.new_status}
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
                        No transaction events.
                    </p>
                )}

            </div>

        </div>
    );
}

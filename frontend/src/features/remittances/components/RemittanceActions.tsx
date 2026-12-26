import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
import { remittanceRegistrationErrorKeys } from '../../../i18n/remittanceRegistrationResources';
import { remittanceActionMessageKeys } from '../../../i18n/remittanceActionResources';
import { currentKabulBusinessDate } from '../../../lib/remittanceDates';
import { useEffect, useRef, useState } from 'react';
import axios from 'axios';

import { useAuth } from '../../../hooks/useAuth';

import {
    useRemittancePermissions,
    usePayoutRemittance,
    useConfirmRemittance,
    useCancelRemittance,
} from '../../../hooks/useRemittances';

import {
    useCashSessions,
    useRegisterAccounts,
    useCashCounts,
    useRegisterAccountBalance,
} from '../../../hooks/useTreasury';

import {
    loadPendingRemittance,
    savePendingRemittance,
    clearPendingRemittance,
    subscribePendingRemittance,
} from '../../../lib/remittanceRecovery';

import type {
    PendingRemittance,
} from '../../../lib/remittanceRecovery';

import {
    createTransactionReference,
} from '../../../lib/treasuryMoney';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    RemittanceDetail,
    RemittancePayout,
    RemittanceConfirm,
    RemittanceCancel,
} from '../../../types/remittances';


interface Props {
    detail: RemittanceDetail;
    darkMode: boolean;
}


type Action = 'payout' | 'confirm' | 'cancel';


type ActionRequest =
    | { action: 'payout'; data: RemittancePayout }
    | { action: 'confirm'; data: RemittanceConfirm }
    | { action: 'cancel'; data: RemittanceCancel };


function readRecovery(userId: number) {

    try {

        return {
            pending: loadPendingRemittance(userId),
            error: '',
        };

    } catch {

        return {
            pending: null,
            error: 'Recovery storage is unavailable.',
        };
    }
}


export default function RemittanceActions(props: Props) {

    const { user } = useAuth();

    const { canManage } =
        useRemittancePermissions();

    if (!user || !canManage) {

        return null;
    }

    return (
        <ActionForm
            key={`${user.id}:${props.detail.id}`}
            {...props}
            userId={user.id}
        />
    );
}


const localizedMessageKeys: Record<string, string> = {
    ...remittanceRegistrationErrorKeys,
    ...remittanceActionMessageKeys,
};


function ActionForm({
    detail,
    darkMode,
    userId,
}: Props & { userId: number }) {

    const {
        t,
        direction: layoutDirection,
        date,
        errorText,
    } = useExchangeLocalization();

    function messageText(message: string): string {

        if (
            Object.prototype.hasOwnProperty.call(
                localizedMessageKeys,
                message,
            )
        ) {
            return t(localizedMessageKeys[message]);
        }

        return errorText(message);
    }

    const { canManage } =
        useRemittancePermissions();

    const [action, setAction] = useState<Action>(
        detail.direction === 'incoming'
            ? 'payout'
            : 'confirm',
    );

    const [sessionId, setSessionId] = useState(0);

    const [description, setDescription] = useState('');

    const [
        partnerUnpaidConfirmed,
        setPartnerUnpaidConfirmed,
    ] = useState(false);

    const [initialRecovery] = useState(
        () => readRecovery(userId),
    );

    const [pending, setPending] =
        useState<PendingRemittance | null>(
            initialRecovery.pending,
        );

    const [storageError, setStorageError] =
        useState(initialRecovery.error);

    const [retryRequest, setRetryRequest] =
        useState<ActionRequest | null>(null);

    const [busy, setBusy] = useState(false);

    const [error, setError] = useState('');

    const [message, setMessage] = useState('');

    const submissionLock = useRef(false);

    useEffect(() => {

        return subscribePendingRemittance(userId, () => {

            const next = readRecovery(userId);

            setPending(next.pending);
            setStorageError(next.error);

            if (!next.pending) {
                setRetryRequest(null);
            }
        });

    }, [userId]);

    const payoutMutation = usePayoutRemittance();
    const confirmMutation = useConfirmRemittance();
    const cancelMutation = useCancelRemittance();

    const needsCash =
        action === 'payout' ||
        (
            action === 'cancel' &&
            detail.direction === 'outgoing'
        );

    const sessionsQuery = useCashSessions({
        status: 'open',
        business_date: currentKabulBusinessDate(),
    });

    const accountsQuery = useRegisterAccounts({
        currency_id: detail.currency_id,
    });

    const countsQuery = useCashCounts(
        { session_id: sessionId },
        needsCash && sessionId > 0,
    );

    const mappings = (
        accountsQuery.data ?? []
    ).filter(account =>
        account.is_active &&
        account.currency_id === detail.currency_id
    );

    const sessions = (
        sessionsQuery.data ?? []
    ).filter(session =>
        mappings.some(mapping =>
            mapping.register_id === session.register_id
        )
    );

    const session = sessions.find(
        item => item.id === sessionId,
    );

    const mapping = mappings.find(
        item => item.register_id === session?.register_id,
    );

    const counts = countsQuery.data ?? [];

    const balanceQuery = useRegisterAccountBalance(
        needsCash ? mapping?.id ?? 0 : 0,
    );

    const cashReady = Boolean(
        session &&
        mapping &&
        sessionsQuery.isSuccess &&
        !sessionsQuery.isError &&
        accountsQuery.isSuccess &&
        !accountsQuery.isError &&
        countsQuery.isSuccess &&
        !countsQuery.isError &&
        balanceQuery.isSuccess &&
        !balanceQuery.isError &&
        counts.some(count =>
            count.register_account_id === mapping.id &&
            count.count_type === 'opening'
        ) &&
        !counts.some(count =>
            count.register_account_id === mapping.id &&
            count.count_type === 'closing'
        )
    );

    const locked =
        busy ||
        Boolean(pending) ||
        Boolean(storageError);

    const inputClass = [
        'w-full rounded-lg border px-3 py-2',
        darkMode
            ? 'border-slate-700 bg-slate-800 text-white'
            : 'border-slate-300 bg-white text-slate-900',
    ].join(' ');

    const buttonClass =
        'rounded-lg bg-primary px-4 py-2 text-white disabled:opacity-50';


    async function execute(
        request: ActionRequest,
        retry = false,
    ) {

        if (
            !canManage ||
            submissionLock.current ||
            storageError
        ) {

            return;
        }

        submissionLock.current = true;

        setBusy(true);
        setError('');
        setMessage('');

        const operation: PendingRemittance =
            request.action === 'confirm'
                ? {
                    action: 'confirm',
                    remittanceId: detail.id,
                }
                : {
                    action: request.action,
                    remittanceId: detail.id,
                    reference: request.data.reference,
                };

        try {

            try {

                const existing =
                    loadPendingRemittance(userId);

                if (existing && !retry) {

                    setPending(existing);

                    throw new Error(
                        'Resolve the previous operation first.',
                    );
                }

                savePendingRemittance(
                    userId,
                    operation,
                );

                setPending(operation);
                setRetryRequest(request);

            } catch (exc) {

                setError(getApiErrorMessage(exc));

                return;
            }

            let response: RemittanceDetail;

            if (request.action === 'payout') {

                response =
                    await payoutMutation.mutateAsync({
                        id: detail.id,
                        data: request.data,
                    });

            } else if (request.action === 'confirm') {

                response =
                    await confirmMutation.mutateAsync({
                        id: detail.id,
                        data: request.data,
                    });

            } else {

                response =
                    await cancelMutation.mutateAsync({
                        id: detail.id,
                        data: request.data,
                    });
            }

            const expectedStatus =
                request.action === 'cancel'
                    ? 'cancelled'
                    : 'paid';

            if (
                response.id !== detail.id ||
                response.status !== expectedStatus
            ) {

                throw new Error(
                    'Unexpected response. Recovery is required.',
                );
            }

            if (request.action !== 'confirm') {

                const reference =
                    request.data.reference.toLowerCase();

                const payment = response.payments.find(

                    item =>
                        item.reference.toLowerCase() === reference &&
                        (
                            request.action === 'payout'
                                ? item.operation === 'payout'
                                : (
                                    item.operation === 'refund' ||
                                    item.operation === 'cancellation'
                                )
                        ),
                );

                if (!payment) {

                    throw new Error(
                        'Payment reference not verified.',
                    );
                }
            }

            setMessage(
                `Remittance ${expectedStatus} successfully.`,
            );

            try {

                clearPendingRemittance(
                    userId,
                    operation,
                );

                setPending(null);
                setRetryRequest(null);

            } catch (exc) {

                setStorageError(
                    getApiErrorMessage(exc),
                );
            }

        } catch (exc) {

            setError(
                getApiErrorMessage(exc),
            );

            const status = axios.isAxiosError(exc)
                ? exc.response?.status
                : undefined;

            if (
                !retry &&
                status !== undefined &&
                [400, 401, 403, 404, 409, 422].includes(status)
            ) {

                try {

                    clearPendingRemittance(
                        userId,
                        operation,
                    );

                    setPending(null);
                    setRetryRequest(null);

                } catch (storageFailure) {

                    setStorageError(
                        getApiErrorMessage(storageFailure),
                    );
                }
            }

        } finally {

            submissionLock.current = false;

            setBusy(false);
        }
    }


    async function submit() {

        if (
            locked ||
            submissionLock.current ||
            detail.status !== 'pending'
        ) {

            return;
        }

        setError('');
        setMessage('');

        const text = description.trim();

        if (action !== 'payout' && !text) {

            setError(
                'A confirmation or cancellation reason is required.',
            );

            return;
        }

        if (needsCash && !cashReady) {

            setError(
                'Select an eligible open cash session.',
            );

            return;
        }

        if (
            action === 'cancel' &&
            detail.direction === 'outgoing' &&
            !partnerUnpaidConfirmed
        ) {

            setError(
                'Confirm that the partner has not paid the recipient.',
            );

            return;
        }

        const cashAmount =
            action === 'payout'
                ? detail.payout_amount
                : detail.customer_amount;

        if (!window.confirm([
            t('remittance.action.confirmAction', {
                action: t(
                    'remittance.registration.action.' + action,
                ),
                number: detail.number,
            }),
            t('remittance.action.confirmPartner', {
                partner: detail.partner_name,
            }),
            ...(needsCash
                ? [
                    t('remittance.action.confirmAmount', {
                        amount: cashAmount,
                        currency: detail.currency_code,
                    }),
                    t('remittance.action.confirmRegister', {
                        register: session?.register_code ?? '',
                    }),
                ]
                : []),
        ].join('\n'))) {

            return;
        }

        try {

            if (action === 'payout') {

                await execute({
                    action: 'payout',
                    data: {
                        reference: createTransactionReference(),
                        session_id: sessionId,
                        notes: text,
                    },
                });

            } else if (action === 'confirm') {

                await execute({
                    action: 'confirm',
                    data: {
                        confirmation: text,
                    },
                });

            } else {

                await execute({
                    action: 'cancel',
                    data: {
                        reference: createTransactionReference(),
                        reason: text,
                        session_id:
                            needsCash ? sessionId : null,
                        partner_unpaid_confirmed:
                            partnerUnpaidConfirmed,
                    },
                });
            }

        } catch (exc) {

            setError(getApiErrorMessage(exc));
        }
    }


    return (
        <div
            dir={layoutDirection}
            className="space-y-4 rounded-xl border border-slate-500/30 p-4"
        >

            <h4 className="font-bold">
                {t('remittance.action.title')}
            </h4>

            {error && (

                <p role="alert" className="text-red-500">
                    {messageText(error)}
                </p>

            )}

            {storageError && (

                <p role="alert" className="text-red-500">
                    {messageText(storageError)}
                </p>

            )}

            {message && (

                <p role="status" className="text-emerald-600">
                    {messageText(message)}
                </p>

            )}

            {pending && (

                <div className="space-y-3 rounded-lg border border-amber-500 p-3">

                    <p className="text-sm">
                        {t('remittance.action.recoveryWarning')}
                    </p>

                    {retryRequest && (

                        <button
                            type="button"
                            className={buttonClass}
                            disabled={busy}
                            onClick={() => {

                                if (window.confirm(
                                    t('remittance.action.retryConfirm'),
                                )) {

                                    void execute(
                                        retryRequest,
                                        true,
                                    );
                                }
                            }}
                        >
                            {t('remittance.action.retry')}
                        </button>

                    )}

                </div>

            )}

            {detail.status !== 'pending' ? (

                <p className="text-sm opacity-70">
                    {t('remittance.action.finalized')}
                </p>

            ) : (

                <form
                    onSubmit={event => {
                        event.preventDefault();
                        void submit();
                    }}
                >

                    <fieldset
                        disabled={locked}
                        className="space-y-4 disabled:opacity-60"
                    >

                        <label className="block space-y-2">

                            <span>{t('remittance.action.operation')}</span>

                            <select
                                value={action}
                                className={inputClass}
                                onChange={event => {
                                    setAction(
                                        event.target.value as Action,
                                    );
                                    setDescription('');
                                    setSessionId(0);
                                    setPartnerUnpaidConfirmed(false);
                                    setError('');
                                }}
                            >

                                {detail.direction === 'incoming' ? (
                                    <option value="payout">
                                        {t('remittance.action.payRecipient')}
                                    </option>
                                ) : (
                                    <option value="confirm">
                                        {t('remittance.action.confirmPartnerPayout')}
                                    </option>
                                )}

                                <option value="cancel">
                                    {detail.direction === 'outgoing'
                                        ? t('remittance.action.cancelRefund')
                                        : t('remittance.action.cancelRemittance')}
                                </option>

                            </select>

                        </label>

                        {needsCash && (

                            <div className="space-y-3">

                                <p className="font-semibold">
                                    {t('remittance.action.cashToPay')}
                                    {' '}
                                    {action === 'payout'
                                        ? detail.payout_amount
                                        : detail.customer_amount}
                                    {' '}
                                    {detail.currency_code}
                                </p>

                                <label className="block space-y-2">

                                    <span>{t('remittance.action.cashSession')}</span>

                                    <select
                                        className={inputClass}
                                        value={sessionId}
                                        onChange={event =>
                                            setSessionId(
                                                Number(event.target.value),
                                            )
                                        }
                                    >

                                        <option value={0}>
                                            {t('remittance.action.selectSession')}
                                        </option>

                                        {sessions.map(item => (

                                            <option
                                                key={item.id}
                                                value={item.id}
                                            >
                                                {item.register_code}
                                                {' - '}
                                                {date(item.business_date)}
                                            </option>

                                        ))}

                                    </select>

                                </label>

                                {balanceQuery.data && (

                                    <p className="text-sm">
                                        {t('remittance.action.registerBalance')}
                                        {' '}
                                        {balanceQuery.data.balance}
                                        {' '}
                                        {detail.currency_code}
                                    </p>

                                )}

                                {sessionId > 0 && !cashReady && (
                                    <p className="text-sm text-amber-600">
                                        {t('remittance.action.cashRequirements')}
                                    </p>
                                )}

                            </div>

                        )}

                        <label className="block space-y-2">

                            <span>
                                {action === 'payout'
                                    ? t('remittance.action.payoutNotes')
                                    : action === 'confirm'
                                        ? t('remittance.action.partnerConfirmation')
                                        : t('remittance.action.cancelReason')}
                            </span>

                            <textarea
                                className={inputClass}
                                maxLength={1000}
                                required={action !== 'payout'}
                                value={description}
                                onChange={event =>
                                    setDescription(event.target.value)
                                }
                            />

                        </label>

                        {action === 'cancel' &&
                            detail.direction === 'outgoing' && (

                            <label className="flex items-start gap-3">

                                <input
                                    type="checkbox"
                                    checked={partnerUnpaidConfirmed}
                                    onChange={event =>
                                        setPartnerUnpaidConfirmed(
                                            event.target.checked,
                                        )
                                    }
                                />

                                <span>
                                    {t('remittance.action.unpaidCheckbox')}
                                </span>

                            </label>

                        )}

                        <button
                            type="submit"
                            className={
                                action === 'cancel'
                                    ? 'rounded-lg bg-red-600 px-4 py-2 text-white disabled:opacity-50'
                                    : buttonClass
                            }
                            disabled={needsCash && !cashReady}
                        >

                            {action === 'payout'
                                ? t('remittance.action.payRecipient')
                                : action === 'confirm'
                                    ? t('remittance.action.confirmPayout')
                                    : t('remittance.action.confirmCancellation')}

                        </button>

                    </fieldset>

                </form>

            )}

        </div>
    );
}

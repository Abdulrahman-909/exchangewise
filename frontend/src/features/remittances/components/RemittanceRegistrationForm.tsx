import { currentKabulBusinessDate } from '../../../lib/remittanceDates';
import { useEffect, useRef, useState } from 'react';
import axios from 'axios';

import { useAuth } from '../../../hooks/useAuth';
import { usePartnerAccounts } from '../../../hooks/usePartners';

import {
    useCashSessions,
    useRegisterAccounts,
    useCashCounts,
} from '../../../hooks/useTreasury';

import {
    useRemittancePermissions,
    useCommissionPreview,
    useCreateRemittance,
    useRemittance,
} from '../../../hooks/useRemittances';

import {
    createTransactionReference,
} from '../../../lib/treasuryMoney';

import {
    loadPendingRemittance,
    savePendingRemittance,
    clearPendingRemittance,
    verifyPendingRemittance,
    subscribePendingRemittance,
} from '../../../lib/remittanceRecovery';

import type {
    PendingRemittance,
    RemittanceRecoveryResult,
} from '../../../lib/remittanceRecovery';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    RemittanceDirection,
    CommissionMethod,
    CommissionMode,
    CommissionPreviewRequest,
    CommissionPreview,
    RemittanceCreate,
    RemittanceDetail,
} from '../../../types/remittances';

import RemittanceDetailPanel from './RemittanceDetailPanel';


interface Props {
    darkMode: boolean;
}


function normalizeMoney(
    raw: string,
    precision: number,
    allowZero = false,
): string {

    const value = raw.trim();

    if (!/^\d+(\.\d+)?$/.test(value)) {
        throw new Error('Enter a valid monetary amount.');
    }

    const [whole, fraction = ''] = value.split('.');

    const normalizedWhole =
        whole.replace(/^0+(?=\d)/, '');

    if (
        normalizedWhole.length > 18 ||
        fraction.length > Math.min(precision, 6) ||
        (!allowZero && !/[1-9]/.test(value))
    ) {
        throw new Error('Invalid amount or currency precision.');
    }

    return fraction
        ? `${normalizedWhole}.${fraction}`
        : normalizedWhole;
}


function canonicalMoney(value: string): string {

    return value
        .replace(/(\.\d*?)0+$/, '$1')
        .replace(/\.$/, '');
}


function readRecovery(userId: number) {

    try {

        return {
            pending: loadPendingRemittance(userId),
            error: '',
        };

    } catch {

        return {
            pending: null,
            error: 'Recovery storage is unavailable. Contact the administrator.',
        };
    }
}


export default function RemittanceRegistrationForm({
    darkMode,
}: Props) {

    const { user } = useAuth();

    const { canManage } = useRemittancePermissions();

    if (!user || !canManage) {
        return null;
    }

    return (
        <RegistrationForm
            key={user.id}
            userId={user.id}
            darkMode={darkMode}
        />
    );
}


function RegistrationForm({
    userId,
    darkMode,
}: Props & { userId: number }) {

    const [initialRecovery] = useState(
        () => readRecovery(userId),
    );

    const [pending, setPending] =
        useState<PendingRemittance | null>(
            initialRecovery.pending,
        );

    const [recoveryError, setRecoveryError] =
        useState(initialRecovery.error);

    const [recoveryResult, setRecoveryResult] =
        useState<RemittanceRecoveryResult | null>(null);

    const [direction, setDirection] =
        useState<RemittanceDirection>('outgoing');

    const [partnerAccountId, setPartnerAccountId] =
        useState(0);

    const [accountPage, setAccountPage] = useState(1);

    const [sessionId, setSessionId] = useState(0);

    const [senderName, setSenderName] = useState('');
    const [receiverName, setReceiverName] = useState('');

    const [senderPhone, setSenderPhone] = useState('');
    const [receiverPhone, setReceiverPhone] = useState('');

    const [externalReference, setExternalReference] =
        useState('');

    const [amount, setAmount] = useState('');

    const [commissionMethod, setCommissionMethod] =
        useState<CommissionMethod>('added');

    const [commissionMode, setCommissionMode] =
        useState<CommissionMode>('automatic');

    const [manualCommission, setManualCommission] =
        useState('');

    const [senderDiscount, setSenderDiscount] =
        useState('0');

    const [commissionReason, setCommissionReason] =
        useState('');

    const [notes, setNotes] = useState('');

    const [preview, setPreview] =
        useState<CommissionPreview | null>(null);

    const [result, setResult] =
        useState<RemittanceDetail | null>(null);

    const [error, setError] = useState('');
    const [warning, setWarning] = useState('');
    const [busy, setBusy] = useState(false);

    const submissionLock = useRef(false);

    const originalPayload =
        useRef<RemittanceCreate | null>(null);

    const [canRetry, setCanRetry] = useState(false);

    const originalPreview =
        useRef<CommissionPreview | null>(null);

    useEffect(() => {

        return subscribePendingRemittance(userId, () => {

            const next = readRecovery(userId);

            setPending(next.pending);
            setRecoveryError(next.error);
            setRecoveryResult(null);

            if (
                !next.pending ||
                next.pending.action !== 'register'
            ) {

                originalPayload.current = null;
                originalPreview.current = null;
                setCanRetry(false);
            }
        });

    }, [userId]);


    const accountQuery = usePartnerAccounts({
        is_active: true,
        page: accountPage,
        page_size: 25,
    });

    const sessionsQuery = useCashSessions({
        status: 'open',
        business_date: currentKabulBusinessDate(),
    });

    const registerAccountsQuery = useRegisterAccounts();

    const countsQuery = useCashCounts(
        { session_id: sessionId },
        direction === 'outgoing' && sessionId > 0,
    );

    const previewMutation = useCommissionPreview();
    const createMutation = useCreateRemittance();

    const recordedQuery = useRemittance(result?.id ?? 0);

    const account = accountQuery.data?.results.find(
        item => item.id === partnerAccountId,
    );

    const eligibleMappings = (
        registerAccountsQuery.data ?? []
    ).filter(item =>
        item.is_active &&
        item.currency_id === account?.currency_id
    );

    const eligibleSessions = (
        sessionsQuery.data ?? []
    ).filter(session =>
        eligibleMappings.some(
            mapping =>
                mapping.register_id === session.register_id,
        )
    );

    const session = eligibleSessions.find(
        item => item.id === sessionId,
    );

    const mapping = eligibleMappings.find(
        item => item.register_id === session?.register_id,
    );

    const counts = countsQuery.data ?? [];

    const cashReady = Boolean(
        sessionsQuery.isSuccess &&
        !sessionsQuery.isError &&
        registerAccountsQuery.isSuccess &&
        !registerAccountsQuery.isError &&
        countsQuery.isSuccess &&
        !countsQuery.isError &&
        session &&
        mapping &&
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
        Boolean(recoveryError);

    const inputClass = [
        'w-full rounded-lg border px-3 py-2',
        darkMode
            ? 'border-slate-700 bg-slate-800 text-white'
            : 'border-slate-300 bg-white text-slate-900',
    ].join(' ');

    const buttonClass =
        'rounded-lg bg-primary px-4 py-2 text-white disabled:opacity-50';

    const secondaryButton =
        'rounded-lg border border-slate-500/40 px-3 py-2 disabled:opacity-40';

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';


    function buildPreviewRequest(): CommissionPreviewRequest {

        if (!account || accountQuery.isError) {
            throw new Error('Select an active partner account.');
        }

        return {
            partner_account_id: account.id,
            direction,
            amount: normalizeMoney(
                amount,
                account.decimal_places,
            ),
            commission_method: commissionMethod,
            commission_mode: commissionMode,
            manual_commission:
                commissionMode === 'manual'
                    ? normalizeMoney(
                        manualCommission,
                        account.decimal_places,
                        true,
                    )
                    : null,
            sender_discount: normalizeMoney(
                senderDiscount || '0',
                account.decimal_places,
                true,
            ),
        };
    }


    async function calculatePreview() {

        if (locked || submissionLock.current) {
            return;
        }

        submissionLock.current = true;

        setBusy(true);
        setPreview(null);
        setResult(null);
        setError('');
        setWarning('');

        try {

            const response =
                await previewMutation.mutateAsync(
                    buildPreviewRequest(),
                );

            setPreview(response);

        } catch (exc) {

            setError(getApiErrorMessage(exc));

        } finally {

            submissionLock.current = false;
            setBusy(false);
        }
    }


    async function execute(
        payload: RemittanceCreate,
        retry = false,
    ) {

        if (submissionLock.current || recoveryError) {
            return;
        }

        submissionLock.current = true;

        setBusy(true);
        setError('');
        setWarning('');
        setRecoveryResult(null);

        const operation: PendingRemittance = {
            action: 'register',
            reference: payload.reference,
        };

        try {

            try {

                savePendingRemittance(userId, operation);

                setPending(operation);

                originalPayload.current = payload;
                setCanRetry(true);

            } catch (exc) {

                setRecoveryError(getApiErrorMessage(exc));
                return;
            }

            const response =
                await createMutation.mutateAsync(payload);

            if (
                response.reference.toLowerCase() !==
                    payload.reference.toLowerCase() ||
                response.partner_account_id !==
                    payload.partner_account_id ||
                response.direction !== payload.direction
            ) {
                throw new Error(
                    'Unexpected response. Verify the operation.',
                );
            }

            const expected = originalPreview.current;

            if (
                expected &&
                (
                    canonicalMoney(response.customer_amount) !==
                        canonicalMoney(expected.customer_amount) ||
                    canonicalMoney(response.payout_amount) !==
                        canonicalMoney(expected.payout_amount)
                )
            ) {

                setWarning(
                    'Final amounts differ from the preview. Review the recorded transaction before handling cash.',
                );
            }

            setResult(response);

            try {

                clearPendingRemittance(userId, operation);

                setPending(null);

                originalPayload.current = null;
                setCanRetry(false);
                originalPreview.current = null;

            } catch (exc) {

                setRecoveryError(getApiErrorMessage(exc));
            }

            setPreview(null);
            setAmount('');
            setSenderName('');
            setReceiverName('');
            setSenderPhone('');
            setReceiverPhone('');
            setExternalReference('');
            setCommissionReason('');
            setManualCommission('');
            setSenderDiscount('0');
            setNotes('');

        } catch (exc) {

            setError(getApiErrorMessage(exc));

            const status = axios.isAxiosError(exc)
                ? exc.response?.status
                : undefined;

            if (
                !retry &&
                status !== undefined &&
                [400, 401, 403, 404, 409, 422].includes(status)
            ) {

                try {

                    clearPendingRemittance(userId, operation);

                    setPending(null);
                    originalPayload.current = null;
                    setCanRetry(false);

                } catch (storageError) {

                    setRecoveryError(
                        getApiErrorMessage(storageError),
                    );
                }
            }

        } finally {

            submissionLock.current = false;
            setBusy(false);
        }
    }


    async function register() {

        if (
            locked ||
            submissionLock.current ||
            !preview
        ) {
            return;
        }

        try {

            const request = buildPreviewRequest();

            if (
                !senderName.trim() ||
                !receiverName.trim()
            ) {
                throw new Error(
                    'Sender and receiver names are required.',
                );
            }

            if (
                direction === 'incoming' &&
                !externalReference.trim()
            ) {
                throw new Error(
                    'An external reference is required for incoming remittances.',
                );
            }

            if (
                direction === 'outgoing' &&
                !cashReady
            ) {
                throw new Error(
                    'Select an eligible open cash session with an opening count.',
                );
            }

            if (
                (
                    commissionMode === 'manual' ||
                    /[1-9]/.test(request.sender_discount ?? '')
                ) &&
                !commissionReason.trim()
            ) {
                throw new Error(
                    'A reason is required for manual commissions or discounts.',
                );
            }

            if (
                preview.partner_account_id !==
                    request.partner_account_id ||
                preview.direction !== request.direction
            ) {
                throw new Error(
                    'Calculate a new commission preview.',
                );
            }

            if (!window.confirm([
                `Register ${direction.toUpperCase()} remittance?`,
                `Partner: ${account?.partner_name}`,
                `Customer amount: ${preview.customer_amount} ${preview.currency_code}`,
                `Payout: ${preview.payout_amount} ${preview.currency_code}`,
                'Verify the final recorded amounts after submission.',
            ].join('\n'))) {
                return;
            }

            originalPreview.current = preview;

            await execute({
                ...request,
                reference: createTransactionReference(),
                session_id:
                    direction === 'outgoing'
                        ? sessionId
                        : null,
                sender_name: senderName.trim(),
                receiver_name: receiverName.trim(),
                sender_phone: senderPhone.trim(),
                receiver_phone: receiverPhone.trim(),
                external_reference: externalReference.trim(),
                commission_reason: commissionReason.trim(),
                notes: notes.trim(),
            });

        } catch (exc) {

            setError(getApiErrorMessage(exc));
        }
    }


    async function recover() {

        if (!pending || submissionLock.current) {
            return;
        }

        submissionLock.current = true;

        setBusy(true);
        setError('');
        setRecoveryResult(null);

        try {

            setRecoveryResult(
                await verifyPendingRemittance(pending),
            );

        } catch (exc) {

            setError(getApiErrorMessage(exc));

        } finally {

            submissionLock.current = false;
            setBusy(false);
        }
    }


    function acknowledgeRecovery() {

        if (
            !pending ||
            !recoveryResult ||
            recoveryResult.state === 'unresolved' ||
            busy
        ) {
            return;
        }

        try {

            clearPendingRemittance(userId, pending);

            setResult(recoveryResult.remittance);
            setPending(null);
            setRecoveryResult(null);

            originalPayload.current = null;
            setCanRetry(false);
            originalPreview.current = null;

        } catch (exc) {

            setRecoveryError(getApiErrorMessage(exc));
        }
    }


    return (
        <section
            dir="ltr"
            className={`space-y-5 rounded-2xl border p-6 ${panelClass}`}
        >

            <h2 className="text-xl font-bold">
                New remittance
            </h2>

            {error && (
                <p role="alert" className="text-red-500">
                    {error}
                </p>
            )}

            {warning && (
                <p role="alert" className="text-amber-600">
                    {warning}
                </p>
            )}

            {recoveryError && (
                <p role="alert" className="text-red-500">
                    {recoveryError}
                </p>
            )}

            {pending && (

                <div className="space-y-3 rounded-lg border border-amber-500 p-4">

                    <h3 className="font-bold">
                        Pending remittance recovery
                    </h3>

                    <p>
                        Operation: {pending.action}
                    </p>

                    {'reference' in pending && (
                        <p className="break-all text-sm">
                            Reference: {pending.reference}
                        </p>
                    )}

                    <button
                        type="button"
                        className={buttonClass}
                        disabled={busy}
                        onClick={() => void recover()}
                    >
                        Verify with backend
                    </button>

                    {canRetry && (
                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={busy}
                            onClick={() => {

                                if (
                                    originalPayload.current &&
                                    window.confirm(
                                        'Retry the original transaction reference?',
                                    )
                                ) {

                                    void execute(
                                        originalPayload.current,
                                        true,
                                    );
                                }
                            }}
                        >
                            Retry original request
                        </button>
                    )}

                    {recoveryResult?.state === 'unresolved' && (
                        <p role="alert">
                            The operation is not yet resolved.
                            Do not submit a new transaction.
                        </p>
                    )}

                    {recoveryResult &&
                        recoveryResult.state !== 'unresolved' &&
                        recoveryResult.remittance && (

                        <>

                            <p>
                                Review the recovered record before continuing.
                            </p>

                            <RemittanceDetailPanel
                                detail={recoveryResult.remittance}
                                darkMode={darkMode}
                            />

                            <button
                                type="button"
                                className={buttonClass}
                                disabled={busy}
                                onClick={acknowledgeRecovery}
                            >
                                Acknowledge reviewed record
                            </button>

                        </>
                    )}

                </div>
            )}

            <form
                className="space-y-5"
                onChange={() => setPreview(null)}
                onSubmit={event => {
                    event.preventDefault();
                    void register();
                }}
            >

                <fieldset
                    disabled={locked}
                    className="space-y-5 disabled:opacity-60"
                >

                    <div className="grid gap-3 sm:grid-cols-2">

                        {(['incoming', 'outgoing'] as const).map(item => (

                            <button
                                key={item}
                                type="button"
                                className={
                                    direction === item
                                        ? buttonClass
                                        : secondaryButton
                                }
                                onClick={() => {
                                    setDirection(item);
                                    setSessionId(0);
                                    setPreview(null);
                                }}
                            >
                                {item === 'incoming'
                                    ? 'Incoming remittance'
                                    : 'Outgoing remittance'}
                            </button>

                        ))}

                    </div>

                    <label className="block space-y-2">

                        <span>Partner currency account</span>

                        <select
                            className={inputClass}
                            value={partnerAccountId}
                            required
                            onChange={event => {
                                setPartnerAccountId(
                                    Number(event.target.value),
                                );
                                setSessionId(0);
                            }}
                        >
                            <option value={0}>Select account</option>

                            {accountQuery.data?.results.map(item => (

                                <option key={item.id} value={item.id}>
                                    {item.partner_code}
                                    {' - '}
                                    {item.partner_name}
                                    {' / '}
                                    {item.currency}
                                </option>

                            ))}

                        </select>

                    </label>

                    {accountQuery.isPending && (
                        <p>Loading partner accounts...</p>
                    )}

                    {accountQuery.isError && (
                        <p role="alert" className="text-red-500">
                            {getApiErrorMessage(accountQuery.error)}
                        </p>
                    )}

                    <div className="flex items-center gap-3">

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={!accountQuery.data?.has_previous}
                            onClick={() => {
                                setAccountPage(page => Math.max(1, page - 1));
                                setPartnerAccountId(0);
                                setSessionId(0);
                                setPreview(null);
                            }}
                        >
                            Previous accounts
                        </button>

                        <span className="text-sm">
                            Page {accountPage}
                        </span>

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={!accountQuery.data?.has_next}
                            onClick={() => {
                                setAccountPage(page => page + 1);
                                setPartnerAccountId(0);
                                setSessionId(0);
                                setPreview(null);
                            }}
                        >
                            Next accounts
                        </button>

                    </div>

                    {accountQuery.data?.count === 0 && (
                        <p className="text-amber-600">
                            Create an active partner currency account
                            in Partner Management first.
                        </p>
                    )}

                    {direction === 'outgoing' && (

                        <label className="block space-y-2">

                            <span>Open cash session</span>

                            <select
                                value={sessionId}
                                className={inputClass}
                                required
                                onChange={event =>
                                    setSessionId(Number(event.target.value))
                                }
                            >

                                <option value={0}>Select cash session</option>

                                {eligibleSessions.map(item => (

                                    <option key={item.id} value={item.id}>
                                        {item.register_code}
                                        {' - '}
                                        {item.business_date}
                                    </option>

                                ))}

                            </select>

                            {sessionId > 0 && !cashReady && (
                                <span className="block text-sm text-amber-600">
                                    An eligible session and opening cash count are required.
                                </span>
                            )}

                        </label>

                    )}

                    <div className="grid gap-4 sm:grid-cols-2">

                        <label className="space-y-2">
                            <span>Sender name</span>
                            <input
                                required
                                maxLength={150}
                                className={inputClass}
                                value={senderName}
                                onChange={event => setSenderName(event.target.value)}
                            />
                        </label>

                        <label className="space-y-2">
                            <span>Receiver name</span>
                            <input
                                required
                                maxLength={150}
                                className={inputClass}
                                value={receiverName}
                                onChange={event => setReceiverName(event.target.value)}
                            />
                        </label>

                        <label className="space-y-2">
                            <span>Sender phone</span>
                            <input
                                type="tel"
                                maxLength={30}
                                className={inputClass}
                                value={senderPhone}
                                onChange={event => setSenderPhone(event.target.value)}
                            />
                        </label>

                        <label className="space-y-2">
                            <span>Receiver phone</span>
                            <input
                                type="tel"
                                maxLength={30}
                                className={inputClass}
                                value={receiverPhone}
                                onChange={event => setReceiverPhone(event.target.value)}
                            />
                        </label>

                        <label className="space-y-2">
                            <span>External reference</span>
                            <input
                                required={direction === 'incoming'}
                                maxLength={100}
                                className={inputClass}
                                value={externalReference}
                                onChange={event => setExternalReference(event.target.value)}
                            />
                        </label>

                        <label className="space-y-2">
                            <span>Amount {account?.currency ?? ''}</span>
                            <input
                                required
                                inputMode="decimal"
                                className={inputClass}
                                value={amount}
                                onChange={event => setAmount(event.target.value)}
                            />
                        </label>

                        <label className="space-y-2">

                            <span>Commission method</span>

                            <select
                                className={inputClass}
                                value={commissionMethod}
                                onChange={event =>
                                    setCommissionMethod(
                                        event.target.value as CommissionMethod,
                                    )
                                }
                            >
                                <option value="added">Added</option>
                                <option value="deducted">Deducted</option>
                            </select>

                        </label>

                        <label className="space-y-2">

                            <span>Commission mode</span>

                            <select
                                className={inputClass}
                                value={commissionMode}
                                onChange={event =>
                                    setCommissionMode(
                                        event.target.value as CommissionMode,
                                    )
                                }
                            >
                                <option value="automatic">Automatic</option>
                                <option value="manual">Manual</option>
                            </select>

                        </label>

                        {commissionMode === 'manual' && (

                            <label className="space-y-2">
                                <span>Manual commission</span>
                                <input
                                    inputMode="decimal"
                                    className={inputClass}
                                    value={manualCommission}
                                    onChange={event =>
                                        setManualCommission(event.target.value)
                                    }
                                />
                            </label>

                        )}

                        <label className="space-y-2">
                            <span>Sender discount</span>
                            <input
                                inputMode="decimal"
                                className={inputClass}
                                value={senderDiscount}
                                onChange={event => setSenderDiscount(event.target.value)}
                            />
                        </label>

                    </div>

                    <label className="block space-y-2">

                        <span>Commission reason</span>

                        <textarea
                            className={inputClass}
                            maxLength={1000}
                            value={commissionReason}
                            onChange={event => setCommissionReason(event.target.value)}
                        />

                    </label>

                    <label className="block space-y-2">

                        <span>Notes</span>

                        <textarea
                            className={inputClass}
                            maxLength={1000}
                            value={notes}
                            onChange={event => setNotes(event.target.value)}
                        />

                    </label>

                    <button
                        type="button"
                        className={buttonClass}
                        disabled={!account || accountQuery.isError}
                        onClick={() => void calculatePreview()}
                    >
                        Calculate commission
                    </button>

                    {preview && (

                        <div className="space-y-4 rounded-xl border border-primary/40 p-4">

                            <h3 className="font-bold">
                                Commission preview
                            </h3>

                            <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

                                {[
                                    ['Principal', preview.amount],
                                    ['Sender commission', preview.sender_commission],
                                    ['Receiver commission', preview.receiver_commission],
                                    ['Discount', preview.commission_discount],
                                    ['Total commission', preview.total_commission],
                                    ['Customer amount', preview.customer_amount],
                                    ['Payout amount', preview.payout_amount],
                                ].map(([label, value]) => (

                                    <div key={label}>

                                        <dt className="text-sm opacity-70">
                                            {label}
                                        </dt>

                                        <dd className="font-bold">
                                            {value} {preview.currency_code}
                                        </dd>

                                    </div>

                                ))}

                            </dl>

                            <button
                                type="submit"
                                className={buttonClass}
                                disabled={
                                    direction === 'outgoing' &&
                                    !cashReady
                                }
                            >
                                Register remittance
                            </button>

                        </div>

                    )}

                </fieldset>

            </form>

            {result && (

                <div className="space-y-4 rounded-xl border border-emerald-500 p-5">

                    <h3 className="font-bold text-emerald-600">
                        Recorded remittance
                    </h3>

                    {recordedQuery.isError ? (
                        <p role="alert" className="text-red-600">
                            Remittance recorded, but its current status
                            could not be refreshed. Check remittance history.
                        </p>
                    ) : recordedQuery.data ? (
                        <>
                            {recordedQuery.isFetching && (
                                <p role="status" className="text-sm">
                                    Refreshing remittance details...
                                </p>
                            )}

                            <RemittanceDetailPanel
                                detail={recordedQuery.data}
                                darkMode={darkMode}
                            />
                        </>
                    ) : (
                        <p role="status">
                            Loading recorded remittance...
                        </p>
                    )}

                </div>

            )}

        </section>
    );
}

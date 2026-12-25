import { useState, useRef } from 'react';
import type { FormEvent } from 'react';
import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

import {
    ClipboardCheck,
    Lock,
    RefreshCw,
} from 'lucide-react';

import {
    useCashSessions,
    useRegisterAccounts,
    useCashCounts,
    useSessionBalance,
    useRecordOpeningCount,
    useRecordClosingCount,
    useCloseCashSession,
    useTreasuryPermissions,
} from '../../../hooks/useTreasury';

import {
    getApiErrorMessage,
} from '../../../lib/apiErrors';

import {
    formatMoney,
} from '../../../lib/treasuryMoney';

import type {
    CashCountType,
    DifferenceStatus,
} from '../../../types/treasury';


type CountSuccess =
    | {
        kind: 'count';
        id: number;
        difference: string;
        currency: string;
        status: DifferenceStatus;
    }
    | {
        kind: 'closure';
        id: number;
        code: string;
    };


interface Props {
    darkMode: boolean;
}


function validateCountAmount(
    value: string,
    decimalPlaces: number,
): string {

    const amount = value.trim();

    if (!/^\d+(\.\d+)?$/.test(amount)) {
        throw new Error(
            'Enter a valid non-negative cash amount.'
        );
    }

    const [whole, fraction = ''] = amount.split('.');

    if (whole.replace(/^0+/, '').length > 44) {
        throw new Error('Amount exceeds the supported limit.');
    }

    if (fraction.length > Math.min(decimalPlaces, 6)) {
        throw new Error(
            `This currency supports ${decimalPlaces} decimal places.`
        );
    }

    return amount;
}


export default function CashCountManagement({
    darkMode,
}: Props) {

    const {
        t,
        direction,
        date,
        errorText,
    } = useExchangeLocalization();


    function localizedError(message: string): string {

        if (message === 'Enter a valid non-negative cash amount.') {
            return t('treasury.count.invalidAmount');
        }

        if (message === 'Amount exceeds the supported limit.') {
            return t('treasury.count.limit');
        }

        const precision = /^This currency supports (\d+) decimal places\.$/.exec(message);

        if (precision) {
            return t('treasury.count.precision', {
                places: precision[1],
            });
        }

        return errorText(message);
    }


    const permissions = useTreasuryPermissions();

    const sessions = useCashSessions({
        status: 'open',
    });

    const accounts = useRegisterAccounts({
        include_inactive: true,
    });

    const [sessionId, setSessionId] = useState('');
    const [accountId, setAccountId] = useState('');

    const [countType, setCountType] =
        useState<CashCountType>('opening');

    const [amount, setAmount] = useState('');
    const [notes, setNotes] = useState('');
    const [reason, setReason] = useState('');

    const [confirmClose, setConfirmClose] =
        useState(false);

    const [error, setError] = useState('');
    const [success, setSuccess] = useState<CountSuccess | null>(null);

    const submissionLock = useRef(false);

    const selectedSession = (sessions.data ?? []).find(
        session => session.id === Number(sessionId),
    );

    const counts = useCashCounts(
        { session_id: Number(sessionId) },
        Boolean(selectedSession),
    );

    const countList = counts.data ?? [];

    const sessionAccounts = (accounts.data ?? []).filter(
        account =>
            account.register_id ===
                selectedSession?.register_id &&
            (
                account.is_active ||
                countList.some(
                    count =>
                        count.register_account_id === account.id
                )
            )
    );

    const eligibleAccounts = sessionAccounts.filter(account => {

        if (!account.is_active) {
            return false;
        }

        const opening = countList.some(count =>
            count.register_account_id === account.id &&
            count.count_type === 'opening'
        );

        const closing = countList.some(count =>
            count.register_account_id === account.id &&
            count.count_type === 'closing'
        );

        return countType === 'opening'
            ? !opening && !closing
            : opening && !closing;
    });

    const selectedAccount = eligibleAccounts.find(
        account => account.id === Number(accountId),
    );

    const balance = useSessionBalance(
        selectedSession?.id ?? 0,
        selectedAccount?.id ?? 0,
    );

    const recordOpening = useRecordOpeningCount();
    const recordClosing = useRecordClosingCount();
    const closeSession = useCloseCashSession();

    const busy =
        recordOpening.isPending ||
        recordClosing.isPending ||
        closeSession.isPending;

    const ready =
        Boolean(selectedSession) &&
        sessions.isSuccess &&
        accounts.isSuccess &&
        counts.isSuccess &&
        !sessions.isError &&
        !accounts.isError &&
        !counts.isError;

    const allCountsComplete =
        sessionAccounts.length > 0 &&
        sessionAccounts.every(account =>

            account.is_active &&

            countList.some(count =>
                count.register_account_id === account.id &&
                count.count_type === 'opening'
            ) &&

            countList.some(count =>
                count.register_account_id === account.id &&
                count.count_type === 'closing'
            )
        );

    const discrepancies = countList.filter(
        count => count.difference_status !== 'balanced',
    );

    const hasDiscrepancy = discrepancies.length > 0;

    const canClose =
        permissions.canOperate &&
        ready &&
        allCountsComplete &&
        (
            !hasDiscrepancy ||
            (
                permissions.canApproveDiscrepancy &&
                Boolean(reason.trim())
            )
        );

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const mutedClass = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    const inputClass =
        `w-full rounded-lg border px-3 py-2.5 text-sm ${
            darkMode
                ? 'border-slate-700 bg-slate-800 text-white'
                : 'border-slate-300 bg-white text-slate-900'
        }`;

    const buttonClass =
        'inline-flex items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50';


    async function refresh() {

        await Promise.all([
            sessions.refetch(),
            accounts.refetch(),
            ...(selectedSession
                ? [counts.refetch()]
                : []),
            ...(selectedAccount
                ? [balance.refetch()]
                : []),
        ]);
    }


    function resetForm() {

        setAccountId('');
        setAmount('');
        setNotes('');
        setReason('');
        setConfirmClose(false);
        setError('');
        setSuccess(null);
    }


    async function submitCount(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (
            submissionLock.current ||
            busy ||
            !permissions.canOperate ||
            !ready ||
            !selectedSession ||
            !selectedAccount ||
            !balance.isSuccess ||
            balance.isError
        ) {
            return;
        }

        submissionLock.current = true;

        setError('');
        setSuccess(null);
        setConfirmClose(false);

        try {

            const countedAmount = validateCountAmount(
                amount,
                selectedAccount.decimal_places,
            );

            const payload = {
                session_id: selectedSession.id,
                register_account_id: selectedAccount.id,
                counted_amount: countedAmount,
                notes: notes.trim(),
            };

            const result = countType === 'opening'
                ? await recordOpening.mutateAsync(payload)
                : await recordClosing.mutateAsync(payload);

            setAccountId('');
            setAmount('');
            setNotes('');

            setSuccess({
                kind: 'count',
                id: result.id,
                difference: result.difference,
                currency: result.currency,
                status: result.difference_status,
            });

        } catch (error) {

            setError(getApiErrorMessage(error));

        } finally {

            submissionLock.current = false;
        }
    }


    async function submitClosure(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (
            submissionLock.current ||
            busy ||
            !canClose ||
            !confirmClose ||
            !selectedSession
        ) {
            return;
        }

        submissionLock.current = true;

        setError('');
        setSuccess(null);

        try {

            const result = await closeSession.mutateAsync({
                id: selectedSession.id,
                data: {
                    discrepancy_reason:
                        hasDiscrepancy ? reason.trim() : '',
                },
            });

            setSessionId('');
            resetForm();

            setSuccess({
                kind: 'closure',
                id: result.id,
                code: result.register_code,
            });

        } catch (error) {

            setError(getApiErrorMessage(error));
            setConfirmClose(false);

        } finally {

            submissionLock.current = false;
        }
    }


    if (!permissions.canView) {
        return null;
    }


    return (

        <section
            dir={direction}
            className={`space-y-5 rounded-2xl border p-6 ${panelClass}`}
        >

            <div className="flex flex-wrap items-center justify-between gap-3">

                <div className="flex items-center gap-3">

                    <ClipboardCheck
                        size={24}
                        className="text-primary"
                    />

                    <div>

                        <h2 className="text-lg font-bold">
                            {t('treasury.count.title')}
                        </h2>

                        <p className={`mt-1 text-sm ${mutedClass}`}>
                            {t('treasury.count.description')}
                        </p>

                    </div>

                </div>

                <button
                    type="button"
                    disabled={busy}
                    onClick={() => void refresh()}
                    className={buttonClass}
                >
                    <RefreshCw size={16} />
                    {t('treasury.count.refresh')}
                </button>

            </div>


            {error && (

                <p
                    role="alert"
                    className="rounded-lg bg-red-500/10 p-3 text-sm text-red-500"
                >
                    {localizedError(error)}
                </p>

            )}


            {success && (

                <p
                    role="status"
                    className="rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-600"
                >
                    {success.kind === 'count'
                        ? t('treasury.count.countSuccess', {
                            id: success.id,
                            difference: formatMoney(success.difference),
                            currency: success.currency,
                            status: t(
                                'treasury.count.difference.' + success.status
                            ),
                        })
                        : t('treasury.count.closeSuccess', {
                            id: success.id,
                            code: success.code,
                        })}
                </p>

            )}


            <label className="block space-y-1 text-sm">

                <span>{t('treasury.count.session')}</span>

                <select
                    value={sessionId}
                    disabled={busy || sessions.isError}
                    className={inputClass}
                    onChange={event => {

                        setSessionId(event.target.value);
                        resetForm();
                    }}
                >

                    <option value="">
                        {t('treasury.count.openSession')}
                    </option>

                    {(sessions.data ?? []).map(session => (

                        <option
                            key={session.id}
                            value={session.id}
                        >
                            {session.register_code}
                            {' - '}{date(session.business_date)}
                        </option>

                    ))}

                </select>

            </label>


            {(sessions.isError ||
              accounts.isError ||
              counts.isError ||
              balance.isError) && (

                <p role="alert" className="text-sm text-red-500">
                    {t('treasury.count.loadError')}
                </p>

            )}


            {selectedSession && !ready && (

                <p className={`text-sm ${mutedClass}`}>
                    {t('treasury.count.waiting')}
                </p>

            )}


            {ready && (

                <>

                    <div className="overflow-x-auto">

                        <h3 className="mb-3 font-semibold">
                            {t('treasury.count.completion')}
                        </h3>

                        <table className="w-full whitespace-nowrap text-sm">

                            <thead className={mutedClass}>

                                <tr>

                                    {[
                                        'treasury.count.currency',
                                        'treasury.count.ledger',
                                        'treasury.count.opening',
                                        'treasury.count.closing',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            scope="col"
                                            className="p-3 text-start"
                                        >
                                            {t(label)}
                                        </th>

                                    ))}

                                </tr>

                            </thead>

                            <tbody>

                                {sessionAccounts.map(account => (

                                    <tr
                                        key={account.id}
                                        className={`border-t ${
                                            darkMode
                                                ? 'border-slate-700'
                                                : 'border-slate-200'
                                        }`}
                                    >

                                        <td className="p-3">
                                            {account.currency}
                                        </td>

                                        <td className="p-3">
                                            {account.account_code}
                                        </td>

                                        {(['opening', 'closing'] as const).map(type => (

                                            <td
                                                key={type}
                                                className="p-3"
                                            >

                                                {countList.some(count =>
                                                    count.register_account_id === account.id &&
                                                    count.count_type === type
                                                )
                                                    ? t('treasury.count.recorded')
                                                    : t('treasury.count.pending')}

                                            </td>

                                        ))}

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>


                    {permissions.canOperate && (

                        <form
                            onSubmit={submitCount}
                            className={`space-y-4 rounded-xl border p-4 ${panelClass}`}
                        >

                            <h3 className="font-semibold">
                                {t('treasury.count.recordTitle')}
                            </h3>

                            <fieldset
                                disabled={busy}
                                className="grid gap-4 md:grid-cols-2"
                            >

                                <label className="space-y-1 text-sm">

                                    <span>{t('treasury.count.countType')}</span>

                                    <select
                                        value={countType}
                                        className={inputClass}
                                        onChange={event => {

                                            setCountType(
                                                event.target.value as CashCountType
                                            );

                                            resetForm();
                                        }}
                                    >

                                        <option value="opening">
                                            {t('treasury.count.opening')}
                                        </option>

                                        <option value="closing">
                                            {t('treasury.count.closing')}
                                        </option>

                                    </select>

                                </label>


                                <label className="space-y-1 text-sm">

                                    <span>{t('treasury.count.account')}</span>

                                    <select
                                        required
                                        value={accountId}
                                        className={inputClass}
                                        onChange={event => {

                                            setAccountId(event.target.value);
                                            setAmount('');
                                            setNotes('');
                                        }}
                                    >

                                        <option value="">
                                            {t('treasury.count.selectAccount')}
                                        </option>

                                        {eligibleAccounts.map(account => (

                                            <option
                                                key={account.id}
                                                value={account.id}
                                            >
                                                {account.currency}
                                                {' - '}{account.account_code}
                                            </option>

                                        ))}

                                    </select>

                                </label>


                                <label className="space-y-1 text-sm">

                                    <span>{t('treasury.count.amount')}</span>

                                    <input
                                        required
                                        dir="ltr"
                                        type="text"
                                        inputMode="decimal"
                                        maxLength={51}
                                        value={amount}
                                        className={inputClass}
                                        onChange={event =>
                                            setAmount(event.target.value)
                                        }
                                    />

                                </label>


                                <div className={`rounded-lg border p-3 ${panelClass}`}>

                                    <p className={`text-xs ${mutedClass}`}>
                                        {t('treasury.count.expectedAmount')}
                                    </p>

                                    <p dir="ltr" className="mt-2 break-all text-xl font-bold">

                                        {balance.isSuccess &&
                                         !balance.isError
                                            ? formatMoney(
                                                countType === 'opening'
                                                    ? balance.data.opening_balance
                                                    : balance.data.expected_balance
                                              ) + ' ' + balance.data.currency
                                            : '-'}

                                    </p>

                                </div>


                                <label className="space-y-1 text-sm md:col-span-2">

                                    <span>{t('treasury.count.notes')}</span>

                                    <textarea
                                        rows={2}
                                        maxLength={1000}
                                        value={notes}
                                        className={inputClass}
                                        onChange={event =>
                                            setNotes(event.target.value)
                                        }
                                    />

                                </label>

                            </fieldset>


                            {eligibleAccounts.length === 0 && (

                                <p className={`text-sm ${mutedClass}`}>
                                    {t('treasury.count.noEligible')}
                                </p>

                            )}


                            <button
                                type="submit"
                                disabled={
                                    busy ||
                                    !selectedAccount ||
                                    !amount.trim() ||
                                    !balance.isSuccess ||
                                    balance.isError
                                }
                                className={buttonClass}
                            >

                                <ClipboardCheck size={16} />

                                {busy
                                    ? t('treasury.count.processing')
                                    : t('treasury.count.record')}

                            </button>

                        </form>

                    )}


                    <div className="overflow-x-auto">

                        <h3 className="mb-3 font-semibold">
                            {t('treasury.count.recordedTitle')}
                        </h3>

                        <table className="w-full whitespace-nowrap text-sm">

                            <thead className={mutedClass}>

                                <tr>

                                    {[
                                        'treasury.count.currency',
                                        'treasury.count.type',
                                        'treasury.count.expected',
                                        'treasury.count.counted',
                                        'treasury.count.difference',
                                        'treasury.count.status',
                                        'treasury.count.countedBy',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            scope="col"
                                            className="p-3 text-start"
                                        >
                                            {t(label)}
                                        </th>

                                    ))}

                                </tr>

                            </thead>

                            <tbody>

                                {countList.map(count => (

                                    <tr
                                        key={count.id}
                                        className={`border-t ${
                                            darkMode
                                                ? 'border-slate-700'
                                                : 'border-slate-200'
                                        }`}
                                    >

                                        <td className="p-3">
                                            {count.currency}
                                        </td>

                                        <td className="p-3">
                                            {t('treasury.count.' + count.count_type)}
                                        </td>

                                        <td dir="ltr" className="p-3">
                                            {formatMoney(count.expected_amount)}
                                        </td>

                                        <td dir="ltr" className="p-3">
                                            {formatMoney(count.counted_amount)}
                                        </td>

                                        <td dir="ltr" className="p-3">
                                            {formatMoney(count.difference)}
                                        </td>

                                        <td className={`p-3 font-medium ${
                                            count.difference_status === 'balanced'
                                                ? 'text-emerald-600'
                                                : 'text-amber-600'
                                        }`}>
                                            {t('treasury.count.difference.' + count.difference_status)}
                                        </td>

                                        <td className="p-3">
                                            {count.counted_by}
                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                        {countList.length === 0 && (

                            <p className={`p-3 text-sm ${mutedClass}`}>
                                {t('treasury.count.noCounts')}
                            </p>

                        )}

                    </div>


                    {permissions.canOperate && (

                        <form
                            onSubmit={submitClosure}
                            className={`space-y-4 rounded-xl border p-4 ${panelClass}`}
                        >

                            <div className="flex items-center gap-2">

                                <Lock size={20} />

                                <h3 className="font-semibold">
                                    {t('treasury.count.close')}
                                </h3>

                            </div>


                            {!allCountsComplete && (

                                <p className="text-sm text-amber-600">
                                    {t('treasury.count.requiredCounts')}
                                </p>

                            )}


                            {hasDiscrepancy && (

                                <div className="space-y-3">

                                    <p className="text-sm text-amber-600">
                                        {t('treasury.count.discrepancies', {
                                            count: discrepancies.length,
                                        })}
                                    </p>

                                    {permissions.canApproveDiscrepancy ? (

                                        <label className="block space-y-1 text-sm">

                                            <span>{t('treasury.count.reason')}</span>

                                            <textarea
                                                required
                                                disabled={busy}
                                                rows={3}
                                                maxLength={1000}
                                                value={reason}
                                                className={inputClass}
                                                onChange={event => {

                                                    setReason(event.target.value);
                                                    setConfirmClose(false);
                                                }}
                                            />

                                        </label>

                                    ) : (

                                        <p className={`text-sm ${mutedClass}`}>
                                            {t('treasury.count.manager')}
                                        </p>

                                    )}

                                </div>

                            )}


                            {canClose && (

                                <label className="flex items-start gap-3 text-sm">

                                    <input
                                        type="checkbox"
                                        checked={confirmClose}
                                        disabled={busy}
                                        onChange={event =>
                                            setConfirmClose(event.target.checked)
                                        }
                                    />

                                    <span>
                                        {t('treasury.count.confirmation')}
                                    </span>

                                </label>

                            )}


                            <button
                                type="submit"
                                disabled={
                                    busy ||
                                    !canClose ||
                                    !confirmClose
                                }
                                className={buttonClass}
                            >

                                <Lock size={16} />

                                {closeSession.isPending
                                    ? t('treasury.count.closingNow')
                                    : t('treasury.count.close')}

                            </button>

                        </form>

                    )}

                </>

            )}

        </section>

    );
}

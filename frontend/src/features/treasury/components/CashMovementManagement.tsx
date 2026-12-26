import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
import { treasuryMovementErrorKeys } from '../../../i18n/treasuryMovementResources';
import { useAuth } from '../../../hooks/useAuth';

import {
    loadPendingMovement,
    savePendingMovement,
    clearPendingMovement,
} from '../../../lib/treasuryRecovery';

import type {
    PendingMovement,
} from '../../../lib/treasuryRecovery';

import { useRef, useState } from 'react';
import type { FormEvent } from 'react';

import {
    ArrowDownLeft,
    ArrowUpRight,
    ArrowLeftRight,
    Wallet,
} from 'lucide-react';

import {
    useCashSessions,
    useRegisterAccounts,
    useCashCounts,
    useRegisterAccountBalance,
    useCashIn,
    useCashOut,
    useCashTransfer,
    useTreasuryPermissions,
} from '../../../hooks/useTreasury';

import {
    useAllLedgerAccounts,
} from '../../../hooks/useAccounting';

import {
    getApiErrorMessage,
} from '../../../lib/apiErrors';

import {
    createTransactionReference,
    validateMovementAmount,
    formatMoney,
} from '../../../lib/treasuryMoney';

import type {
    CashTransactionType,
    CashTransaction,
} from '../../../types/treasury';


interface Props {
    darkMode: boolean;
}


const operations = [
    {
        type: 'cash_in',
        label: 'treasury.movement.operation.cash_in',
        icon: ArrowDownLeft,
    },
    {
        type: 'cash_out',
        label: 'treasury.movement.operation.cash_out',
        icon: ArrowUpRight,
    },
    {
        type: 'transfer',
        label: 'treasury.movement.operation.transfer',
        icon: ArrowLeftRight,
    },
] as const;


export default function CashMovementManagement(props: Props) {

    const { user } = useAuth();

    if (!user?.is_active) {
        return null;
    }

    return (
        <CashMovementForm
            key={user.id}
            userId={user.id}
            darkMode={props.darkMode}
        />
    );
}


function CashMovementForm({
    darkMode,
    userId,
}: Props & { userId: number }) {

    const {
        t,
        language,
        direction,
        date,
        errorText,
    } = useExchangeLocalization();

    function localizedError(message: string): string {

        const precision = message.match(
            /^This currency supports (\d+) decimal places\.$/,
        );

        if (precision) {
            return t('treasury.movement.error.precision', {
                places: precision[1],
            });
        }

        const clearFailure =
            'Transaction confirmed, but recovery storage could not be cleared. ';

        if (message.startsWith(clearFailure)) {

            return t('treasury.movement.error.clearFailed', {
                detail: localizedError(
                    message.slice(clearFailure.length),
                ),
            });
        }

        if (
            Object.prototype.hasOwnProperty.call(
                treasuryMovementErrorKeys,
                message,
            )
        ) {
            return t(treasuryMovementErrorKeys[message]);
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

    const [type, setType] =
        useState<CashTransactionType>('cash_in');

    const [sessionId, setSessionId] = useState('');
    const [accountId, setAccountId] = useState('');

    const [destinationSessionId, setDestinationSessionId] =
        useState('');

    const [destinationAccountId, setDestinationAccountId] =
        useState('');

    const [counterpartId, setCounterpartId] = useState('');

    const [amount, setAmount] = useState('');
    const [description, setDescription] = useState('');

    const [error, setError] = useState('');

    const [result, setResult] =
        useState<CashTransaction | null>(null);

    const [recovery] = useState(() => {

        try {

            return {
                movement: loadPendingMovement(userId),
                error: '',
            };

        } catch (error) {

            return {
                movement: null,
                error: getApiErrorMessage(error),
            };
        }
    });

    const [pending, setPending] =
        useState<PendingMovement | null>(
            recovery.movement,
        );

    const [recoveryError, setRecoveryError] =
        useState(recovery.error);

    const submissionLock = useRef(false);

    const cashIn = useCashIn();
    const cashOut = useCashOut();
    const transfer = useCashTransfer();

    const sessionList = sessions.data ?? [];
    const accountList = accounts.data ?? [];

    const selectedSession = sessionList.find(
        session => session.id === Number(sessionId),
    );

    const sourceCounts = useCashCounts(
        { session_id: Number(sessionId) },
        Boolean(selectedSession),
    );

    const destinationCounts = useCashCounts(
        { session_id: Number(destinationSessionId) },
        type === 'transfer' &&
        Boolean(destinationSessionId),
    );

    const sourceAccounts = accountList.filter(account =>

        account.is_active &&

        account.register_id ===
            selectedSession?.register_id &&

        sourceCounts.data?.some(count =>
            count.register_account_id === account.id &&
            count.count_type === 'opening'
        ) &&

        !sourceCounts.data?.some(count =>
            count.register_account_id === account.id &&
            count.count_type === 'closing'
        )
    );

    const selectedAccount = sourceAccounts.find(
        account => account.id === Number(accountId),
    );

    const destinationSessions = sessionList.filter(session =>

        session.id !== selectedSession?.id &&

        session.register_id !==
            selectedSession?.register_id &&

        session.business_date ===
            selectedSession?.business_date &&

        accountList.some(account =>
            account.is_active &&
            account.register_id === session.register_id &&
            account.currency_id === selectedAccount?.currency_id
        )
    );

    const destinationSession = destinationSessions.find(
        session =>
            session.id === Number(destinationSessionId),
    );

    const destinationAccounts = accountList.filter(account =>

        account.is_active &&

        account.register_id ===
            destinationSession?.register_id &&

        account.currency_id ===
            selectedAccount?.currency_id &&

        destinationCounts.data?.some(count =>
            count.register_account_id === account.id &&
            count.count_type === 'opening'
        ) &&

        !destinationCounts.data?.some(count =>
            count.register_account_id === account.id &&
            count.count_type === 'closing'
        )
    );

    const selectedDestination = destinationAccounts.find(
        account =>
            account.id === Number(destinationAccountId),
    );

    const ledgerAccounts = useAllLedgerAccounts(
        {
            currency: selectedAccount?.currency_id,
            is_active: true,
            is_postable: true,
        },
        permissions.canMoveCash &&
        Boolean(selectedAccount) &&
        type !== 'transfer',
    );

    const mappedLedgerIds = new Set(
        accountList.map(account => account.account_id),
    );

    const counterpartAccounts =
        (ledgerAccounts.data ?? []).filter(account =>

            account.is_active &&
            account.is_postable &&

            account.currency ===
                selectedAccount?.currency_id &&

            !mappedLedgerIds.has(account.id) &&

            account.parent_code !== '1100' &&
            account.parent_code !== '1400' &&
            !account.code.startsWith('1400-')
        );

    const balance = useRegisterAccountBalance(
        selectedAccount?.id ?? 0,
    );

    const busy =
        cashIn.isPending ||
        cashOut.isPending ||
        transfer.isPending;

    const locked =
        busy ||
        pending !== null ||
        Boolean(recoveryError);

    const baseReady =
        sessions.isSuccess &&
        accounts.isSuccess &&
        !sessions.isError &&
        !accounts.isError;

    const ready =
        baseReady &&
        sourceCounts.isSuccess &&
        !sourceCounts.isError &&
        Boolean(selectedAccount) &&
        balance.isSuccess &&
        !balance.isError &&
        (
            type === 'transfer'
                ? destinationCounts.isSuccess &&
                  !destinationCounts.isError &&
                  Boolean(selectedDestination)
                : ledgerAccounts.isSuccess &&
                  !ledgerAccounts.isError &&
                  counterpartAccounts.some(account =>
                      account.id === Number(counterpartId)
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


    function resetDependentFields() {

        setDestinationSessionId('');
        setDestinationAccountId('');
        setCounterpartId('');
    }


    function changeOperation(value: CashTransactionType) {

        if (locked) {
            return;
        }

        setType(value);
        setSessionId('');
        setAccountId('');
        setAmount('');
        setDescription('');
        setError('');
        setResult(null);

        resetDependentFields();
    }


    async function executeMovement(
        movement: PendingMovement,
    ) {

        if (
            submissionLock.current ||
            recoveryError ||
            !permissions.canMoveCash
        ) {
            return;
        }

        submissionLock.current = true;

        setError('');
        setResult(null);

        try {

            try {

                savePendingMovement(userId, movement);

            } catch (error) {

                setRecoveryError(
                    getApiErrorMessage(error),
                );

                return;
            }

            setPending(movement);

            let transaction: CashTransaction;

            if (movement.type === 'transfer') {

                transaction = await transfer.mutateAsync(
                    movement.payload,
                );

            } else if (movement.type === 'cash_in') {

                transaction = await cashIn.mutateAsync(
                    movement.payload,
                );

            } else {

                transaction = await cashOut.mutateAsync(
                    movement.payload,
                );
            }

            if (
                transaction.reference !==
                    movement.payload.reference ||
                transaction.created_by_id !== userId ||
                transaction.transaction_type !== movement.type
            ) {
                throw new Error(
                    'The server response could not be verified.',
                );
            }

            setResult(transaction);

            try {

                clearPendingMovement(userId, movement);

                setPending(null);

            } catch (error) {

                setRecoveryError(
                    'Transaction confirmed, but recovery storage could not be cleared. ' +
                    getApiErrorMessage(error),
                );

                return;
            }

            setAmount('');
            setDescription('');

        } catch (error) {

            setError(getApiErrorMessage(error));

        } finally {

            submissionLock.current = false;
        }
    }


    async function submitMovement(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (
            locked ||
            !ready ||
            !permissions.canMoveCash ||
            !selectedSession ||
            !selectedAccount
        ) {
            return;
        }

        setError('');
        setResult(null);

        try {

            const validatedAmount = validateMovementAmount(
                amount,
                selectedAccount.decimal_places,
            );

            const text = description.trim();

            if (!text || text.length > 1000) {
                throw new Error(
                    'A description of 1-1000 characters is required.'
                );
            }

            const base = {
                reference: createTransactionReference(),
                amount: validatedAmount,
                description: text,
            };

            if (type === 'transfer') {

                if (
                    !destinationSession ||
                    !selectedDestination
                ) {
                    throw new Error(
                        'Select a valid transfer destination.'
                    );
                }

                await executeMovement({
                    type: 'transfer',
                    payload: {
                        ...base,
                        source_session_id:
                            selectedSession.id,
                        source_register_account_id:
                            selectedAccount.id,
                        destination_session_id:
                            destinationSession.id,
                        destination_register_account_id:
                            selectedDestination.id,
                    },
                });

            } else {

                const counterpart =
                    counterpartAccounts.find(account =>
                        account.id === Number(counterpartId)
                    );

                if (!counterpart) {
                    throw new Error(
                        'Select a valid counterpart ledger account.'
                    );
                }

                await executeMovement({
                    type,
                    payload: {
                        ...base,
                        session_id: selectedSession.id,
                        register_account_id:
                            selectedAccount.id,
                        counterpart_account_id:
                            counterpart.id,
                    },
                });
            }

        } catch (error) {

            setError(getApiErrorMessage(error));
        }
    }


    if (!permissions.canMoveCash) {
        return null;
    }


    return (

        <section
            dir={direction}
            className={`space-y-5 rounded-2xl border p-6 ${panelClass}`}
        >

            <div className="flex items-center gap-3">

                <Wallet
                    size={24}
                    className="text-primary"
                />

                <div>

                    <h2 className="text-lg font-bold">
                        {t('treasury.movement.title')}
                    </h2>

                    <p className={`mt-1 text-sm ${mutedClass}`}>
                        {t('treasury.movement.description')}
                    </p>

                </div>

            </div>


            <div className="grid gap-3 sm:grid-cols-3">

                {operations.map(operation => (

                    <button
                        key={operation.type}
                        type="button"
                        disabled={locked}
                        aria-pressed={type === operation.type}
                        onClick={() =>
                            changeOperation(operation.type)
                        }
                        className={`flex items-center justify-center gap-2 rounded-xl border p-4 text-sm font-medium disabled:opacity-50 ${
                            type === operation.type
                                ? 'border-primary bg-primary/10 text-primary'
                                : panelClass
                        }`}
                    >

                        <operation.icon size={20} />

                        {t(operation.label)}

                    </button>

                ))}

            </div>


            {error && (

                <p
                    role="alert"
                    className="rounded-lg bg-red-500/10 p-4 text-sm text-red-500"
                >
                    {localizedError(error)}
                </p>

            )}


            {result && (

                <div
                    role="status"
                    className="space-y-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm"
                >

                    <p className="font-semibold text-emerald-600">
                        {t('treasury.movement.recorded')}
                    </p>

                    <p>
                        {t('treasury.movement.resultAmount', {
                            amount: formatMoney(result.amount),
                            currency: result.currency,
                        })}
                    </p>

                    <p>
                        {t('treasury.movement.transactionId', {
                            id: result.id,
                        })}
                    </p>

                    <p>
                        {t('treasury.movement.journal', {
                            journal: result.journal_entry_number,
                        })}
                    </p>

                    <p className="break-all">
                        {t('treasury.movement.reference', {
                            reference: result.reference,
                        })}
                    </p>

                </div>

            )}


            {recoveryError && (

                <div
                    role="alert"
                    className="space-y-2 rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm"
                >

                    <p className="font-semibold text-red-500">
                        {t('treasury.movement.recoveryBlocked')}
                    </p>

                    <p>{localizedError(recoveryError)}</p>

                    <p>
                        {t('treasury.movement.replacementWarning')}
                    </p>

                </div>

            )}


            {pending && !busy && !recoveryError && (

                <div className="space-y-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm">

                    <p className="font-semibold">
                        {t('treasury.movement.verificationRequired')}
                    </p>

                    <p>
                        {t('treasury.movement.duplicateWarning')}
                    </p>

                    <p>
                        {t('treasury.movement.pendingOperation', {
                            operation: t(
                                'treasury.movement.operation.' + pending.type,
                            ),
                        })}
                    </p>

                    <p>
                        {t('treasury.movement.pendingAmount', {
                            amount: formatMoney(pending.payload.amount),
                        })}
                    </p>

                    <p className="whitespace-pre-wrap break-words">
                        {t('treasury.movement.pendingDescription', {
                            description: pending.payload.description,
                        })}
                    </p>

                    {pending.type === 'transfer' ? (

                        <div className="space-y-1">

                            <p>
                                {t('treasury.movement.pendingSourceSession', { id: pending.payload.source_session_id })}
                            </p>

                            <p>
                                {t('treasury.movement.pendingSourceAccount', { id: pending.payload.source_register_account_id })}
                            </p>

                            <p>
                                {t('treasury.movement.pendingDestinationSession', { id: pending.payload.destination_session_id })}
                            </p>

                            <p>
                                {t('treasury.movement.pendingDestinationAccount', { id: pending.payload.destination_register_account_id })}
                            </p>

                        </div>

                    ) : (

                        <div className="space-y-1">

                            <p>
                                {t('treasury.movement.pendingSession', { id: pending.payload.session_id })}
                            </p>

                            <p>
                                {t('treasury.movement.pendingRegisterAccount', { id: pending.payload.register_account_id })}
                            </p>

                            <p>
                                {t('treasury.movement.pendingCounterpartAccount', { id: pending.payload.counterpart_account_id })}
                            </p>

                        </div>

                    )}

                    <p className="break-all">
                        {t('treasury.movement.reference', {
                            reference: pending.payload.reference,
                        })}
                    </p>

                    <button
                        type="button"
                        className={buttonClass}
                        onClick={() => {

                            if (window.confirm(
                                t('treasury.movement.retryConfirm')
                            )) {

                                void executeMovement(pending);
                            }
                        }}
                    >
                        {t('treasury.movement.retry')}
                    </button>

                </div>

            )}


            <form
                onSubmit={submitMovement}
                className="space-y-4"
            >

                <fieldset
                    disabled={locked || !baseReady}
                    className="grid gap-4 md:grid-cols-2"
                >

                    <label className="space-y-1 text-sm">

                        <span>
                            {type === 'transfer'
                                ? t('treasury.movement.sourceSession')
                                : t('treasury.movement.cashSession')}
                        </span>

                        <select
                            required
                            value={sessionId}
                            className={inputClass}
                            onChange={event => {

                                setSessionId(event.target.value);
                                setAccountId('');

                                resetDependentFields();
                            }}
                        >

                            <option value="">
                                {t('treasury.movement.selectSession')}
                            </option>

                            {sessionList.map(session => (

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


                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.movement.currencyAccount')}</span>

                        <select
                            required
                            disabled={
                                !sessionId ||
                                !sourceCounts.isSuccess
                            }
                            value={accountId}
                            className={inputClass}
                            onChange={event => {

                                setAccountId(event.target.value);

                                resetDependentFields();
                            }}
                        >

                            <option value="">
                                {t('treasury.movement.selectCurrencyAccount')}
                            </option>

                            {sourceAccounts.map(account => (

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


                    {type === 'transfer' ? (

                        <>

                            <label className="space-y-1 text-sm">

                                <span>{t('treasury.movement.destinationSession')}</span>

                                <select
                                    required
                                    disabled={!selectedAccount}
                                    value={destinationSessionId}
                                    className={inputClass}
                                    onChange={event => {

                                        setDestinationSessionId(
                                            event.target.value,
                                        );

                                        setDestinationAccountId('');
                                    }}
                                >

                                    <option value="">
                                        {t('treasury.movement.selectDestination')}
                                    </option>

                                    {destinationSessions.map(session => (

                                        <option
                                            key={session.id}
                                            value={session.id}
                                        >
                                            {session.register_code}
                                        </option>

                                    ))}

                                </select>

                            </label>


                            <label className="space-y-1 text-sm">

                                <span>{t('treasury.movement.destinationCurrencyAccount')}</span>

                                <select
                                    required
                                    disabled={
                                        !destinationSessionId ||
                                        !destinationCounts.isSuccess
                                    }
                                    value={destinationAccountId}
                                    className={inputClass}
                                    onChange={event =>
                                        setDestinationAccountId(
                                            event.target.value,
                                        )
                                    }
                                >

                                    <option value="">
                                        {t('treasury.movement.selectAccount')}
                                    </option>

                                    {destinationAccounts.map(account => (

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

                        </>

                    ) : (

                        <label className="space-y-1 text-sm md:col-span-2">

                            <span>{t('treasury.movement.counterpartLedgerAccount')}</span>

                            <select
                                required
                                disabled={
                                    !selectedAccount ||
                                    !ledgerAccounts.isSuccess
                                }
                                value={counterpartId}
                                className={inputClass}
                                onChange={event =>
                                    setCounterpartId(
                                        event.target.value,
                                    )
                                }
                            >

                                <option value="">
                                    {t('treasury.movement.selectLedgerAccount')}
                                </option>

                                {counterpartAccounts.map(account => (

                                    <option
                                        key={account.id}
                                        value={account.id}
                                    >
                                        {account.code}
                                        {' - '}{language === 'fa'
                                            ? account.name_fa || account.name_en
                                            : account.name_en || account.name_fa}
                                    </option>

                                ))}

                            </select>

                        </label>

                    )}


                    <label className="space-y-1 text-sm">

                        <span>
                            {t('treasury.movement.amount', {
                                currency: selectedAccount?.currency ?? '',
                            })}
                        </span>

                        <input
                            required
                            dir="ltr"
                            type="text"
                            inputMode="decimal"
                            maxLength={32}
                            value={amount}
                            className={inputClass}
                            placeholder="0.00"
                            onChange={event =>
                                setAmount(event.target.value)
                            }
                        />

                    </label>


                    <div className={`rounded-lg border p-3 ${panelClass}`}>

                        <p className={`text-xs ${mutedClass}`}>
                            {t('treasury.movement.ledgerBalance')}
                        </p>

                        <p
                            dir="ltr"
                            className="mt-2 break-all text-xl font-bold tabular-nums"
                        >

                            {balance.isSuccess &&
                             !balance.isError
                                ? `${formatMoney(balance.data.balance)} ${balance.data.currency}`
                                : '-'}

                        </p>

                    </div>


                    <label className="space-y-1 text-sm md:col-span-2">

                        <span>{t('treasury.movement.transactionDescription')}</span>

                        <textarea
                            required
                            rows={3}
                            maxLength={1000}
                            value={description}
                            className={inputClass}
                            onChange={event =>
                                setDescription(event.target.value)
                            }
                        />

                    </label>

                </fieldset>


                {sessionId &&
                 sourceCounts.isSuccess &&
                 sourceAccounts.length === 0 && (

                    <p className="text-sm text-amber-600">
                        {t('treasury.movement.noEligibleAccounts')}
                    </p>

                )}


                {(sessions.isError ||
                  accounts.isError ||
                  sourceCounts.isError ||
                  destinationCounts.isError ||
                  ledgerAccounts.isError ||
                  balance.isError) && (

                    <p role="alert" className="text-sm text-red-500">
                        {t('treasury.movement.loadError')}
                    </p>

                )}


                <button
                    type="submit"
                    disabled={
                        locked ||
                        !ready ||
                        !amount.trim() ||
                        !description.trim()
                    }
                    className={buttonClass}
                >

                    {busy
                        ? t('treasury.movement.processing')
                        : type === 'cash_in'
                            ? t('treasury.movement.recordCashIn')
                            : type === 'cash_out'
                                ? t('treasury.movement.recordCashOut')
                                : t('treasury.movement.recordTransfer')}

                </button>

            </form>

        </section>

    );
}

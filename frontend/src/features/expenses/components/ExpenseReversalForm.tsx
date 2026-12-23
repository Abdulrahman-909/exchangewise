import {
    useCallback,
    useRef,
    useState,
    useSyncExternalStore,
} from 'react';

import type { FormEvent } from 'react';

import { isAxiosError } from 'axios';

import { useAuth } from '../../../hooks/useAuth';

import {
    useExpensePermissions,
    useReverseExpenseTransaction,
} from '../../../hooks/useExpenses';

import {
    useCashSessions,
    useRegisterAccounts,
    useCashCounts,
    useRegisterAccountBalance,
} from '../../../hooks/useTreasury';

import {
    currentKabulBusinessDate,
} from '../../../lib/remittanceDates';

import {
    createTransactionReference,
    formatMoney,
} from '../../../lib/treasuryMoney';

import {
    loadPendingExpenseTransaction,
    savePendingExpenseTransaction,
    clearPendingExpenseTransaction,
    subscribePendingExpenseTransaction,
} from '../../../lib/expenseRecovery';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    ExpenseTransaction,
    ExpenseTransactionReverse,
} from '../../../types/expenses';


const INVALID_STORAGE = 'invalid-recovery-storage';


function moneyUnits(value: string): bigint {

    if (!/^-?[0-9]+([.][0-9]{1,6})?$/.test(value)) {

        throw new Error(
            'Invalid monetary balance.',
        );
    }

    const negative =
        value.startsWith('-');

    const [whole, fraction = ''] =
        value.replace(/^-/, '').split('.');

    const units =
        BigInt(whole) * BigInt(1000000) +
        BigInt(fraction.padEnd(6, '0'));

    return negative ? -units : units;
}


function knownRejection(error: unknown): boolean {

    return (

        isAxiosError(error) &&

        error.response !== undefined &&

        [400, 401, 403, 404, 422].includes(
            error.response.status,
        )
    );
}


export default function ExpenseReversalForm({
    transaction,
    darkMode,
}: {
    transaction: ExpenseTransaction;
    darkMode: boolean;
}) {

    const { user } = useAuth();

    const { canManage } =
        useExpensePermissions();

    if (
        !user ||
        !canManage ||
        transaction.operation === 'reversal'
    ) {
        return null;
    }

    return (

        <ReversalContent
            key={`${user.id}:${transaction.id}`}
            userId={user.id}
            transaction={transaction}
            darkMode={darkMode}
        />

    );
}


function ReversalContent({
    userId,
    transaction,
    darkMode,
}: {
    userId: number;
    transaction: ExpenseTransaction;
    darkMode: boolean;
}) {

    const [expanded, setExpanded] =
        useState(false);

    const [sessionId, setSessionId] =
        useState('');

    const [reason, setReason] =
        useState('');

    const [busy, setBusy] =
        useState(false);

    const [error, setError] =
        useState('');

    const [message, setMessage] =
        useState('');

    const [originalPayload, setOriginalPayload] =
        useState<ExpenseTransactionReverse | null>(null);

    const lock = useRef(false);

    const subscribe = useCallback(

        (listener: () => void) =>

            subscribePendingExpenseTransaction(
                userId,
                listener,
            ),

        [userId],
    );

    const getSnapshot = useCallback(

        () => {

            try {

                return loadPendingExpenseTransaction(
                    userId,
                );

            } catch {

                return INVALID_STORAGE;
            }
        },

        [userId],
    );

    const pendingReference =
        useSyncExternalStore(
            subscribe,
            getSnapshot,
        );

    const alreadyReversed =
        transaction.reversal_transaction_id !== null;

    const recoveryRequired =
        pendingReference !== null;

    const disabled =
        busy ||
        recoveryRequired ||
        alreadyReversed;

    const businessDate =
        currentKabulBusinessDate();

    const cashOut =
        transaction.cash_operation === 'cash_in';

    const sessions = useCashSessions({

        status: 'open',

        business_date: businessDate,
    });

    const accounts = useRegisterAccounts({

        currency_id: transaction.currency_id,
    });

    const eligibleSessions =
        sessions.data?.filter(session =>

            session.status === 'open' &&

            session.business_date === businessDate &&

            accounts.data?.some(account =>

                account.register_id === session.register_id &&

                account.currency_id === transaction.currency_id &&

                account.is_active,
            ),

        ) ?? [];

    const selectedSession =
        eligibleSessions.find(
            session =>
                session.id === Number(sessionId),
        );

    const registerAccount =
        accounts.data?.find(account =>

            account.register_id === selectedSession?.register_id &&

            account.currency_id === transaction.currency_id &&

            account.is_active,
        );

    const counts = useCashCounts(

        {
            session_id: selectedSession?.id,
        },

        Boolean(selectedSession),
    );

    const balance =
        useRegisterAccountBalance(
            registerAccount?.id ?? 0,
        );

    const openingCount =
        counts.data?.some(count =>

            count.register_account_id === registerAccount?.id &&

            count.count_type === 'opening',

        ) ?? false;

    const closingCount =
        counts.data?.some(count =>

            count.register_account_id === registerAccount?.id &&

            count.count_type === 'closing',

        ) ?? false;

    const queryFailed =

        sessions.isError ||

        accounts.isError ||

        counts.isError ||

        balance.isError;

    const reverse =
        useReverseExpenseTransaction();

    const ready = Boolean(

        selectedSession &&

        registerAccount &&

        openingCount &&

        !closingCount &&

        balance.data &&

        reason.trim() &&

        !queryFailed &&

        !disabled
    );

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const secondaryButton =
        'rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-40';

    const reverseButton =
        'rounded-lg bg-red-600 px-4 py-2 text-white disabled:opacity-40';


    function openForm() {

        setExpanded(true);

        setSessionId('');

        setReason('');

        setError('');

        setMessage('');
    }


    async function send(
        payload: ExpenseTransactionReverse,
        retry: boolean,
    ) {

        if (lock.current) {
            return;
        }

        lock.current = true;

        setBusy(true);

        setError('');

        setMessage('');

        let saved = false;

        try {

            const existing =
                loadPendingExpenseTransaction(
                    userId,
                );

            if (

                (!retry && existing !== null) ||

                (retry && existing !== payload.reference)

            ) {

                throw new Error(
                    'Another financial transaction requires verification.',
                );
            }

            savePendingExpenseTransaction(

                userId,

                payload.reference,
            );

            saved = true;

            setOriginalPayload(payload);

            const result =
                await reverse.mutateAsync({

                    id: transaction.id,

                    data: payload,
                });

            if (

                result.reference.toLowerCase()
                    !== payload.reference.toLowerCase() ||

                result.operation !== 'reversal' ||

                result.reversal_of_id !== transaction.id ||

                result.created_by_id !== userId

            ) {

                throw new Error(
                    'Reversal response requires verification.',
                );
            }

            const remaining =
                loadPendingExpenseTransaction(
                    userId,
                );

            if (remaining === payload.reference) {

                clearPendingExpenseTransaction(

                    userId,

                    payload.reference,
                );
            }

            setOriginalPayload(null);

            setReason('');

            setExpanded(false);

            setMessage(

                `Transaction reversed successfully. ` +

                `Reversal #${result.id}. ` +

                `Journal: ${result.journal_number}`,
            );

        } catch (err) {

            if (

                saved &&

                !retry &&

                knownRejection(err)

            ) {

                try {

                    clearPendingExpenseTransaction(

                        userId,

                        payload.reference,
                    );

                    setOriginalPayload(null);

                } catch {

                    setError(
                        'Recovery record requires verification.',
                    );

                    return;
                }
            }

            setError(
                getApiErrorMessage(err),
            );

        } finally {

            lock.current = false;

            setBusy(false);
        }
    }


    async function submit(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (
            !ready ||
            lock.current ||
            !selectedSession ||
            !balance.data
        ) {
            return;
        }

        setError('');

        try {

            if (

                selectedSession.business_date
                    !== currentKabulBusinessDate()

            ) {

                throw new Error(
                    'Select a current business-date cash session.',
                );
            }

            if (

                cashOut &&

                moneyUnits(transaction.amount) >
                    moneyUnits(balance.data.balance)

            ) {

                throw new Error(
                    'Insufficient cash to reverse this transaction.',
                );
            }

            if (!reason.trim()) {

                throw new Error(
                    'A reversal reason is required.',
                );
            }

            const confirmed = window.confirm(

                `Reverse transaction #${transaction.id} ` +

                `for ${transaction.amount} ` +

                `${transaction.currency_code}? ` +

                'The original record will be preserved.',
            );

            if (!confirmed) {
                return;
            }

            await send({

                reference:
                    createTransactionReference(),

                session_id:
                    selectedSession.id,

                reason:
                    reason.trim(),

            }, false);

        } catch (err) {

            setError(
                getApiErrorMessage(err),
            );
        }
    }


    return (

        <section className="space-y-4 rounded-xl border border-slate-500/30 p-4">

            <h3 className="font-bold">
                Transaction Reversal
            </h3>

            {message && (

                <p role="status" className="text-emerald-500">
                    {message}
                </p>

            )}

            {error && (

                <p role="alert" className="text-red-500">
                    {error}
                </p>

            )}

            {alreadyReversed && (

                <p>

                    This transaction has already been reversed.

                    {' '}Reversal #{transaction.reversal_transaction_id}.

                </p>

            )}

            {recoveryRequired && (

                <div className="space-y-3 rounded-lg border border-amber-500 p-3">

                    <p className="text-amber-500">

                        A financial transaction requires verification.

                        Use Verify Transaction in the Income and
                        Expense Operations section above.

                    </p>

                    {originalPayload &&
                     originalPayload.reference === pendingReference && (

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={busy}
                            onClick={() => {

                                if (window.confirm(
                                    'Retry the original reversal with the same reference?',
                                )) {

                                    void send(
                                        originalPayload,
                                        true,
                                    );
                                }
                            }}
                        >
                            Retry Original Reversal
                        </button>

                    )}

                </div>

            )}

            {!expanded && !alreadyReversed && (

                <button
                    type="button"
                    className={reverseButton}
                    disabled={disabled}
                    onClick={openForm}
                >
                    Reverse Transaction
                </button>

            )}

            {expanded && !alreadyReversed && (

                <form
                    onSubmit={submit}
                    className="space-y-4"
                >

                    <fieldset
                        disabled={disabled}
                        className="space-y-4"
                    >

                        <div className="space-y-2">

                            <h4 className="font-bold">

                                Reverse transaction #{transaction.id}

                            </h4>

                            <p>

                                Original operation: {transaction.operation}

                            </p>

                            <p>

                                Category: {transaction.category_name_en}

                            </p>

                            <p>

                                Original journal: {transaction.journal_number}

                            </p>

                            <p className="text-lg font-bold">

                                Amount: {formatMoney(transaction.amount)}

                                {' '}{transaction.currency_code}

                            </p>

                            <p className="text-sm opacity-70">

                                The original record will be preserved.
                                A separate reversing transaction
                                will be recorded.

                            </p>

                        </div>

                        <label className="block space-y-1">

                            <span>Open cash session</span>

                            <select
                                className={inputClass}
                                required
                                value={sessionId}
                                onChange={event =>
                                    setSessionId(
                                        event.target.value,
                                    )
                                }
                            >

                                <option value="">
                                    Select cash session
                                </option>

                                {eligibleSessions.map(session => (

                                    <option
                                        key={session.id}
                                        value={session.id}
                                    >
                                        {session.register_code} - {session.business_date}
                                    </option>

                                ))}

                            </select>

                        </label>

                        {!eligibleSessions.length &&
                         sessions.isSuccess &&
                         accounts.isSuccess && (

                            <p className="text-amber-500">

                                No current open cash session
                                supports this currency.

                            </p>

                        )}

                        {selectedSession &&
                         counts.isSuccess &&
                         !openingCount && (

                            <p className="text-amber-500">

                                Record the opening cash count first.

                            </p>

                        )}

                        {closingCount && (

                            <p className="text-amber-500">

                                A closing cash count has already
                                been recorded.

                            </p>

                        )}

                        {queryFailed && (

                            <p role="alert" className="text-red-500">

                                Required financial information
                                could not be loaded.

                            </p>

                        )}

                        <div className="rounded-lg border border-slate-500/30 p-4">

                            <p className="text-sm opacity-70">

                                Available register cash

                            </p>

                            <p className="mt-2 text-xl font-bold">

                                {balance.data
                                    ? formatMoney(balance.data.balance)
                                    : '-'}

                                {' '}{transaction.currency_code}

                            </p>

                        </div>

                        <label className="block space-y-1">

                            <span>Reversal reason</span>

                            <textarea
                                className={inputClass}
                                required
                                rows={3}
                                maxLength={1000}
                                value={reason}
                                onChange={event =>
                                    setReason(
                                        event.target.value,
                                    )
                                }
                            />

                        </label>

                        <p className="rounded-lg border border-slate-500/30 p-3 text-sm">

                            {cashOut ? 'Cash out' : 'Cash in'}

                            {' '}- A reversing accounting journal
                            will be created automatically.

                        </p>

                        <div className="flex flex-wrap gap-3">

                            <button
                                type="submit"
                                className={reverseButton}
                                disabled={!ready}
                            >
                                {busy
                                    ? 'Reversing...'
                                    : 'Confirm Reversal'}
                            </button>

                            <button
                                type="button"
                                className={secondaryButton}
                                disabled={busy || recoveryRequired}
                                onClick={() =>
                                    setExpanded(false)
                                }
                            >
                                Cancel
                            </button>

                        </div>

                    </fieldset>

                </form>

            )}

        </section>

    );
}

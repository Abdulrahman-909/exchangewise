import {
    useCallback,
    useRef,
    useState,
    useSyncExternalStore,
} from 'react';

import type { FormEvent } from 'react';

import { isAxiosError } from 'axios';

import { useQueryClient } from '@tanstack/react-query';

import { useAuth } from '../../../hooks/useAuth';

import { useCurrencies } from '../../../hooks/useCurrencies';

import {
    expenseKeys,
    useExpensePermissions,
    useExpenseCategories,
    useRecordExpenseTransaction,
} from '../../../hooks/useExpenses';

import {
    treasuryKeys,
    useCashSessions,
    useRegisterAccounts,
    useCashCounts,
    useRegisterAccountBalance,
} from '../../../hooks/useTreasury';

import {
    createTransactionReference,
    validateMovementAmount,
    formatMoney,
} from '../../../lib/treasuryMoney';

import {
    currentKabulBusinessDate,
} from '../../../lib/remittanceDates';

import {
    loadPendingExpenseTransaction,
    savePendingExpenseTransaction,
    clearPendingExpenseTransaction,
    verifyPendingExpenseTransaction,
    subscribePendingExpenseTransaction,
} from '../../../lib/expenseRecovery';

import {
    getApiErrorMessage,
} from '../../../lib/apiErrors';

import type {
    ExpenseCategoryKind,
    ExpenseTransactionCreate,
    ExpenseTransaction,
} from '../../../types/expenses';


const INVALID_STORAGE = 'invalid-recovery-storage';


function moneyUnits(value: string): bigint {

    if (!/^-?[0-9]+([.][0-9]{1,6})?$/.test(value)) {

        throw new Error(
            'Invalid monetary balance.',
        );
    }

    const negative = value.startsWith('-');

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


export default function ExpenseFinancialForm({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const { user } = useAuth();

    const { canManage } =
        useExpensePermissions();

    if (!user || !canManage) {
        return null;
    }

    return (
        <FinancialContent
            key={user.id}
            userId={user.id}
            darkMode={darkMode}
        />
    );
}


function FinancialContent({
    userId,
    darkMode,
}: {
    userId: number;
    darkMode: boolean;
}) {

    const queryClient =
        useQueryClient();

    const [operation, setOperation] =
        useState<ExpenseCategoryKind>('expense');

    const [categoryId, setCategoryId] =
        useState('');

    const [currencyId, setCurrencyId] =
        useState('');

    const [sessionId, setSessionId] =
        useState('');

    const [categoryPage, setCategoryPage] =
        useState(1);

    const [currencyPage, setCurrencyPage] =
        useState(1);

    const [amount, setAmount] =
        useState('');

    const [externalReference, setExternalReference] =
        useState('');

    const [notes, setNotes] =
        useState('');

    const [busy, setBusy] =
        useState(false);

    const [error, setError] =
        useState('');

    const [message, setMessage] =
        useState('');

    const [originalPayload, setOriginalPayload] =
        useState<ExpenseTransactionCreate | null>(null);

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

    const recoveryRequired =
        pendingReference !== null;

    const formDisabled =
        busy || recoveryRequired;

    const businessDate =
        currentKabulBusinessDate();

    const categories = useExpenseCategories({

        kind: operation,

        is_active: true,

        page: categoryPage,

        page_size: 25,
    });

    const currencies = useCurrencies({

        is_active: true,

        page: currencyPage,
    });

    const sessions = useCashSessions({

        status: 'open',

        business_date: businessDate,
    });

    const accounts = useRegisterAccounts({

        currency_id:
            Number(currencyId) || undefined,
    });

    const selectedCategory =
        categories.data?.results.find(
            item =>
                item.id === Number(categoryId) &&
                item.is_active &&
                item.kind === operation,
        );

    const selectedCurrency =
        currencies.data?.results.find(
            item =>
                item.id === Number(currencyId) &&
                item.is_active,
        );

    const eligibleSessions =
        sessions.data?.filter(session =>

            session.status === 'open' &&

            session.business_date === businessDate &&

            accounts.data?.some(account =>

                account.register_id === session.register_id &&

                account.currency_id === Number(currencyId) &&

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

            account.currency_id === Number(currencyId) &&

            account.is_active,
        );

    const counts = useCashCounts(
        {
            session_id:
                selectedSession?.id,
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

    const create =
        useRecordExpenseTransaction();

    const queryFailed =

        categories.isError ||

        currencies.isError ||

        sessions.isError ||

        accounts.isError ||

        counts.isError ||

        balance.isError;

    const ready = Boolean(

        selectedCategory &&

        selectedCurrency &&

        selectedSession &&

        registerAccount &&

        openingCount &&

        !closingCount &&

        balance.data &&

        !queryFailed &&

        !formDisabled
    );

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const primaryButton =
        'rounded-lg bg-blue-600 px-4 py-2 text-white disabled:opacity-40';

    const secondaryButton =
        'rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-40';


    function resetFields() {

        setAmount('');

        setNotes('');

        setExternalReference('');
    }


    async function refreshFinancialData() {

        await Promise.all([

            queryClient.invalidateQueries({

                queryKey: [
                    userId,
                    ...expenseKeys.all,
                ],
            }),

            queryClient.invalidateQueries({

                queryKey: [
                    userId,
                    ...treasuryKeys.all,
                ],
            }),

            queryClient.invalidateQueries({

                queryKey: [
                    userId,
                    'accounting',
                ],
            }),
        ]);
    }


    function completeTransaction(
        transaction: ExpenseTransaction,
        reference: string,
    ) {

        if (

            transaction.reference.toLowerCase()
                !== reference.toLowerCase() ||

            transaction.created_by_id !== userId

        ) {

            throw new Error(
                'Transaction response requires verification.',
            );
        }

        clearPendingExpenseTransaction(
            userId,
            reference,
        );

        setOriginalPayload(null);

        resetFields();

        setError('');

        setMessage(

            `Transaction #${transaction.id} recorded successfully. ` +

            `Journal: ${transaction.journal_number}`,
        );
    }


    async function send(
        payload: ExpenseTransactionCreate,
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
                loadPendingExpenseTransaction(userId);

            if (

                (!retry && existing !== null) ||

                (retry && existing !== payload.reference)

            ) {

                throw new Error(
                    'Another transaction requires verification.',
                );
            }

            savePendingExpenseTransaction(
                userId,
                payload.reference,
            );

            saved = true;

            setOriginalPayload(payload);

            const result =
                await create.mutateAsync(payload);

            completeTransaction(
                result,
                payload.reference,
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
                        'Recovery data could not be cleared. Verify the transaction.',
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

        if (!ready || lock.current) {
            return;
        }

        setError('');

        setMessage('');

        if (

            !selectedCategory ||

            !selectedCurrency ||

            !selectedSession ||

            !registerAccount ||

            !balance.data

        ) {
            return;
        }

        try {

            if (

                selectedSession.business_date
                    !== currentKabulBusinessDate()

            ) {

                throw new Error(
                    'Select a current business-date cash session.',
                );
            }

            const validatedAmount =
                validateMovementAmount(

                    amount,

                    selectedCurrency.decimal_places,
                );

            if (

                operation === 'expense' &&

                moneyUnits(validatedAmount) >
                    moneyUnits(balance.data.balance)

            ) {

                throw new Error(
                    'Insufficient available register cash.',
                );
            }

            const confirmed = window.confirm(

                `Record ${operation} of ${validatedAmount} ` +

                `${selectedCurrency.code} using ` +

                `${selectedSession.register_code}?`,
            );

            if (!confirmed) {
                return;
            }

            const payload: ExpenseTransactionCreate = {

                reference:
                    createTransactionReference(),

                category_id:
                    selectedCategory.id,

                currency_id:
                    selectedCurrency.id,

                operation,

                amount:
                    validatedAmount,

                session_id:
                    selectedSession.id,

                external_reference:
                    externalReference.trim(),

                notes:
                    notes.trim(),
            };

            await send(
                payload,
                false,
            );

        } catch (err) {

            setError(
                getApiErrorMessage(err),
            );
        }
    }


    async function verify() {

        if (

            lock.current ||

            !pendingReference ||

            pendingReference === INVALID_STORAGE

        ) {
            return;
        }

        lock.current = true;

        setBusy(true);

        setError('');

        setMessage('');

        try {

            const result =
                await verifyPendingExpenseTransaction(

                    userId,

                    pendingReference,
                );

            if (

                result.state === 'reference-found' &&

                result.transaction

            ) {

                completeTransaction(

                    result.transaction,

                    pendingReference,
                );

                await refreshFinancialData();

            } else {

                setError(
                    'The transaction is not yet verified. ' +
                    'Do not create a new transaction with a different reference.',
                );
            }

        } catch (err) {

            setError(
                getApiErrorMessage(err),
            );

        } finally {

            lock.current = false;

            setBusy(false);
        }
    }


    return (
        <div className="space-y-5">

            <h2 className="text-xl font-bold">
                Income and Expense Operations
            </h2>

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

            {recoveryRequired && (

                <div className="space-y-3 rounded-xl border border-amber-500 p-4">

                    <h3 className="font-bold text-amber-500">
                        Transaction verification required
                    </h3>

                    {pendingReference === INVALID_STORAGE ? (

                        <p>
                            Recovery storage is invalid or unavailable.
                            Contact an administrator before recording
                            further transactions.
                        </p>

                    ) : (

                        <>

                            <p className="break-all text-sm">
                                Reference: {pendingReference}
                            </p>

                            <p>
                                New financial operations are locked
                                until this transaction is verified.
                            </p>

                            <div className="flex flex-wrap gap-3">

                                <button
                                    type="button"
                                    disabled={busy}
                                    className={secondaryButton}
                                    onClick={() => {
                                        void verify();
                                    }}
                                >
                                    Verify Transaction
                                </button>

                                {originalPayload?.reference === pendingReference && (

                                    <button
                                        type="button"
                                        disabled={busy}
                                        className={secondaryButton}
                                        onClick={() => {

                                            if (window.confirm(
                                                'Retry the original transaction with the same reference?',
                                            )) {

                                                void send(
                                                    originalPayload,
                                                    true,
                                                );
                                            }
                                        }}
                                    >
                                        Retry Original Transaction
                                    </button>

                                )}

                            </div>

                        </>

                    )}

                </div>

            )}

            <form
                onSubmit={submit}
                className="space-y-5"
            >

                <fieldset
                    disabled={formDisabled}
                    className="space-y-5"
                >

                    <div className="grid gap-4 md:grid-cols-2">

                        <label className="space-y-1">

                            <span>Operation</span>

                            <select
                                className={inputClass}
                                value={operation}
                                onChange={event => {

                                    setOperation(
                                        event.target.value as ExpenseCategoryKind,
                                    );

                                    setCategoryId('');

                                    setCategoryPage(1);
                                }}
                            >
                                <option value="expense">
                                    Record Expense
                                </option>

                                <option value="income">
                                    Record Income
                                </option>

                            </select>

                        </label>

                        <div className="space-y-2">

                            <label className="block space-y-1">

                                <span>Category</span>

                                <select
                                    className={inputClass}
                                    required
                                    value={categoryId}
                                    onChange={event =>
                                        setCategoryId(event.target.value)
                                    }
                                >
                                    <option value="">
                                        Select category
                                    </option>

                                    {categories.data?.results.map(category => (

                                        <option
                                            key={category.id}
                                            value={category.id}
                                        >
                                            {category.code} - {category.name_en}
                                        </option>

                                    ))}

                                </select>

                            </label>

                            <div className="flex flex-wrap items-center gap-2 text-sm">

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    disabled={!categories.data?.has_previous || categories.isFetching}
                                    onClick={() => {

                                        setCategoryId('');

                                        setCategoryPage(value => value - 1);
                                    }}
                                >
                                    Previous
                                </button>

                                <span>Page {categoryPage}</span>

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    disabled={!categories.data?.has_next || categories.isFetching}
                                    onClick={() => {

                                        setCategoryId('');

                                        setCategoryPage(value => value + 1);
                                    }}
                                >
                                    Next
                                </button>

                            </div>

                        </div>

                        <div className="space-y-2">

                            <label className="block space-y-1">

                                <span>Currency</span>

                                <select
                                    className={inputClass}
                                    required
                                    value={currencyId}
                                    onChange={event => {

                                        setCurrencyId(
                                            event.target.value,
                                        );

                                        setSessionId('');

                                        setAmount('');
                                    }}
                                >

                                    <option value="">
                                        Select currency
                                    </option>

                                    {currencies.data?.results.map(currency => (

                                        <option
                                            key={currency.id}
                                            value={currency.id}
                                        >
                                            {currency.code} - {currency.name_en}
                                        </option>

                                    ))}

                                </select>

                            </label>

                            <div className="flex flex-wrap items-center gap-2 text-sm">

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    disabled={!currencies.data?.previous || currencies.isFetching}
                                    onClick={() => {

                                        setCurrencyId('');

                                        setSessionId('');

                                        setCurrencyPage(value => value - 1);
                                    }}
                                >
                                    Previous
                                </button>

                                <span>Page {currencyPage}</span>

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    disabled={!currencies.data?.next || currencies.isFetching}
                                    onClick={() => {

                                        setCurrencyId('');

                                        setSessionId('');

                                        setCurrencyPage(value => value + 1);
                                    }}
                                >
                                    Next
                                </button>

                            </div>

                        </div>

                        <label className="space-y-1">

                            <span>Open cash session</span>

                            <select
                                className={inputClass}
                                required
                                value={sessionId}
                                disabled={!selectedCurrency}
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

                    </div>

                    <div className="rounded-xl border border-slate-500/30 p-4">

                        <p className="text-sm opacity-70">
                            Available register cash
                        </p>

                        <p className="mt-2 text-xl font-bold">

                            {balance.data
                                ? formatMoney(balance.data.balance)
                                : '-'}{' '}

                            {selectedCurrency?.code}

                        </p>

                    </div>

                    {selectedCurrency && !eligibleSessions.length && (

                        <p className="text-amber-500">
                            No current business-date open cash session
                            supports this currency.
                        </p>

                    )}

                    {selectedSession && counts.isSuccess && !openingCount && (

                        <p className="text-amber-500">
                            Record the opening cash count first.
                        </p>

                    )}

                    {closingCount && (

                        <p className="text-amber-500">
                            A closing cash count has already been recorded.
                            Financial operations are not available.
                        </p>

                    )}

                    {queryFailed && (

                        <p role="alert" className="text-red-500">
                            Required financial information could not be loaded.
                            Refresh before proceeding.
                        </p>

                    )}

                    <div className="grid gap-4 md:grid-cols-2">

                        <label className="space-y-1">

                            <span>
                                Amount ({selectedCurrency?.code ?? 'currency'})
                            </span>

                            <input
                                className={inputClass}
                                inputMode="decimal"
                                required
                                maxLength={32}
                                value={amount}
                                onChange={event =>
                                    setAmount(event.target.value)
                                }
                            />

                        </label>

                        <label className="space-y-1">

                            <span>External reference</span>

                            <input
                                className={inputClass}
                                maxLength={100}
                                value={externalReference}
                                onChange={event =>
                                    setExternalReference(
                                        event.target.value,
                                    )
                                }
                            />

                        </label>

                    </div>

                    <label className="block space-y-1">

                        <span>Notes</span>

                        <textarea
                            className={inputClass}
                            rows={3}
                            maxLength={1000}
                            value={notes}
                            onChange={event =>
                                setNotes(event.target.value)
                            }
                        />

                    </label>

                    <p className="rounded-lg border border-slate-500/30 p-3 text-sm">

                        {operation === 'income'
                            ? 'Cash in - Other income will be credited.'
                            : 'Cash out - Operating expenses will be debited.'}

                        {' '}A corresponding accounting journal
                        will be created automatically.

                    </p>

                    <button
                        type="submit"
                        className={primaryButton}
                        disabled={!ready || !amount.trim()}
                    >
                        {busy
                            ? 'Recording...'
                            : operation === 'income'
                                ? 'Record Income'
                                : 'Record Expense'}
                    </button>

                </fieldset>

            </form>

        </div>
    );
}

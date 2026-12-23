import { useState, useRef, useEffect } from 'react';
import type { FormEvent } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import axios from 'axios';

import { useAuth } from '../../../hooks/useAuth';

import {
    useCustomerAccount,
    useCustomerBalance,
    useCustomerPermissions,
    useCustomerTransactions,
    useRecordCustomerTransaction,
    useReverseCustomerTransaction,
    useCustomerTransaction,
} from '../../../hooks/useCustomers';

import {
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
    loadPendingCustomerTransaction,
    savePendingCustomerTransaction,
    clearPendingCustomerTransaction,
    verifyPendingCustomerTransaction,
    subscribePendingCustomerTransaction,
} from '../../../lib/customerRecovery';

import { currentKabulBusinessDate } from '../../../lib/remittanceDates';
import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    CustomerCreateOperation,
    CustomerTransactionCreate,
    CustomerTransactionReverse,
} from '../../../types/customers';


import CustomerTransactionHistory from './CustomerTransactionHistory';


type FinancialRequest =
    | CustomerTransactionCreate
    | {
        id: number;
        data: CustomerTransactionReverse;
    };


function requestReference(request: FinancialRequest): string {

    return 'data' in request
        ? request.data.reference
        : request.reference;
}


interface Props {
    accountId: number;
    customerActive: boolean;
    darkMode: boolean;
}


const operations: {
    value: CustomerCreateOperation;
    label: string;
}[] = [
    { value: 'deposit', label: 'Customer deposit' },
    { value: 'withdrawal', label: 'Deposit withdrawal' },
    { value: 'loan', label: 'Issue loan' },
    { value: 'repayment', label: 'Loan repayment' },
];


function readRecovery(userId: number) {

    try {

        return {
            pending: loadPendingCustomerTransaction(userId),
            error: '',
        };

    } catch (error) {

        return {
            pending: null,
            error: getApiErrorMessage(error),
        };
    }
}


function moneyUnits(value: string): bigint {

    if (!/^-?\d+(\.\d{1,6})?$/.test(value)) {

        throw new Error('Invalid monetary balance.');
    }

    const negative = value.startsWith('-');

    const [whole, fraction = ''] =
        value.replace(/^-/, '').split('.');

    const units =
        BigInt(whole) * 1000000n +
        BigInt(fraction.padEnd(6, '0'));

    return negative ? -units : units;
}


export default function CustomerFinancialForm(props: Props) {

    const { user } = useAuth();

    const { canView } = useCustomerPermissions();

    if (!user || !canView) return null;

    return (
        <FinancialForm
            key={`${user.id}:${props.accountId}`}
            {...props}
            userId={user.id}
        />
    );
}


function FinancialForm({
    accountId,
    customerActive,
    darkMode,
    userId,
}: Props & { userId: number }) {

    const queryClient = useQueryClient();

    const { canManage } = useCustomerPermissions();

    const [operation, setOperation] =
        useState<CustomerCreateOperation>('deposit');

    const [amount, setAmount] = useState('');

    const [sessionId, setSessionId] = useState(0);

    const [loanId, setLoanId] = useState(0);

    const [loanPage, setLoanPage] = useState(1);

    const [reversalId, setReversalId] = useState(0);

    const [notes, setNotes] = useState('');

    const [busy, setBusy] = useState(false);

    const [error, setError] = useState('');

    const [message, setMessage] = useState('');

    const [recovery, setRecovery] = useState(
        () => readRecovery(userId),
    );

    const [retryRequest, setRetryRequest] =
        useState<FinancialRequest | null>(null);

    const submissionLock = useRef(false);

    useEffect(() => {

        return subscribePendingCustomerTransaction(
            userId,
            () => {

                const next = readRecovery(userId);

                setRecovery(next);

                if (!next.pending) {

                    setRetryRequest(null);
                }
            },
        );

    }, [userId]);


    const accountQuery = useCustomerAccount(accountId);

    const account = accountQuery.data;

    const balanceQuery = useCustomerBalance(accountId);

    const sessionsQuery = useCashSessions({

        status: 'open',

        business_date: currentKabulBusinessDate(),
    });

    const accountsQuery = useRegisterAccounts({

        currency_id: account?.currency_id,
    });

    const countsQuery = useCashCounts(

        { session_id: sessionId },

        sessionId > 0,
    );

    const loansQuery = useCustomerTransactions({

        customer_account_id: accountId,

        operation: 'loan',

        outstanding_only: true,

        page: loanPage,

        page_size: 25,

    }, operation === 'repayment');

    const create = useRecordCustomerTransaction();

    const reverse = useReverseCustomerTransaction();

    const originalQuery = useCustomerTransaction(reversalId);

    const original = originalQuery.data;

    const reversing = reversalId > 0;

    const reversible = Boolean(
        originalQuery.isSuccess &&
        original &&
        original.customer_account_id === accountId &&
        original.operation !== 'reversal' &&
        !original.reversal_transaction_id
    );

    const mappings = (accountsQuery.data ?? []).filter(
        mapping =>
            mapping.is_active &&
            mapping.currency_id === account?.currency_id,
    );

    const sessions = (sessionsQuery.data ?? []).filter(
        session =>
            session.status === 'open' &&
            session.business_date === currentKabulBusinessDate() &&
            mappings.some(mapping =>
                mapping.register_id === session.register_id,
            ),
    );

    const session = sessions.find(
        item => item.id === sessionId,
    );

    const mapping = mappings.find(
        item => item.register_id === session?.register_id,
    );

    const cashBalance = useRegisterAccountBalance(
        mapping?.id ?? 0,
    );

    const counts = countsQuery.data ?? [];

    const openingRecorded = counts.some(
        count =>
            count.register_account_id === mapping?.id &&
            count.count_type === 'opening',
    );

    const closingRecorded = counts.some(
        count =>
            count.register_account_id === mapping?.id &&
            count.count_type === 'closing',
    );

    const selectedLoan = loansQuery.data?.results.find(
        loan => loan.id === loanId,
    );

    const cashOut = reversing
        ? original?.cash_operation === 'cash_in'
        : operation === 'withdrawal' || operation === 'loan';

    const cashReady = Boolean(
        session &&
        mapping &&
        sessionsQuery.isSuccess &&
        accountsQuery.isSuccess &&
        countsQuery.isSuccess &&
        cashBalance.isSuccess &&
        openingRecorded &&
        !closingRecorded
    );

    const locked =
        busy ||
        Boolean(recovery.pending) ||
        Boolean(recovery.error);

    const ready = Boolean(
        canManage &&
        customerActive &&
        accountQuery.isSuccess &&
        account?.is_active &&
        balanceQuery.isSuccess &&
        cashReady &&
        (
            reversing
                ? reversible
                : operation !== 'repayment' ||
                    (loansQuery.isSuccess && selectedLoan)
        )
    );

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const primaryButton =
        'rounded-lg bg-primary px-4 py-3 text-white disabled:opacity-40';

    const secondaryButton =
        'rounded-lg border px-4 py-2 disabled:opacity-40';


    async function refreshFinancialData() {

        await Promise.all([

            queryClient.invalidateQueries({
                queryKey: [userId, 'customers'],
            }),

            queryClient.invalidateQueries({
                queryKey: [userId, 'treasury'],
            }),

            queryClient.invalidateQueries({
                queryKey: [userId, 'accounting'],
            }),

        ]);
    }


    async function execute(
        request: FinancialRequest,
        retry = false,
    ) {

        if (!canManage || submissionLock.current) return;

        const reference = requestReference(request);

        submissionLock.current = true;

        setBusy(true);
        setError('');
        setMessage('');

        try {

            if (retry) {

                if (
                    loadPendingCustomerTransaction(userId) !==
                    reference.toLowerCase()
                ) {

                    throw new Error(
                        'Recovery reference has changed.',
                    );
                }

            } else {

                if (loadPendingCustomerTransaction(userId)) {

                    throw new Error(
                        'Verify the previous transaction first.',
                    );
                }

                savePendingCustomerTransaction(
                    userId,
                    reference,
                );
            }

            setRetryRequest(request);

        } catch (error) {

            setError(getApiErrorMessage(error));
            setRecovery(readRecovery(userId));

            submissionLock.current = false;
            setBusy(false);

            return;
        }

        try {

            const result = 'data' in request
                ? await reverse.mutateAsync(request)
                : await create.mutateAsync(request);

            if (
                result.reference.toLowerCase() !==
                    reference.toLowerCase() ||
                result.customer_account_id !== accountId ||
                result.created_by_id !== userId ||
                (
                    'data' in request
                        ? result.operation !== 'reversal' ||
                            result.reversal_of_id !== request.id
                        : result.operation !== request.operation
                )
            ) {

                throw new Error(
                    'Unexpected transaction response. Verify before retrying.',
                );
            }

            clearPendingCustomerTransaction(
                userId,
                reference,
            );

            setRetryRequest(null);
            setAmount('');
            setNotes('');
            setLoanId(0);
            setReversalId(0);

            setMessage(
                `Transaction #${result.id} recorded successfully. ` +
                `Journal: ${result.journal_number}`,
            );

        } catch (error) {

            setError(getApiErrorMessage(error));

            const status = axios.isAxiosError(error)
                ? error.response?.status
                : undefined;

            if (
                !retry &&
                status !== undefined &&
                [400, 401, 403, 404, 422].includes(status)
            ) {

                try {

                    clearPendingCustomerTransaction(
                        userId,
                        reference,
                    );

                    setRetryRequest(null);

                } catch (storageError) {

                    setError(
                        getApiErrorMessage(storageError),
                    );
                }
            }

        } finally {

            setRecovery(readRecovery(userId));

            submissionLock.current = false;

            setBusy(false);
        }
    }


    async function verify() {

        if (!recovery.pending || submissionLock.current) {
            return;
        }

        submissionLock.current = true;

        setBusy(true);
        setError('');
        setMessage('');

        try {

            const result =
                await verifyPendingCustomerTransaction(
                    userId,
                    recovery.pending,
                );

            if (!result) {

                setError(
                    'No matching transaction has been found. ' +
                    'The operation remains unresolved.',
                );

                return;
            }

            clearPendingCustomerTransaction(
                userId,
                recovery.pending,
            );

            setRetryRequest(null);
            setAmount('');
            setNotes('');
            setLoanId(0);
            setReversalId(0);

            setMessage(
                `Transaction #${result.id} verified. ` +
                `Journal: ${result.journal_number}`,
            );

            await refreshFinancialData();

        } catch (error) {

            setError(getApiErrorMessage(error));

        } finally {

            setRecovery(readRecovery(userId));

            submissionLock.current = false;

            setBusy(false);
        }
    }


    async function submit(event: FormEvent) {

        event.preventDefault();

        if (
            locked ||
            submissionLock.current ||
            !ready ||
            !account ||
            !mapping ||
            !session
        ) return;

        setError('');
        setMessage('');

        try {

            if (
                session.business_date !==
                currentKabulBusinessDate()
            ) {

                throw new Error(
                    'Select a current business-date cash session.',
                );
            }

            if (reversing && (!original || !reversible)) {

                throw new Error(
                    'This transaction is not eligible for reversal.',
                );
            }

            if (reversing && !notes.trim()) {

                throw new Error(
                    'Enter a reason for reversing the transaction.',
                );
            }

            const normalizedAmount =
                reversing && original
                    ? original.amount
                    : validateMovementAmount(
                        amount,
                        account.decimal_places,
                    );

            const units = moneyUnits(normalizedAmount);

            if (
                cashOut &&
                units > moneyUnits(
                    cashBalance.data?.balance ?? '0',
                )
            ) {

                throw new Error(
                    'Insufficient cash in the selected register.',
                );
            }

            if (
                (
                    (!reversing && operation === 'withdrawal') ||
                    (reversing && original?.operation === 'deposit')
                ) &&
                units > moneyUnits(
                    balanceQuery.data?.payable ?? '0',
                )
            ) {

                throw new Error(
                    'Withdrawal exceeds the customer deposit balance.',
                );
            }

            if (
                !reversing &&
                operation === 'repayment' &&
                (
                    !selectedLoan ||
                    units > moneyUnits(
                        selectedLoan.outstanding_amount ?? '0',
                    )
                )
            ) {

                throw new Error(
                    'Repayment exceeds the outstanding loan amount.',
                );
            }

            const label = reversing
                ? `Reverse transaction #${reversalId}`
                : operations.find(
                    item => item.value === operation,
                )?.label;

            if (!window.confirm(
                `${label}: ${normalizedAmount} ${account.currency}\n` +
                `Customer: ${account.customer_name}\n` +
                `Cash register: ${session.register_code}\n\n` +
                'Confirm this financial transaction?'
            )) return;

            if (reversing && original) {

                await execute({

                    id: original.id,

                    data: {
                        reference: createTransactionReference(),
                        session_id: sessionId,
                        reason: notes.trim(),
                    },
                });

                return;
            }

            const request: CustomerTransactionCreate = {

                reference: createTransactionReference(),

                customer_account_id: accountId,

                operation,

                amount: normalizedAmount,

                session_id: sessionId,

                loan_id:
                    operation === 'repayment'
                        ? loanId
                        : null,

                notes: notes.trim(),
            };

            await execute(request);

        } catch (error) {

            setError(getApiErrorMessage(error));
        }
    }


    return (

        <>

        {canManage && (

        <section
            id={`customer-financial-${accountId}`}
            className="space-y-5 rounded-xl border border-slate-500/30 p-5"
        >

            <h3 className="text-xl font-bold">
                Customer Financial Operations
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

            {recovery.error && (
                <p role="alert" className="text-red-500">
                    Recovery storage error: {recovery.error}
                    {' '}Financial operations are locked.
                </p>
            )}

            {recovery.pending && (

                <div className="space-y-3 rounded-lg border border-amber-500 p-4">

                    <h4 className="font-bold">
                        Transaction verification required
                    </h4>

                    <p className="break-all text-sm">
                        Reference: {recovery.pending}
                    </p>

                    <p className="text-sm">
                        Verify the previous transaction before recording another.
                    </p>

                    <div className="flex flex-wrap gap-3">

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={busy}
                            onClick={() => void verify()}
                        >
                            Verify transaction
                        </button>

                        {retryRequest &&
                            requestReference(retryRequest) === recovery.pending && (

                            <button
                                type="button"
                                className={secondaryButton}
                                disabled={busy}
                                onClick={() => {
                                    if (retryRequest && window.confirm(
                                        'Retry the same transaction reference and original amount?'
                                    )) {
                                        void execute(retryRequest, true);
                                    }
                                }}
                            >
                                Retry original request
                            </button>
                        )}

                    </div>

                </div>
            )}

            {accountQuery.isPending && (
                <p>Loading customer account...</p>
            )}

            {accountQuery.isError && (
                <p className="text-red-500">
                    {getApiErrorMessage(accountQuery.error)}
                </p>
            )}

            {account && (

                <form onSubmit={submit} className="space-y-4">

                    {(!customerActive || !account.is_active) && (
                        <p className="text-amber-500">
                            This customer account is inactive.
                        </p>
                    )}

                    <fieldset
                        disabled={locked || !account.is_active || !customerActive}
                        className="space-y-4"
                    >

                        {reversing && (

                            <div className="space-y-3 rounded-lg border border-amber-500 p-4">

                                <h4 className="font-bold">
                                    Reverse transaction #{reversalId}
                                </h4>

                                {originalQuery.isPending && (
                                    <p>Loading original transaction...</p>
                                )}

                                {originalQuery.isError && (
                                    <p role="alert" className="text-red-500">
                                        {getApiErrorMessage(originalQuery.error)}
                                    </p>
                                )}

                                {original && (

                                    <>

                                        <p>Original operation: {original.operation}</p>

                                        <p>
                                            Amount: {formatMoney(original.amount)}
                                            {' '}{original.currency_code}
                                        </p>

                                        <p>Original journal: {original.journal_number}</p>

                                        <p className="text-sm opacity-70">
                                            The original record will be preserved.
                                            A separate reversing transaction will be recorded.
                                        </p>

                                        {!reversible && (
                                            <p role="alert" className="text-red-500">
                                                This transaction cannot be reversed.
                                            </p>
                                        )}

                                    </>

                                )}

                                <button
                                    type="button"
                                    className={secondaryButton}
                                    onClick={() => {
                                        setReversalId(0);
                                        setNotes('');
                                        setError('');
                                        setAmount('');
                                    }}
                                >
                                    Cancel reversal
                                </button>

                            </div>

                        )}

                        <div className="grid gap-4 md:grid-cols-2">

                            {!reversing && (

                            <label className="space-y-1">

                                <span>Operation</span>

                                <select
                                    className={inputClass}
                                    value={operation}
                                    onChange={event => {
                                        setOperation(
                                            event.target.value as CustomerCreateOperation,
                                        );
                                        setLoanId(0);
                                        setLoanPage(1);
                                        setAmount('');
                                    }}
                                >

                                    {operations.map(item => (
                                        <option key={item.value} value={item.value}>
                                            {item.label}
                                        </option>
                                    ))}

                                </select>

                            </label>

                            )}

                            <label className="space-y-1">

                                <span>Open cash session</span>

                                <select
                                    className={inputClass}
                                    value={sessionId || ''}
                                    required
                                    onChange={event =>
                                        setSessionId(Number(event.target.value))
                                    }
                                >

                                    <option value="">Select cash session</option>

                                    {sessions.map(item => (
                                        <option key={item.id} value={item.id}>
                                            {item.register_code} - {item.business_date}
                                        </option>
                                    ))}

                                </select>

                            </label>

                        </div>

                        {!reversing && operation === 'repayment' && (

                            <div className="space-y-2">

                                <label className="space-y-1">

                                    <span>Outstanding loan</span>

                                    <select
                                        className={inputClass}
                                        value={loanId || ''}
                                        required
                                        onChange={event =>
                                            setLoanId(Number(event.target.value))
                                        }
                                    >

                                        <option value="">Select loan</option>

                                        {loansQuery.data?.results.map(loan => (

                                            <option key={loan.id} value={loan.id}>

                                                #{loan.id} - {loan.business_date}
                                                {' - Outstanding: '}
                                                {formatMoney(loan.outstanding_amount ?? '0')}
                                                {' '}{account.currency}

                                            </option>
                                        ))}

                                    </select>

                                </label>

                                {loansQuery.isSuccess &&
                                    !loansQuery.data.results.length && (
                                        <p>No outstanding loans found.</p>
                                )}

                                <div className="flex items-center gap-3">

                                    <button
                                        type="button"
                                        className={secondaryButton}
                                        disabled={!loansQuery.data?.has_previous}
                                        onClick={() => {
                                            setLoanId(0);
                                            setLoanPage(page => page - 1);
                                        }}
                                    >
                                        Previous loans
                                    </button>

                                    <span>Page {loanPage}</span>

                                    <button
                                        type="button"
                                        className={secondaryButton}
                                        disabled={!loansQuery.data?.has_next}
                                        onClick={() => {
                                            setLoanId(0);
                                            setLoanPage(page => page + 1);
                                        }}
                                    >
                                        Next loans
                                    </button>

                                </div>

                            </div>
                        )}

                        <div className="grid gap-4 md:grid-cols-3">

                            <div className="rounded-lg border p-4">

                                <p className="text-sm opacity-70">
                                    Customer deposits
                                </p>

                                <p className="font-bold">

                                    {balanceQuery.data
                                        ? formatMoney(balanceQuery.data.payable)
                                        : '-'} {account.currency}

                                </p>

                            </div>

                            <div className="rounded-lg border p-4">

                                <p className="text-sm opacity-70">
                                    Customer receivables
                                </p>

                                <p className="font-bold">

                                    {balanceQuery.data
                                        ? formatMoney(balanceQuery.data.receivable)
                                        : '-'} {account.currency}

                                </p>

                            </div>

                            <div className="rounded-lg border p-4">

                                <p className="text-sm opacity-70">
                                    Available register cash
                                </p>

                                <p className="font-bold">

                                    {cashBalance.data
                                        ? formatMoney(cashBalance.data.balance)
                                        : '-'} {account.currency}

                                </p>

                            </div>

                        </div>

                        {sessionId > 0 && !cashReady && (

                            <p className="text-amber-500">

                                Select a valid session with an opening
                                cash count and no closing count.

                            </p>
                        )}

                        {sessionsQuery.isSuccess &&
                            accountsQuery.isSuccess &&
                            !sessions.length && (

                            <p className="text-amber-500">

                                No current open cash session supports
                                this currency.

                            </p>
                        )}

                        {[
                            balanceQuery,
                            sessionsQuery,
                            accountsQuery,
                            countsQuery,
                            cashBalance,
                            loansQuery,
                        ].map((query, index) =>
                            query.isError ? (
                                <p key={index} role="alert" className="text-red-500">
                                    {getApiErrorMessage(query.error)}
                                </p>
                            ) : null
                        )}

                        <label className="block space-y-1">

                            <span>Amount ({account.currency})</span>

                            <input
                                className={inputClass}
                                inputMode="decimal"
                                value={reversing ? original?.amount ?? '' : amount}
                                maxLength={26}
                                disabled={reversing}
                                required={!reversing}
                                placeholder="0.00"
                                onChange={event => setAmount(event.target.value)}
                            />

                        </label>

                        <label className="block space-y-1">

                            <span>{reversing ? 'Reversal reason' : 'Notes'}</span>

                            <textarea
                                className={inputClass}
                                value={notes}
                                required={reversing}
                                maxLength={1000}
                                rows={3}
                                onChange={event => setNotes(event.target.value)}
                            />

                        </label>

                        <p className="text-sm opacity-70">

                            {cashOut ? 'Cash out' : 'Cash in'}
                            {' - '}
                            A corresponding accounting journal
                            will be created automatically.

                        </p>

                        <button
                            type="submit"
                            className={primaryButton}
                            disabled={
                                !ready ||
                                locked ||
                                (reversing
                                    ? !notes.trim()
                                    : !amount.trim())
                            }
                        >

                            {busy
                                ? 'Processing...'
                                : reversing
                                    ? 'Reverse transaction'
                                    : 'Record transaction'}

                        </button>

                    </fieldset>

                </form>
            )}

        </section>

        )}

        <CustomerTransactionHistory
            accountId={accountId}
            darkMode={darkMode}
            locked={locked || !customerActive || !account?.is_active}
            onReverse={id => {

                if (locked || !canManage) return;

                setReversalId(id);
                setOperation('deposit');
                setAmount('');
                setNotes('');
                setLoanId(0);
                setSessionId(0);
                setError('');
                setMessage('');

                document.getElementById(
                    `customer-financial-${accountId}`,
                )?.scrollIntoView?.({
                    behavior: 'smooth',
                    block: 'start',
                });
            }}
        />

        </>
    );
}

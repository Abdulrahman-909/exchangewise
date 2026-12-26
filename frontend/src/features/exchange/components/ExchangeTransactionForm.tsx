import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';

import { useRef, useState } from 'react';

import { useAuth } from '../../../hooks/useAuth';

import { useCurrentRates } from '../../../hooks/useCurrencies';

import {
    useCashSessions,
    useRegisterAccounts,
    useCashCounts,
    useRegisterAccountBalance,
} from '../../../hooks/useTreasury';

import {
    useExchangePermissions,
    useExchangePreview,
    useCreateExchangeTransaction,
} from '../../../hooks/useExchange';

import {
    createTransactionReference,
    formatMoney,
} from '../../../lib/treasuryMoney';

import {
    loadPendingExchange,
    savePendingExchange,
    clearPendingExchange,
} from '../../../lib/exchangeRecovery';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    ExchangeCreate,
    ExchangePreview,
    ExchangeTransaction,
    ExchangeTransactionType,
} from '../../../types/exchange';


interface Props {
    darkMode: boolean;
}


function readRecovery(userId: number) {

    try {
        return {
            pending: loadPendingExchange(userId),
            error: '',
        };
    } catch {
        return {
            pending: null,
            error: 'Exchange recovery is unavailable. Contact the administrator.',
        };
    }
}


export default function ExchangeTransactionForm({
    darkMode,
}: Props) {

    const { user } = useAuth();

    const { canExecute } = useExchangePermissions();

    if (!user || !canExecute) {
        return null;
    }

    return (
        <ExchangeForm
            key={user.id}
            userId={user.id}
            darkMode={darkMode}
        />
    );
}


function ExchangeForm({
    userId,
    darkMode,
}: Props & { userId: number }) {

    const { t, direction, date, status, errorText } = useExchangeLocalization();

    const [initialRecovery] = useState(
        () => readRecovery(userId),
    );

    const [pending, setPending] =
        useState<ExchangeCreate | null>(
            initialRecovery.pending,
        );

    const [recoveryError, setRecoveryError] =
        useState(initialRecovery.error);

    const [transactionType, setTransactionType] =
        useState<ExchangeTransactionType>('buy');

    const [sessionId, setSessionId] = useState(0);
    const [rateId, setRateId] = useState(0);
    const [amount, setAmount] = useState('');
    const [notes, setNotes] = useState('');

    const [preview, setPreview] =
        useState<ExchangePreview | null>(null);

    const [result, setResult] =
        useState<ExchangeTransaction | null>(null);

    const [error, setError] = useState('');

    const [busy, setBusy] = useState(false);

    const submissionLock = useRef(false);

    const { canExecute } = useExchangePermissions();

    const sessionsQuery = useCashSessions({
        status: 'open',
    });

    const accountsQuery = useRegisterAccounts();

    const ratesQuery = useCurrentRates();

    const countsQuery = useCashCounts(
        { session_id: sessionId },
        sessionId > 0,
    );

    const previewMutation = useExchangePreview();

    const createMutation =
        useCreateExchangeTransaction();

    const sessions = sessionsQuery.data ?? [];

    const session = sessions.find(
        item => item.id === sessionId,
    );

    const counts = countsQuery.data ?? [];

    const eligibleAccounts =
        (accountsQuery.data ?? []).filter(account =>

            account.is_active &&
            account.register_id === session?.register_id &&

            counts.some(count =>
                count.register_account_id === account.id &&
                count.count_type === 'opening'
            ) &&

            !counts.some(count =>
                count.register_account_id === account.id &&
                count.count_type === 'closing'
            )
        );

    const rates = (
        ratesQuery.data?.results ?? []
    ).filter(rate =>

        eligibleAccounts.some(
            account =>
                account.currency_id === rate.base_currency,
        ) &&

        eligibleAccounts.some(
            account =>
                account.currency_id === rate.quote_currency,
        )
    );

    const rate = rates.find(
        item => item.id === rateId,
    );

    const baseAccount = eligibleAccounts.find(
        account =>
            account.currency_id === rate?.base_currency,
    );

    const quoteAccount = eligibleAccounts.find(
        account =>
            account.currency_id === rate?.quote_currency,
    );

    const outgoingAccount =
        transactionType === 'buy'
            ? quoteAccount
            : baseAccount;

    const balanceQuery = useRegisterAccountBalance(
        outgoingAccount?.id ?? 0,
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

    const dataReady =
        sessionsQuery.isSuccess &&
        accountsQuery.isSuccess &&
        ratesQuery.isSuccess &&
        countsQuery.isSuccess &&
        !sessionsQuery.isError &&
        !accountsQuery.isError &&
        !ratesQuery.isError &&
        !countsQuery.isError;

    function resetPreview() {
        setPreview(null);
        setResult(null);
        setError('');
    }

    function normalizedAmount(): string {

        const raw = amount.trim();

        if (!/^\d+(\.\d+)?$/.test(raw)) {
            throw new Error('Enter a valid positive amount.');
        }

        const [whole, fraction = ''] = raw.split('.');

        const normalizedWhole =
            whole.replace(/^0+(?=\d)/, '');

        const value = fraction
            ? `${normalizedWhole}.${fraction}`
            : normalizedWhole;

        if (
            !/[1-9]/.test(value) ||
            normalizedWhole.length > 18 ||
            fraction.length >
                (baseAccount?.decimal_places ?? 0)
        ) {
            throw new Error(
                'Amount exceeds the supported currency precision or limit.',
            );
        }

        return value;
    }

    async function calculate() {

        if (
            locked ||
            submissionLock.current ||
            !canExecute ||
            !dataReady ||
            !session ||
            !rate ||
            !baseAccount ||
            !quoteAccount
        ) {
            return;
        }

        submissionLock.current = true;
        setBusy(true);
        resetPreview();

        try {

            const response =
                await previewMutation.mutateAsync({
                    transaction_type: transactionType,
                    exchange_rate_id: rate.id,
                    base_amount: normalizedAmount(),
                });

            setPreview(response);

        } catch (exc) {

            setError(getApiErrorMessage(exc));

        } finally {

            submissionLock.current = false;
            setBusy(false);
        }
    }

    async function execute(payload: ExchangeCreate) {

        if (
            submissionLock.current ||
            !canExecute ||
            recoveryError
        ) {
            return;
        }

        submissionLock.current = true;
        setBusy(true);
        setError('');

        try {

            try {

                savePendingExchange(userId, payload);
                setPending(payload);

            } catch (exc) {

                setRecoveryError(
                    getApiErrorMessage(exc),
                );

                return;
            }

            const response =
                await createMutation.mutateAsync(payload);

            if (
                response.reference !== payload.reference ||
                response.created_by_id !== userId ||
                response.transaction_type !== payload.transaction_type ||
                response.session_id !== payload.session_id ||
                response.exchange_rate_id !== payload.exchange_rate_id
            ) {
                throw new Error(
                    'Unexpected exchange response. Recovery is required.',
                );
            }

            setResult(response);

            try {

                clearPendingExchange(userId, payload);
                setPending(null);

            } catch (exc) {

                setRecoveryError(
                    getApiErrorMessage(exc),
                );
            }

            setPreview(null);
            setAmount('');
            setNotes('');

        } catch (exc) {

            setError(getApiErrorMessage(exc));

        } finally {

            submissionLock.current = false;
            setBusy(false);
        }
    }

    async function confirmExchange() {

        if (
            locked ||
            !dataReady ||
            !preview ||
            !session ||
            !rate ||
            !balanceQuery.isSuccess ||
            preview.exchange_rate_id !== rate.id ||
            preview.transaction_type !== transactionType
        ) {
            return;
        }

        const message = [
            t('exchangeTx.confirmPrompt', { type: status(transactionType) }),
            t('exchangeTx.receiveValue', { amount: preview.incoming_amount, currency: preview.incoming_currency }),
            t('exchangeTx.payValue', { amount: preview.outgoing_amount, currency: preview.outgoing_currency }),
            t('exchangeTx.registerValue', { register: session.register_code }),
        ].join('\n');

        if (!window.confirm(message)) {
            return;
        }

        await execute({
            reference: createTransactionReference(),
            transaction_type: transactionType,
            session_id: session.id,
            exchange_rate_id: rate.id,
            base_amount: normalizedAmount(),
            notes: notes.trim(),
        });
    }

    return (
        <div className="space-y-5" dir={direction}>

            <h2 className="text-xl font-bold">
                {t('exchangeTx.title')}
            </h2>

            {error && (
                <p role="alert" className="text-red-500">
                    {errorText(error)}
                </p>
            )}

            {recoveryError && (
                <p role="alert" className="text-red-500">
                    {errorText(recoveryError)}
                </p>
            )}

            {pending && (
                <div className="space-y-2 rounded-lg border border-amber-500 p-4">

                    <h3 className="font-semibold">
                        {t('exchangeTx.pendingRecovery')}
                    </h3>

                    <p className="break-all text-sm">
                        {t('exchangeTx.referenceValue', { reference: pending.reference })}
                    </p>

                    <p>
                        {status(pending.transaction_type)}
                        {' - '}
                        {pending.base_amount}
                    </p>

                    <p className="text-sm">
                        {t('exchangeTx.sessionRate', { session: pending.session_id, rate: pending.exchange_rate_id })}
                    </p>

                    <p className="text-sm">
                        {t('exchangeTx.verifyHistory')}
                    </p>

                    <button
                        type="button"
                        className={buttonClass}
                        disabled={busy || Boolean(recoveryError)}
                        onClick={() => {
                            if (window.confirm(
                                t('exchangeTx.retryPrompt'),
                            )) {
                                void execute(pending);
                            }
                        }}
                    >
                        {t('exchangeTx.retryOriginal')}
                    </button>

                </div>
            )}

            <fieldset
                disabled={locked}
                className="space-y-4 disabled:opacity-60"
            >

                <div className="grid gap-3 sm:grid-cols-2">

                    {(['buy', 'sell'] as const).map(type => (

                        <button
                            key={type}
                            type="button"
                            className={
                                transactionType === type
                                    ? buttonClass
                                    : 'rounded-lg border px-4 py-2'
                            }
                            onClick={() => {
                                setTransactionType(type);
                                resetPreview();
                            }}
                        >
                            {type === 'buy'
                                ? t('exchangeTx.buyCurrency')
                                : t('exchangeTx.sellCurrency')}
                        </button>

                    ))}

                </div>

                <div className="grid gap-4 md:grid-cols-2">

                    <label className="space-y-2">

                        <span>{t('exchangeTx.cashSession')}</span>

                        <select
                            className={inputClass}
                            value={sessionId}
                            onChange={event => {
                                setSessionId(Number(event.target.value));
                                setRateId(0);
                                resetPreview();
                            }}
                        >

                            <option value={0}>
                                {t('exchangeTx.selectSession')}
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

                    <label className="space-y-2">

                        <span>{t('exchangeTx.currencyPair')}</span>

                        <select
                            className={inputClass}
                            value={rateId}
                            onChange={event => {
                                setRateId(Number(event.target.value));
                                resetPreview();
                            }}
                        >

                            <option value={0}>
                                {t('exchangeTx.selectPair')}
                            </option>

                            {rates.map(item => (
                                <option
                                    key={item.id}
                                    value={item.id}
                                >
                                    {item.base_currency_code}
                                    {' / '}
                                    {item.quote_currency_code}
                                </option>
                            ))}

                        </select>

                    </label>

                    <label className="space-y-2">

                        <span>
                            {t('exchangeTx.baseAmount')}
                            {' '}
                            {rate?.base_currency_code ?? ''}
                        </span>

                        <input
                            className={inputClass}
                            dir="ltr"
                            inputMode="decimal"
                            maxLength={26}
                            value={amount}
                            onChange={event => {
                                setAmount(event.target.value);
                                resetPreview();
                            }}
                            placeholder="0.00"
                        />

                    </label>

                    <label className="space-y-2">

                        <span>{t('exchangeTx.appliedRate')}</span>

                        <input
                            className={inputClass}
                            dir="ltr"
                            readOnly
                            value={
                                rate
                                    ? transactionType === 'buy'
                                        ? rate.buy_rate
                                        : rate.sell_rate
                                    : ''
                            }
                        />

                    </label>

                </div>

                {rate && (
                    <p className="text-sm">
                        {t('exchangeTx.ratePer', { quantity: rate.unit_quantity, currency: rate.base_currency_code })}
                    </p>
                )}

                {outgoingAccount && (
                    <p className="text-sm">
                        {t('exchangeTx.availableBalance')}
                        {' '}
                        {balanceQuery.data
                            ? formatMoney(balanceQuery.data.balance)
                            : t('exchangeTx.unavailable')}
                        {' '}
                        {outgoingAccount.currency}
                    </p>
                )}

                <label className="block space-y-2">

                    <span>{t('exchangeTx.optionalNotes')}</span>

                    <textarea
                        className={inputClass}
                        value={notes}
                        maxLength={1000}
                        onChange={event => {
                            setNotes(event.target.value);
                            resetPreview();
                        }}
                    />

                </label>

                <button
                    type="button"
                    className={buttonClass}
                    disabled={!dataReady || !rate || !amount.trim()}
                    onClick={() => void calculate()}
                >
                    {t('exchangeTx.calculate')}
                </button>

            </fieldset>

            {preview && !pending && (

                <div className="space-y-4 rounded-xl border border-slate-500 p-4">

                    <div className="grid gap-4 sm:grid-cols-2">

                        <div>

                            <p className="text-sm">
                                {t('exchangeTx.receives')}
                            </p>

                            <p className="text-2xl font-bold text-emerald-500">
                                {formatMoney(preview.incoming_amount)}
                                {' '}
                                {preview.incoming_currency}
                            </p>

                        </div>

                        <div>

                            <p className="text-sm">
                                {t('exchangeTx.pays')}
                            </p>

                            <p className="text-2xl font-bold">
                                {formatMoney(preview.outgoing_amount)}
                                {' '}
                                {preview.outgoing_currency}
                            </p>

                        </div>

                    </div>

                    <p className="text-sm">
                        {t('exchangeTx.finalValidation')}
                    </p>

                    <button
                        type="button"
                        className={buttonClass}
                        disabled={
                            locked ||
                            !dataReady ||
                            !rate ||
                            !balanceQuery.isSuccess
                        }
                        onClick={() => void confirmExchange()}
                    >
                        {t('exchangeTx.confirm')}
                    </button>

                </div>
            )}

            {result && (

                <div className="space-y-2 rounded-lg border border-emerald-500 p-4">

                    <h3 className="font-bold text-emerald-500">
                        {t('exchangeTx.success')}
                    </h3>

                    <p>{t('exchangeTx.transactionNumber', { id: result.id })}</p>

                    <p>
                        {formatMoney(result.base_amount)}
                        {' '}
                        {result.base_currency}
                        {' / '}
                        {formatMoney(result.quote_amount)}
                        {' '}
                        {result.quote_currency}
                    </p>

                    <p className="text-sm">
                        {t('exchangeTx.incomingJournalValue', { number: result.incoming_journal_number })}
                    </p>

                    <p className="text-sm">
                        {t('exchangeTx.outgoingJournalValue', { number: result.outgoing_journal_number })}
                    </p>

                    <p className="break-all text-sm">
                        {t('exchangeTx.referenceValue', { reference: result.reference })}
                    </p>

                </div>
            )}

        </div>
    );
}

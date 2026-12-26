import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
import { commissionRuleMessageKeys } from '../../../i18n/commissionRuleResources';
import { useRef, useState } from 'react';

import { useCurrencies } from '../../../hooks/useCurrencies';

import {
    useCommissionRules,
    useCreateCommissionRule,
    useDeactivateCommissionRule,
    useRemittancePermissions,
} from '../../../hooks/useRemittances';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type {
    CommissionRule,
    CommissionRuleFilters,
    RemittanceDirection,
} from '../../../types/remittances';


interface Props {

    darkMode: boolean;
}


function normalizeMoney(
    raw: string,
    precision: number,
): string {

    const value = raw.trim();

    if (!/^\d+(\.\d+)?$/.test(value)) {

        throw new Error(
            'Enter a valid nonnegative monetary amount.',
        );
    }

    const [whole, fraction = ''] = value.split('.');

    const normalizedWhole =
        whole.replace(/^0+(?=\d)/, '');

    if (
        normalizedWhole.length > 18 ||
        fraction.length > Math.min(precision, 6)
    ) {

        throw new Error(
            'Amount exceeds the supported currency precision or limit.',
        );
    }

    return fraction
        ? `${normalizedWhole}.${fraction}`
        : normalizedWhole;
}


function comparableMoney(value: string): string {

    const [whole, fraction = ''] = value.split('.');

    return (
        whole.padStart(18, '0') +
        fraction.padEnd(6, '0')
    );
}


export default function CommissionRuleManagement({
    darkMode,
}: Props) {

    const {
        t,
        language,
        direction: layoutDirection,
        errorText,
    } = useExchangeLocalization();

    function messageText(message: string): string {

        if (
            Object.prototype.hasOwnProperty.call(
                commissionRuleMessageKeys,
                message,
            )
        ) {
            return t(commissionRuleMessageKeys[message]);
        }

        return errorText(message);
    }

    const { canView, canManage } =
        useRemittancePermissions();

    const [currencyPage, setCurrencyPage] = useState(1);

    const [currencyId, setCurrencyId] = useState(0);

    const [direction, setDirection] =
        useState<RemittanceDirection>('outgoing');

    const [minimumAmount, setMinimumAmount] =
        useState('0');

    const [maximumAmount, setMaximumAmount] =
        useState('');

    const [commissionAmount, setCommissionAmount] =
        useState('');

    const [directionFilter, setDirectionFilter] =
        useState<RemittanceDirection | ''>('');

    const [statusFilter, setStatusFilter] =
        useState<'all' | 'active' | 'inactive'>('all');

    const [page, setPage] = useState(1);

    const [error, setError] = useState('');

    const [message, setMessage] = useState('');

    const [busy, setBusy] = useState(false);

    const submissionLock = useRef(false);

    const currencyQuery = useCurrencies({
        is_active: true,
        page: currencyPage,
    });

    const filters: CommissionRuleFilters = {
        page,
        page_size: 25,
        ...(directionFilter
            ? { direction: directionFilter }
            : {}),
        ...(statusFilter !== 'all'
            ? { is_active: statusFilter === 'active' }
            : {}),
    };

    const rulesQuery = useCommissionRules(filters);

    const createMutation = useCreateCommissionRule();

    const deactivateMutation =
        useDeactivateCommissionRule();

    const currency = currencyQuery.data?.results.find(
        item => item.id === currencyId,
    );

    const rules = rulesQuery.data;

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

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


    async function createRule() {

        if (
            !canManage ||
            submissionLock.current
        ) {
            return;
        }

        setError('');
        setMessage('');

        if (!currency || currencyQuery.isError) {

            setError('Select an active currency.');

            return;
        }

        submissionLock.current = true;
        setBusy(true);

        try {

            const minimum = normalizeMoney(
                minimumAmount,
                currency.decimal_places,
            );

            const maximum = maximumAmount.trim()
                ? normalizeMoney(
                    maximumAmount,
                    currency.decimal_places,
                )
                : null;

            const commission = normalizeMoney(
                commissionAmount,
                currency.decimal_places,
            );

            if (
                maximum !== null &&
                comparableMoney(maximum) <=
                    comparableMoney(minimum)
            ) {

                throw new Error(
                    'Maximum amount must exceed minimum amount.',
                );
            }

            if (!window.confirm([
                t('commission.rules.confirmCreate'),
                t('commission.rules.confirmCurrency', {
                    currency: currency.code,
                }),
                t('commission.rules.confirmDirection', {
                    direction: t(
                        'commission.rules.' + direction,
                    ),
                }),
                t('commission.rules.confirmMinimum', {
                    amount: minimum,
                }),
                t('commission.rules.confirmMaximum', {
                    amount: maximum
                        ?? t('commission.rules.unlimited'),
                }),
                t('commission.rules.confirmCommission', {
                    amount: commission,
                }),
            ].join('\n'))) {

                return;
            }

            await createMutation.mutateAsync({
                currency_id: currency.id,
                direction,
                minimum_amount: minimum,
                maximum_amount: maximum,
                commission_amount: commission,
            });

            setMessage('Commission rule created successfully.');

            setMinimumAmount('0');
            setMaximumAmount('');
            setCommissionAmount('');
            setPage(1);

        } catch (exc) {

            setError(getApiErrorMessage(exc));

        } finally {

            submissionLock.current = false;
            setBusy(false);
        }
    }


    async function deactivateRule(
        rule: CommissionRule,
    ) {

        if (
            !canManage ||
            !rule.is_active ||
            submissionLock.current
        ) {

            return;
        }

        if (!window.confirm([
            t('commission.rules.confirmDeactivate', {
                id: rule.id,
            }),
            t('commission.rules.confirmCurrency', {
                currency: rule.currency_code,
            }),
            t('commission.rules.confirmDirection', {
                direction: t(
                    'commission.rules.' + rule.direction,
                ),
            }),
            t('commission.rules.confirmCommission', {
                amount: rule.commission_amount,
            }),
            t('commission.rules.confirmExisting'),
        ].join('\n'))) {

            return;
        }

        submissionLock.current = true;
        setBusy(true);
        setError('');
        setMessage('');

        try {

            await deactivateMutation.mutateAsync(
                rule.id,
            );

            setMessage(
                'Commission rule deactivated successfully.',
            );

            setPage(1);

        } catch (exc) {

            setError(getApiErrorMessage(exc));

        } finally {

            submissionLock.current = false;
            setBusy(false);
        }
    }


    if (!canView) {
        return null;
    }


    return (
        <section
            dir={layoutDirection}
            className={`space-y-5 rounded-2xl border p-6 ${panelClass}`}
        >

            <div className="flex flex-wrap items-center justify-between gap-3">

                <h2 className="text-xl font-bold">
                    {t('commission.rules.title')}
                </h2>

                <button
                    type="button"
                    className={secondaryButton}
                    disabled={busy || rulesQuery.isFetching}
                    onClick={() => void rulesQuery.refetch()}
                >
                    {t('commission.rules.refresh')}
                </button>

            </div>

            {error && (

                <p role="alert" className="text-red-500">
                    {messageText(error)}
                </p>

            )}

            {message && (

                <p role="status" className="text-emerald-600">
                    {messageText(message)}
                </p>

            )}

            {canManage && (

                <form
                    className="space-y-4 rounded-xl border border-slate-500/30 p-4"
                    onSubmit={event => {
                        event.preventDefault();
                        void createRule();
                    }}
                >

                    <h3 className="font-bold">
                        {t('commission.rules.createTitle')}
                    </h3>

                    <fieldset
                        disabled={busy}
                        className="space-y-4 disabled:opacity-60"
                    >

                        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

                            <label className="space-y-2">

                                <span>{t('commission.rules.currency')}</span>

                                <select
                                    value={currencyId}
                                    className={inputClass}
                                    onChange={event =>
                                        setCurrencyId(Number(event.target.value))
                                    }
                                >
                                    <option value={0}>
                                        {t('commission.rules.selectCurrency')}
                                    </option>

                                    {currencyQuery.data?.results.map(item => (

                                        <option
                                            key={item.id}
                                            value={item.id}
                                        >
                                            {item.code} - {language === 'fa'
                                                ? item.name_fa || item.name_en
                                                : item.name_en}
                                        </option>

                                    ))}

                                </select>

                            </label>

                            <label className="space-y-2">

                                <span>{t('commission.rules.direction')}</span>

                                <select
                                    value={direction}
                                    className={inputClass}
                                    onChange={event =>
                                        setDirection(
                                            event.target.value as RemittanceDirection,
                                        )
                                    }
                                >
                                    <option value="incoming">
                                        {t('commission.rules.incoming')}
                                    </option>

                                    <option value="outgoing">
                                        {t('commission.rules.outgoing')}
                                    </option>
                                </select>

                            </label>

                            <label className="space-y-2">

                                <span>{t('commission.rules.minimumAmount')}</span>

                                <input
                                    required
                                    inputMode="decimal"
                                    dir="ltr"
                                    className={inputClass}
                                    value={minimumAmount}
                                    onChange={event =>
                                        setMinimumAmount(event.target.value)
                                    }
                                />

                            </label>

                            <label className="space-y-2">

                                <span>{t('commission.rules.maximumAmount')}</span>

                                <input
                                    inputMode="decimal"
                                    dir="ltr"
                                    className={inputClass}
                                    placeholder={t('commission.rules.unlimitedPlaceholder')}
                                    value={maximumAmount}
                                    onChange={event =>
                                        setMaximumAmount(event.target.value)
                                    }
                                />

                            </label>

                            <label className="space-y-2">

                                <span>{t('commission.rules.commissionAmount')}</span>

                                <input
                                    required
                                    inputMode="decimal"
                                    dir="ltr"
                                    className={inputClass}
                                    value={commissionAmount}
                                    onChange={event =>
                                        setCommissionAmount(event.target.value)
                                    }
                                />

                            </label>

                        </div>

                        {currencyQuery.isPending && (
                            <p>{t('commission.rules.loadingCurrencies')}</p>
                        )}

                        {currencyQuery.isError && (

                            <p role="alert" className="text-red-500">
                                {messageText(getApiErrorMessage(currencyQuery.error))}
                            </p>

                        )}

                        <div className="flex flex-wrap items-center gap-3">

                            <button
                                type="button"
                                className={secondaryButton}
                                disabled={!currencyQuery.data?.previous}
                                onClick={() => {
                                    setCurrencyPage(value => Math.max(1, value - 1));
                                    setCurrencyId(0);
                                }}
                            >
                                {t('commission.rules.previousCurrencies')}
                            </button>

                            <span className="text-sm">
                                {t('commission.rules.currencyPage', { page: currencyPage })}
                            </span>

                            <button
                                type="button"
                                className={secondaryButton}
                                disabled={!currencyQuery.data?.next}
                                onClick={() => {
                                    setCurrencyPage(value => value + 1);
                                    setCurrencyId(0);
                                }}
                            >
                                {t('commission.rules.nextCurrencies')}
                            </button>

                        </div>

                        <p className="text-sm opacity-70">
                            {t('commission.rules.rangeHelp')}
                        </p>

                        <button
                            type="submit"
                            className={buttonClass}
                            disabled={!currency || currencyQuery.isError}
                        >
                            {t('commission.rules.createRule')}
                        </button>

                    </fieldset>

                </form>

            )}

            <div className="grid gap-3 sm:grid-cols-2">

                <label className="space-y-2">

                    <span>{t('commission.rules.directionFilter')}</span>

                    <select
                        value={directionFilter}
                        className={inputClass}
                        onChange={event => {
                            setDirectionFilter(
                                event.target.value as RemittanceDirection | '',
                            );
                            setPage(1);
                        }}
                    >
                        <option value="">{t('commission.rules.allDirections')}</option>
                        <option value="incoming">{t('commission.rules.incoming')}</option>
                        <option value="outgoing">{t('commission.rules.outgoing')}</option>
                    </select>

                </label>

                <label className="space-y-2">

                    <span>{t('commission.rules.ruleStatus')}</span>

                    <select
                        value={statusFilter}
                        className={inputClass}
                        onChange={event => {
                            setStatusFilter(
                                event.target.value as
                                    'all' | 'active' | 'inactive',
                            );
                            setPage(1);
                        }}
                    >
                        <option value="all">{t('commission.rules.allRules')}</option>
                        <option value="active">{t('commission.rules.active')}</option>
                        <option value="inactive">{t('commission.rules.inactive')}</option>
                    </select>

                </label>

            </div>

            {rulesQuery.isPending && (

                <p role="status">
                    {t('commission.rules.loadingRules')}
                </p>

            )}

            {rulesQuery.isError && (

                <div role="alert" className="space-y-3 text-red-500">

                    <p>
                        {messageText(getApiErrorMessage(rulesQuery.error))}
                    </p>

                    <button
                        type="button"
                        className={secondaryButton}
                        onClick={() => setPage(1)}
                    >
                        {t('commission.rules.firstPage')}
                    </button>

                </div>

            )}

            {rules && !rulesQuery.isError && (

                <>

                    <p className="text-sm">
                        {t('commission.rules.totalRules', { count: rules.count })}
                    </p>

                    <div className="overflow-x-auto rounded-lg border border-slate-500/30">

                        <table className="w-full whitespace-nowrap text-start text-sm">

                            <thead className={
                                darkMode
                                    ? 'bg-slate-800'
                                    : 'bg-slate-100'
                            }>

                                <tr>

                                    {[
                                        'commission.rules.currency',
                                        'commission.rules.direction',
                                        'commission.rules.minimum',
                                        'commission.rules.maximum',
                                        'commission.rules.commission',
                                        'commission.rules.status',
                                        'commission.rules.createdBy',
                                        ...(canManage ? ['commission.rules.actions'] : []),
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

                                {rules.results.map(rule => (

                                    <tr
                                        key={rule.id}
                                        className="border-t border-slate-500/20"
                                    >

                                        <td className="px-4 py-3 font-semibold">
                                            {rule.currency_code}
                                        </td>

                                        <td className="px-4 py-3">
                                            {t('commission.rules.' + rule.direction)}
                                        </td>

                                        <td className="px-4 py-3">
                                            {rule.minimum_amount}
                                        </td>

                                        <td className="px-4 py-3">
                                            {rule.maximum_amount ?? t('commission.rules.unlimited')}
                                        </td>

                                        <td className="px-4 py-3 font-semibold">
                                            {rule.commission_amount}
                                            {' '}
                                            {rule.currency_code}
                                        </td>

                                        <td className="px-4 py-3">

                                            <span className={
                                                rule.is_active
                                                    ? 'font-semibold text-emerald-600'
                                                    : 'text-slate-500'
                                            }>
                                                {rule.is_active
                                                    ? t('commission.rules.active')
                                                    : t('commission.rules.inactive')}
                                            </span>

                                        </td>

                                        <td className="px-4 py-3">
                                            {rule.created_by_username}
                                        </td>

                                        {canManage && (

                                            <td className="px-4 py-3">

                                                {rule.is_active ? (

                                                    <button
                                                        type="button"
                                                        disabled={busy}
                                                        className="rounded-lg border border-red-500/40 px-3 py-2 text-red-500 disabled:opacity-40"
                                                        onClick={() =>
                                                            void deactivateRule(rule)
                                                        }
                                                    >
                                                        {t('commission.rules.deactivate')}
                                                    </button>

                                                ) : '-'}

                                            </td>

                                        )}

                                    </tr>

                                ))}

                                {rules.results.length === 0 && (

                                    <tr>

                                        <td
                                            colSpan={canManage ? 8 : 7}
                                            className="p-8 text-center"
                                        >
                                            {t('commission.rules.empty')}
                                        </td>

                                    </tr>

                                )}

                            </tbody>

                        </table>

                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-3">

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={
                                busy ||
                                !rules.has_previous ||
                                rulesQuery.isFetching
                            }
                            onClick={() =>
                                setPage(value => Math.max(1, value - 1))
                            }
                        >
                            {t('commission.rules.previous')}
                        </button>

                        <span className="text-sm">
                            {t('commission.rules.pagination', {
                                page: rules.page,
                                totalPages: rules.total_pages,
                            })}
                        </span>

                        <button
                            type="button"
                            className={secondaryButton}
                            disabled={
                                busy ||
                                !rules.has_next ||
                                rulesQuery.isFetching
                            }
                            onClick={() =>
                                setPage(value => value + 1)
                            }
                        >
                            {t('commission.rules.next')}
                        </button>

                    </div>

                </>

            )}

        </section>
    );
}

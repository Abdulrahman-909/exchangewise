import { useExchangeLocalization } from '../../../i18n/useExchangeLocalization';
import { treasurySessionErrorKeys } from '../../../i18n/treasurySessionResources';
import { useState } from 'react';
import type { FormEvent } from 'react';

import {
    Clock,
    LockOpen,
    RefreshCw,
} from 'lucide-react';

import {
    useCashRegisters,
    useRegisterAccounts,
    useCashSessions,
    useOpenCashSession,
    useTreasuryPermissions,
} from '../../../hooks/useTreasury';

import {
    getApiErrorMessage,
} from '../../../lib/apiErrors';

interface Props {
    darkMode: boolean;
}

export default function SessionManagement({
    darkMode,
}: Props) {

    const {
        t,
        language,
        direction,
        date,
        dateTime,
        errorText,
    } = useExchangeLocalization();

    function localizedError(message: string): string {

        if (
            Object.prototype.hasOwnProperty.call(
                treasurySessionErrorKeys,
                message,
            )
        ) {
            return t(treasurySessionErrorKeys[message]);
        }

        return errorText(message);
    }

    function localizedRegisterName(
        register: { name_en: string; name_fa: string },
    ): string {

        return language === 'fa'
            ? register.name_fa || register.name_en
            : register.name_en || register.name_fa;
    }

    const permissions = useTreasuryPermissions();

    const registers = useCashRegisters();

    const accounts = useRegisterAccounts();

    const openSessions = useCashSessions({
        status: 'open',
    });

    const [registerId, setRegisterId] = useState('');

    const [notes, setNotes] = useState('');

    const [historyRegister, setHistoryRegister] =
        useState('');

    const [historyDate, setHistoryDate] =
        useState('');

    const [error, setError] = useState('');

    const [success, setSuccess] = useState('');

    const today = new Intl.DateTimeFormat('en-CA', {
        timeZone: 'Asia/Kabul',
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
    }).format(new Date());

    const [historyDateError, setHistoryDateError] =
        useState('');

    const history = useCashSessions({
        ...(historyRegister
            ? { register_id: Number(historyRegister) }
            : {}),
        ...(historyDate && historyDate <= today
            ? { business_date: historyDate }
            : {}),
    });

    const openSession = useOpenCashSession();

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const mutedClass = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    const inputClass = `w-full rounded-lg border px-3 py-2.5 text-sm outline-none focus:border-primary ${
        darkMode
            ? 'border-slate-700 bg-slate-800 text-white'
            : 'border-slate-300 bg-white text-slate-900'
    }`;

    const buttonClass =
        'inline-flex items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50';

    const registerList = registers.data ?? [];

    function sessionRegisterName(
        registerId: number,
        fallback: string,
    ): string {

        const register = registerList.find(
            item => item.id === registerId,
        );

        return register
            ? localizedRegisterName(register)
            : fallback;
    }

    const accountList = accounts.data ?? [];

    const sessionList = openSessions.data ?? [];

    const occupiedRegisters = new Set(
        sessionList.map(session => session.register_id),
    );

    const configuredRegisters = new Set(
        accountList
            .filter(account => account.is_active)
            .map(account => account.register_id),
    );

    const availableRegisters = registerList.filter(
        register =>
            register.is_active &&
            configuredRegisters.has(register.id) &&
            !occupiedRegisters.has(register.id),
    );

    const ready =
        registers.isSuccess &&
        accounts.isSuccess &&
        openSessions.isSuccess &&
        !registers.isError &&
        !accounts.isError &&
        !openSessions.isError;

    const loadingError =
        registers.isError ||
        accounts.isError ||
        openSessions.isError;

    const refreshing =
        registers.isFetching ||
        accounts.isFetching ||
        openSessions.isFetching ||
        history.isFetching;

    async function refresh() {

        await Promise.all([
            registers.refetch(),
            accounts.refetch(),
            openSessions.refetch(),
            history.refetch(),
        ]);
    }

    async function submitSession(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (
            !permissions.canOperate ||
            !ready ||
            openSession.isPending
        ) {
            return;
        }

        setError('');
        setSuccess('');

        const selected = availableRegisters.find(
            register =>
                register.id === Number(registerId),
        );

        if (!selected) {

            setError(
                'Select an available configured register.'
            );

            return;
        }

        try {

            const session = await openSession.mutateAsync({
                register_id: selected.id,
                notes: notes.trim(),
            });

            setRegisterId('');
            setNotes('');

            setSuccess(
                session.register_code
            );

        } catch (error) {

            setError(getApiErrorMessage(error));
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

            <div className="flex flex-wrap items-center justify-between gap-4">

                <div className="flex items-center gap-3">

                    <Clock
                        size={24}
                        className="text-primary"
                    />

                    <div>

                        <h2 className="text-lg font-bold">
                            {t('treasury.session.title')}
                        </h2>

                        <p className={`mt-1 text-sm ${mutedClass}`}>
                            {t('treasury.session.description')}
                        </p>

                    </div>

                </div>

                <button
                    type="button"
                    onClick={() => void refresh()}
                    disabled={refreshing}
                    className={buttonClass}
                >

                    <RefreshCw
                        size={16}
                        className={
                            refreshing ? 'animate-spin' : ''
                        }
                    />

                    {t('treasury.session.refresh')}

                </button>

            </div>

            {loadingError && (

                <p
                    role="alert"
                    className="rounded-lg bg-red-500/10 p-3 text-sm text-red-500"
                >
                    {t('treasury.session.loadingError')}
                </p>

            )}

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
                    {t('treasury.session.successOpened', {
                        register: success,
                    })}
                </p>

            )}

            {permissions.canOperate && (

                <form
                    onSubmit={submitSession}
                    className={`space-y-4 rounded-xl border p-5 ${panelClass}`}
                >

                    <div className="flex items-center gap-2">

                        <LockOpen
                            size={20}
                            className="text-primary"
                        />

                        <h3 className="font-semibold">
                            {t('treasury.session.openTitle')}
                        </h3>

                    </div>

                    <p className={`text-sm ${mutedClass}`}>
                        {t('treasury.session.openDescription')}
                    </p>

                    <fieldset
                        disabled={
                            !ready ||
                            openSession.isPending
                        }
                        className="grid gap-4 md:grid-cols-2"
                    >

                        <label className="space-y-1 text-sm">

                            <span>{t('treasury.session.cashRegister')}</span>

                            <select
                                required
                                value={registerId}
                                onChange={event =>
                                    setRegisterId(
                                        event.target.value
                                    )
                                }
                                className={inputClass}
                            >

                                <option value="">
                                    {t('treasury.session.selectRegister')}
                                </option>

                                {availableRegisters.map(register => (

                                    <option
                                        key={register.id}
                                        value={register.id}
                                    >
                                        {register.code} - {localizedRegisterName(register)}
                                    </option>

                                ))}

                            </select>

                        </label>

                        <label className="space-y-1 text-sm">

                            <span>{t('treasury.session.openingNotes')}</span>

                            <textarea
                                rows={2}
                                maxLength={1000}
                                value={notes}
                                onChange={event =>
                                    setNotes(event.target.value)
                                }
                                className={inputClass}
                                placeholder={t('treasury.session.notesPlaceholder')}
                            />

                        </label>

                    </fieldset>

                    {ready &&
                        availableRegisters.length === 0 && (

                        <p className={`text-sm ${mutedClass}`}>
                            {t('treasury.session.noAvailableRegisters')}
                        </p>

                    )}

                    <button
                        type="submit"
                        disabled={
                            !ready ||
                            !registerId ||
                            openSession.isPending ||
                            !availableRegisters.some(
                                register =>
                                    register.id === Number(registerId)
                            )
                        }
                        className={buttonClass}
                    >

                        <LockOpen size={16} />

                        {openSession.isPending
                            ? t('treasury.session.opening')
                            : t('treasury.session.openSession')}

                    </button>

                </form>

            )}

            <div>

                <h3 className="mb-4 font-semibold">
                    {t('treasury.session.activeSessions')}
                </h3>

                {openSessions.isPending && (

                    <p className={`text-sm ${mutedClass}`}>
                        {t('treasury.session.loadingSessions')}
                    </p>

                )}

                {openSessions.isSuccess &&
                    sessionList.length === 0 && (

                    <p className={`text-sm ${mutedClass}`}>
                        {t('treasury.session.noOpenSessions')}
                    </p>

                )}

                <div className="grid gap-4 lg:grid-cols-2">

                    {sessionList.map(session => (

                        <article
                            key={session.id}
                            className={`rounded-xl border p-4 ${panelClass}`}
                        >

                            <div className="flex items-center justify-between gap-3">

                                <h4 className="font-semibold">
                                    {sessionRegisterName(
                                        session.register_id,
                                        session.register_name,
                                    )}
                                </h4>

                                <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-600">
                                    {t('treasury.session.open')}
                                </span>

                            </div>

                            <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">

                                <dt className={mutedClass}>
                                    {t('treasury.session.registerCode')}
                                </dt>

                                <dd>{session.register_code}</dd>

                                <dt className={mutedClass}>
                                    {t('treasury.session.sessionId')}
                                </dt>

                                <dd>#{session.id}</dd>

                                <dt className={mutedClass}>
                                    {t('treasury.session.businessDate')}
                                </dt>

                                <dd dir={direction}>
                                    {date(session.business_date)}
                                </dd>

                                <dt className={mutedClass}>
                                    {t('treasury.session.openedBy')}
                                </dt>

                                <dd>{session.opened_by}</dd>

                                <dt className={mutedClass}>
                                    {t('treasury.session.openedAt')}
                                </dt>

                                <dd dir={direction}>
                                    {dateTime(session.opened_at)}
                                </dd>

                            </dl>

                            {session.notes && (

                                <p className={`mt-4 whitespace-pre-wrap text-sm ${mutedClass}`}>
                                    {session.notes}
                                </p>

                            )}

                        </article>

                    ))}

                </div>

            </div>

            <div>

                <h3 className="mb-4 font-semibold">
                    {t('treasury.session.history')}
                </h3>

                <div className="mb-4 grid gap-4 md:grid-cols-2">

                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.session.filterRegister')}</span>

                        <select
                            value={historyRegister}
                            onChange={event =>
                                setHistoryRegister(
                                    event.target.value
                                )
                            }
                            className={inputClass}
                        >

                            <option value="">
                                {t('treasury.session.allRegisters')}
                            </option>

                            {registerList.map(register => (

                                <option
                                    key={register.id}
                                    value={register.id}
                                >
                                    {register.code}
                                </option>

                            ))}

                        </select>

                    </label>

                    <label className="space-y-1 text-sm">

                        <span>{t('treasury.session.dateFilter')}</span>

                        <input
                            type="date"
                            dir="ltr"
                            max={today}
                            value={historyDate}
                            onChange={event => {

                                const value = event.target.value;

                                if (value && value > today) {

                                    setHistoryDateError(
                                        'Business date cannot be in the future.'
                                    );

                                    return;
                                }

                                setHistoryDateError('');
                                setHistoryDate(value);
                            }}
                            className={inputClass}
                        />

                    </label>

                </div>

                {historyDateError && (

                    <p role="alert" className="mb-3 text-sm text-red-500">
                        {localizedError(historyDateError)}
                    </p>

                )}

                {history.isError && (

                    <p
                        role="alert"
                        className="mb-3 rounded-lg bg-red-500/10 p-3 text-sm text-red-500"
                    >
                        {t('treasury.session.historyError', {
                            error: localizedError(
                                getApiErrorMessage(history.error),
                            ),
                        })}
                    </p>

                )}

                {history.isPending && (

                    <p className={`text-sm ${mutedClass}`}>
                        {t('treasury.session.loadingHistory')}
                    </p>

                )}

                {history.isSuccess &&
                    history.data.length === 0 && (

                    <p className={`text-sm ${mutedClass}`}>
                        {t('treasury.session.noMatchingSessions')}
                    </p>

                )}

                {!history.isError &&
                    (history.data ?? []).length > 0 && (

                    <div className="overflow-x-auto">

                        <table className="w-full whitespace-nowrap text-sm">

                            <thead className={mutedClass}>

                                <tr>

                                    {[
                                        'treasury.session.session',
                                        'treasury.session.register',
                                        'treasury.session.businessDate',
                                        'treasury.session.status',
                                        'treasury.session.openedBy',
                                        'treasury.session.closedBy',
                                        'treasury.session.discrepancy',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            scope="col"
                                            className="p-3 text-start font-medium"
                                        >
                                            {t(label)}
                                        </th>

                                    ))}

                                </tr>

                            </thead>

                            <tbody>

                                {(history.data ?? []).map(session => (

                                    <tr
                                        key={session.id}
                                        className={`border-t ${
                                            darkMode
                                                ? 'border-slate-700'
                                                : 'border-slate-200'
                                        }`}
                                    >

                                        <td className="p-3">
                                            #{session.id}
                                        </td>

                                        <td className="p-3">
                                            {session.register_code}
                                        </td>

                                        <td className="p-3">
                                            {date(session.business_date)}
                                        </td>

                                        <td className="p-3">

                                            <span className={
                                                session.status === 'open'
                                                    ? 'text-emerald-600'
                                                    : mutedClass
                                            }>
                                                {session.status === 'open'
                                                    ? t('treasury.session.open')
                                                    : t('treasury.session.closed')}
                                            </span>

                                        </td>

                                        <td className="p-3">
                                            {session.opened_by}
                                        </td>

                                        <td className="p-3">
                                            {session.closed_by ?? '-'}
                                        </td>

                                        <td className="p-3">

                                            {session.status === 'open'
                                                ? t('treasury.session.notFinalized')
                                                : session.has_discrepancy
                                                    ? t('treasury.session.recorded')
                                                    : t('treasury.session.balanced')}

                                        </td>

                                    </tr>

                                ))}

                            </tbody>

                        </table>

                    </div>

                )}

            </div>

        </section>

    );
}

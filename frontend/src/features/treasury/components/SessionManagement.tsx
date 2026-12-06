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
                `Session opened for ${session.register_code}. Record opening cash counts before performing cash movements.`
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
                            Cash Session Management
                        </h2>

                        <p className={`mt-1 text-sm ${mutedClass}`}>
                            Manage daily register sessions.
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

                    Refresh

                </button>

            </div>

            {loadingError && (

                <p
                    role="alert"
                    className="rounded-lg bg-red-500/10 p-3 text-sm text-red-500"
                >
                    Some session information could not be loaded.
                    Refresh before continuing.
                </p>

            )}

            {error && (

                <p
                    role="alert"
                    className="rounded-lg bg-red-500/10 p-3 text-sm text-red-500"
                >
                    {error}
                </p>

            )}

            {success && (

                <p
                    role="status"
                    className="rounded-lg bg-emerald-500/10 p-3 text-sm text-emerald-600"
                >
                    {success}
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
                            Open Cash Session
                        </h3>

                    </div>

                    <p className={`text-sm ${mutedClass}`}>
                        The business date is assigned by the server.
                        Only configured registers without an open
                        session can be selected.
                    </p>

                    <fieldset
                        disabled={
                            !ready ||
                            openSession.isPending
                        }
                        className="grid gap-4 md:grid-cols-2"
                    >

                        <label className="space-y-1 text-sm">

                            <span>Cash register</span>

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
                                    Select register
                                </option>

                                {availableRegisters.map(register => (

                                    <option
                                        key={register.id}
                                        value={register.id}
                                    >
                                        {register.code} - {register.name_en}
                                    </option>

                                ))}

                            </select>

                        </label>

                        <label className="space-y-1 text-sm">

                            <span>Opening notes</span>

                            <textarea
                                rows={2}
                                maxLength={1000}
                                value={notes}
                                onChange={event =>
                                    setNotes(event.target.value)
                                }
                                className={inputClass}
                                placeholder="Optional session notes"
                            />

                        </label>

                    </fieldset>

                    {ready &&
                        availableRegisters.length === 0 && (

                        <p className={`text-sm ${mutedClass}`}>
                            No configured registers are currently
                            available for opening.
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
                            ? 'Opening...'
                            : 'Open Session'}

                    </button>

                </form>

            )}

            <div>

                <h3 className="mb-4 font-semibold">
                    Active Sessions
                </h3>

                {openSessions.isPending && (

                    <p className={`text-sm ${mutedClass}`}>
                        Loading active sessions...
                    </p>

                )}

                {openSessions.isSuccess &&
                    sessionList.length === 0 && (

                    <p className={`text-sm ${mutedClass}`}>
                        No open cash sessions.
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
                                    {session.register_name}
                                </h4>

                                <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-600">
                                    Open
                                </span>

                            </div>

                            <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">

                                <dt className={mutedClass}>
                                    Register code
                                </dt>

                                <dd>{session.register_code}</dd>

                                <dt className={mutedClass}>
                                    Session ID
                                </dt>

                                <dd>#{session.id}</dd>

                                <dt className={mutedClass}>
                                    Business date
                                </dt>

                                <dd dir="ltr">
                                    {session.business_date}
                                </dd>

                                <dt className={mutedClass}>
                                    Opened by
                                </dt>

                                <dd>{session.opened_by}</dd>

                                <dt className={mutedClass}>
                                    Opened at
                                </dt>

                                <dd dir="ltr">
                                    {new Date(
                                        session.opened_at
                                    ).toLocaleString('en-GB', {
                                        timeZone: 'Asia/Kabul',
                                    })}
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
                    Session History
                </h3>

                <div className="mb-4 grid gap-4 md:grid-cols-2">

                    <label className="space-y-1 text-sm">

                        <span>Filter by register</span>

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
                                All registers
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

                        <span>Business date</span>

                        <input
                            type="date"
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
                        {historyDateError}
                    </p>

                )}

                {history.isError && (

                    <p
                        role="alert"
                        className="mb-3 rounded-lg bg-red-500/10 p-3 text-sm text-red-500"
                    >
                        Session history: {getApiErrorMessage(history.error)}
                    </p>

                )}

                {history.isPending && (

                    <p className={`text-sm ${mutedClass}`}>
                        Loading session history...
                    </p>

                )}

                {history.isSuccess &&
                    history.data.length === 0 && (

                    <p className={`text-sm ${mutedClass}`}>
                        No matching sessions.
                    </p>

                )}

                {!history.isError &&
                    (history.data ?? []).length > 0 && (

                    <div className="overflow-x-auto">

                        <table className="w-full whitespace-nowrap text-sm">

                            <thead className={mutedClass}>

                                <tr>

                                    {[
                                        'Session',
                                        'Register',
                                        'Business date',
                                        'Status',
                                        'Opened by',
                                        'Closed by',
                                        'Discrepancy',
                                    ].map(label => (

                                        <th
                                            key={label}
                                            scope="col"
                                            className="p-3 text-start font-medium"
                                        >
                                            {label}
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
                                            {session.business_date}
                                        </td>

                                        <td className="p-3">

                                            <span className={
                                                session.status === 'open'
                                                    ? 'text-emerald-600'
                                                    : mutedClass
                                            }>
                                                {session.status === 'open'
                                                    ? 'Open'
                                                    : 'Closed'}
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
                                                ? 'Not finalized'
                                                : session.has_discrepancy
                                                    ? 'Recorded'
                                                    : 'Balanced'}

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

import { useLocalizedFormatting } from '../../i18n/useLocalizedFormatting';
import TransactionHistory from './components/TransactionHistory';
import CashCountManagement from './components/CashCountManagement';
import CashMovementManagement from './components/CashMovementManagement';
import SessionManagement from './components/SessionManagement';
import RegisterManagement from './components/RegisterManagement';
import { useOutletContext } from 'react-router-dom';

import {
    Wallet,
    Landmark,
    RefreshCw,
    History,
    Clock,
} from 'lucide-react';

import {
    useCashRegisters,
    useCashSessions,
    useTreasuryBalances,
    useTreasuryPermissions,
} from '../../hooks/useTreasury';


interface LayoutContext {
    darkMode: boolean;
    pageTitle: string;
}


function formatAmount(value: string): string {

    const [whole, fraction] = value.split('.');

    const formatted = whole.replace(
        /\B(?=(\d{3})+(?!\d))/g,
        ',',
    );

    return fraction === undefined
        ? formatted
        : `${formatted}.${fraction}`;
}





export default function TreasuryPage() {

    const {
        t,
        language,
        direction,
        date,
    } = useLocalizedFormatting();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const permissions = useTreasuryPermissions();

    const registers = useCashRegisters();

    const sessions = useCashSessions({
        status: 'open',
    });

    const balances = useTreasuryBalances();



    const queries = [
        registers,
        sessions,
        balances,
    ];

    const isLoading = queries.some(
        query => query.isPending,
    );

    const isRefreshing = queries.some(
        query => query.isFetching,
    );

    const hasError = queries.some(
        query => query.isError,
    );

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const mutedClass = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    const innerClass = darkMode
        ? 'border-slate-700 bg-slate-800/50'
        : 'border-slate-200 bg-slate-50';



    const registerList = registers.data ?? [];

    const sessionList = sessions.data ?? [];

    const balanceList = balances.data ?? [];



    const currencies = new Set(
        balanceList.map(item => item.currency),
    );

    async function refresh() {

        await Promise.all(
            queries.map(query => query.refetch()),
        );
    }

    if (!permissions.canView) {

        return (
            <section
                dir={direction}
                className={`rounded-2xl border p-6 ${panelClass}`}
            >
                <h1 className="text-xl font-bold">
                    {t('treasury.overview.denied')}
                </h1>

                <p className={`mt-2 ${mutedClass}`}>
                    {t('treasury.overview.deniedDescription')}
                </p>
            </section>
        );
    }

    return (

        <div dir={direction} className="space-y-6">

            {/* Page heading */}

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <div className="flex flex-wrap items-center justify-between gap-4">

                    <div className="flex items-center gap-4">

                        <div className="rounded-xl bg-primary/10 p-4 text-primary">
                            <Wallet size={28} />
                        </div>

                        <div>

                            <h1 className="text-2xl font-bold">
                                {t('treasury.overview.title')}
                            </h1>

                            <p className={`mt-2 text-sm ${mutedClass}`}>
                                {t('treasury.overview.description')}
                            </p>

                        </div>

                    </div>

                    <button
                        type="button"
                        onClick={() => void refresh()}
                        disabled={isRefreshing}
                        className="flex items-center gap-2 rounded-xl bg-primary px-4 py-3 text-sm font-medium text-white disabled:opacity-50"
                    >

                        <RefreshCw
                            size={17}
                            className={
                                isRefreshing
                                    ? 'animate-spin'
                                    : ''
                            }
                        />

                        {t('treasury.overview.refresh')}

                    </button>

                </div>

            </section>


            {hasError && (

                <div
                    role="alert"
                    className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-500"
                >

                    {t('treasury.overview.loadError')}

                </div>

            )}


            {/* Summary cards */}

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

                {[
                    {
                        label: 'treasury.overview.registerCount',
                        value: registers.data?.length,
                        icon: Landmark,
                    },
                    {
                        label: 'treasury.overview.sessionCount',
                        value: sessions.data?.length,
                        icon: Clock,
                    },
                    {
                        label: 'treasury.overview.accountCount',
                        value: balances.data?.length,
                        icon: Wallet,
                    },
                    {
                        label: 'treasury.overview.currencyCount',
                        value: balances.data
                            ? currencies.size
                            : undefined,
                        icon: History,
                    },
                ].map(item => (

                    <section
                        key={item.label}
                        className={`rounded-2xl border p-5 ${panelClass}`}
                    >

                        <div className="flex items-center justify-between gap-3">

                            <span className={`text-sm ${mutedClass}`}>
                                {t(item.label)}
                            </span>

                            <item.icon
                                size={21}
                                className="text-primary"
                            />

                        </div>

                        <p
                            dir="ltr"
                            className="mt-4 text-3xl font-bold tabular-nums"
                        >
                            {item.value ?? '-'}
                        </p>

                    </section>

                ))}

            </div>


            {/* Register cards */}

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <div className="flex items-center gap-3">

                    <Landmark
                        size={24}
                        className="text-primary"
                    />

                    <h2 className="text-lg font-bold">
                        {t('treasury.overview.registersTitle')}
                    </h2>

                </div>

                {registers.isPending && (
                    <p className={`mt-4 ${mutedClass}`}>
                        {t('treasury.overview.loadingRegisters')}
                    </p>
                )}

                {registers.isSuccess &&
                    registerList.length === 0 && (

                    <p className={`mt-4 ${mutedClass}`}>
                        {t('treasury.overview.noRegisters')}
                    </p>

                )}

                <div className="mt-5 grid gap-4 lg:grid-cols-2">

                    {registerList.map(register => {

                        const session = sessionList.find(
                            item =>
                                item.register_id === register.id,
                        );

                        const registerBalances =
                            balanceList.filter(
                                item =>
                                    item.register_id === register.id,
                            );

                        return (

                            <article
                                key={register.id}
                                className={`rounded-xl border p-5 ${innerClass}`}
                            >

                                <div className="flex flex-wrap items-center justify-between gap-3">

                                    <div>

                                        <h3 className="font-bold">
                                            {language === 'fa'
                                                ? register.name_fa || register.name_en
                                                : register.name_en || register.name_fa}
                                        </h3>

                                        <p className={`mt-1 text-xs ${mutedClass}`}>
                                            {register.code}
                                        </p>

                                    </div>

                                    <span
                                        className={
                                            session
                                                ? 'rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-500'
                                                : 'rounded-full bg-slate-500/10 px-3 py-1 text-xs font-medium text-slate-500'
                                        }
                                    >

                                        {!sessions.isSuccess
                                            ? t('treasury.overview.statusUnavailable')
                                            : session
                                                ? t('treasury.overview.openSession')
                                                : t('treasury.overview.noOpenSession')}

                                    </span>

                                </div>

                                {session && (

                                    <p className={`mt-3 text-xs ${mutedClass}`}>
                                        {t('treasury.overview.businessDate', {
                                            date: date(session.business_date),
                                        })}
                                    </p>

                                )}

                                <div className="mt-5 grid gap-3 sm:grid-cols-2">

                                    {registerBalances.map(balance => (

                                        <div
                                            key={balance.register_account_id}
                                            className={`rounded-xl border p-4 ${panelClass}`}
                                        >

                                            <p className={`text-xs font-medium ${mutedClass}`}>
                                                {balance.currency}
                                            </p>

                                            <p
                                                dir="ltr"
                                                className="mt-2 break-all text-xl font-bold tabular-nums"
                                            >
                                                {formatAmount(balance.balance)}
                                            </p>

                                            <p className={`mt-1 text-xs ${mutedClass}`}>
                                                {t('treasury.overview.ledgerBalance')}
                                            </p>

                                        </div>

                                    ))}

                                </div>

                                {balances.isSuccess &&
                                    registerBalances.length === 0 && (

                                    <p className={`mt-3 text-sm ${mutedClass}`}>
                                        {t('treasury.overview.noAccounts')}
                                    </p>

                                )}

                            </article>

                        );

                    })}

                </div>

            </section>


            {permissions.canManage && (
                <RegisterManagement darkMode={darkMode} />
            )}


            <SessionManagement darkMode={darkMode} />


            {permissions.canMoveCash && (
                <CashMovementManagement darkMode={darkMode} />
            )}


            <CashCountManagement darkMode={darkMode} />


            <TransactionHistory darkMode={darkMode} />


            {isLoading && !hasError && (

                <p
                    role="status"
                    className={`text-center text-sm ${mutedClass}`}
                >
                    {t('treasury.overview.loadingTreasury')}
                </p>

            )}

        </div>

    );
}

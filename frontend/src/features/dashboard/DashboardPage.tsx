import axios from 'axios';

import { useLocalizedFormatting } from '../../i18n/useLocalizedFormatting';

import type { ReactNode } from 'react';

import {
    Link,
    useOutletContext,
} from 'react-router-dom';

import {
    LayoutDashboard,
    Wallet,
    ArrowLeftRight,
    Send,
    Users,
    Handshake,
    ChartColumn,
    RefreshCw,
    AlertCircle,
} from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';

import { useDashboard } from '../../hooks/useDashboard';

import { canAccessModule } from '../../lib/permissions';



import type {
    DashboardTreasury,
    DashboardExchange,
    DashboardRemittances,
    DashboardCounterparties,
    DashboardFinancial,
    DashboardResponse,
} from '../../types/dashboard';

import type { UserRole } from '../../types/auth';

import FinancialTrendChart from './components/FinancialTrendChart';

import { formatDashboardMoney } from './dashboardFormat';


interface LayoutContext {
    darkMode: boolean;
    pageTitle: string;
}


function money(
    value: string,
    currency: string,
): string {

    return `${formatDashboardMoney(value)} ${currency}`;
}




function Panel({
    title,
    icon,
    children,
    darkMode,
    href,
}: {
    title: string;
    icon: ReactNode;
    children: ReactNode;
    darkMode: boolean;
    href?: string;
}) {

    const { t } = useLocalizedFormatting();

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    return (

        <section
            className={`min-w-0 rounded-2xl border p-5 ${panelClass}`}
        >

            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">

                <div className="flex items-center gap-3">

                    <span className="rounded-xl bg-primary/10 p-2.5 text-primary">
                        {icon}
                    </span>

                    <h2 className="text-lg font-bold">
                        {title}
                    </h2>

                </div>

                {href && (

                    <Link
                        to={href}
                        className="text-sm font-semibold text-primary hover:underline"
                    >
                        {t('dashboard.open', { title })}
                    </Link>

                )}

            </div>

            {children}

        </section>

    );
}


function Metric({
    name,
    value,
    currency,
}: {
    name: string;
    value: string | number;
    currency?: string;
}) {

    return (

        <div className="min-w-0 rounded-xl border border-slate-500/20 bg-slate-500/5 p-4">

            <p className="text-sm opacity-70">
                {name}
            </p>

            <p className="mt-2 break-words text-2xl font-bold tabular-nums">
                <bdi dir="ltr">{value}</bdi>
            </p>

            {currency && (

                <p className="mt-1 text-xs font-semibold opacity-70">
                    {currency}
                </p>

            )}

        </div>

    );
}


function DataTable({
    title,
    headers,
    rows,
    empty,
}: {
    title: string;
    headers: string[];
    rows: ReactNode[][];
    empty?: string;
}) {

    const { t } = useLocalizedFormatting();

    return (

        <div className="mt-5 space-y-3">

            <h3 className="font-semibold">
                {title}
            </h3>

            {rows.length === 0 ? (

                <p className="rounded-lg border border-dashed border-slate-500/30 p-4 text-sm opacity-70">
                    {empty ?? t('dashboard.empty')}
                </p>

            ) : (

                <div className="overflow-x-auto">

                    <table
                        aria-label={title}
                        className="w-full text-start text-sm tabular-nums"
                    >

                        <thead>

                            <tr className="border-b border-slate-500/25">

                                {headers.map(header => (

                                    <th
                                        key={header}
                                        className="whitespace-nowrap p-3 text-xs font-semibold"
                                    >
                                        {header}
                                    </th>

                                ))}

                            </tr>

                        </thead>

                        <tbody>

                            {rows.map((row, index) => (

                                <tr
                                    key={index}
                                    className="border-b border-slate-500/10 hover:bg-slate-500/5"
                                >

                                    {row.map((value, column) => (

                                        <td
                                            key={column}
                                            className="whitespace-nowrap p-3"
                                        >
                                            <bdi dir={
                                                typeof value === 'number'
                                                || (
                                                    typeof value === 'string'
                                                    && /^-?[0-9]/.test(value)
                                                )
                                                    ? 'ltr'
                                                    : 'auto'
                                            }>
                                                {value}
                                            </bdi>
                                        </td>

                                    ))}

                                </tr>

                            ))}

                        </tbody>

                    </table>

                </div>

            )}

        </div>

    );
}


function TreasurySection({
    data,
    darkMode,
}: {
    data: DashboardTreasury;
    darkMode: boolean;
}) {

    const { t, date, status } = useLocalizedFormatting();

    return (

        <Panel
            title={t('dashboard.treasury')}
            icon={<Wallet size={22} />}
            href="/treasury"
            darkMode={darkMode}
        >

            <h3 className="mb-3 text-sm font-semibold">
                {t('dashboard.cashBalances')}
            </h3>

            {data.currencies.length === 0 ? (

                <p className="text-sm opacity-70">
                    {t('dashboard.noCashAccounts')}
                </p>

            ) : (

                <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">

                    {data.currencies.map(item => (

                        <Metric
                            key={item.currency}
                            name={item.currency}
                            value={formatDashboardMoney(item.balance)}
                            currency={t('dashboard.accountCount', { count: item.account_count })}
                        />

                    ))}

                </div>

            )}

            <div className="mt-5 grid gap-3 sm:grid-cols-3">

                <Metric
                    name={t('dashboard.openSessions')}
                    value={data.open_session_count}
                />

                <Metric
                    name={t('dashboard.todayOpenSessions')}
                    value={data.today_open_session_count}
                />

                <Metric
                    name={t('dashboard.todayClosedSessions')}
                    value={data.today_closed_session_count}
                />

            </div>

            {data.earlier_open_session_count > 0 && (

                <div
                    role="status"
                    className="mt-4 flex items-center gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4"
                >

                    <AlertCircle
                        size={20}
                        className="shrink-0 text-amber-500"
                    />

                    <span className="text-sm">
                        {t('dashboard.earlierSessions', { count: data.earlier_open_session_count })}
                    </span>

                </div>

            )}

            <p className="mt-3 text-xs opacity-70">
                {t('dashboard.cashDisclaimer')}
            </p>

            <DataTable
                title={t('dashboard.recentTreasury')}
                headers={[t('dashboard.date'), t('dashboard.type'), t('dashboard.amount'), t('dashboard.reference')]}
                rows={data.recent_activity.map(item => [

                    date(item.transaction_date),

                    status(item.transaction_type),

                    money(item.amount, item.currency__code),

                    <span title={item.reference}>
                        {item.reference.slice(0, 8)}
                    </span>,
                ])}
            />

        </Panel>

    );
}


function ExchangeSection({
    data,
    darkMode,
}: {
    data: DashboardExchange;
    darkMode: boolean;
}) {

    const { t, date, status } = useLocalizedFormatting();

    return (

        <Panel
            title={t('dashboard.exchange')}
            icon={<ArrowLeftRight size={22} />}
            href="/exchange"
            darkMode={darkMode}
        >

            <div className="grid gap-3 sm:grid-cols-3">

                <Metric
                    name={t('dashboard.todayTransactions')}
                    value={data.transaction_count}
                />

                <Metric
                    name={t('dashboard.buyTransactions')}
                    value={data.buy_count}
                />

                <Metric
                    name={t('dashboard.sellTransactions')}
                    value={data.sell_count}
                />

            </div>

            <DataTable
                title={t('dashboard.currencyPairs')}
                headers={[t('dashboard.direction'), t('dashboard.transactions'), t('dashboard.baseAmount'), t('dashboard.quoteAmount')]}
                empty={t('dashboard.noExchange')}
                rows={data.currency_pairs.map(item => [

                    status(item.transaction_type),

                    item.transaction_count,

                    money(item.total_base_amount, item.base_currency),

                    money(item.total_quote_amount, item.quote_currency),
                ])}
            />

            <DataTable
                title={t('dashboard.recentExchange')}
                headers={[t('dashboard.date'), t('dashboard.direction'), t('dashboard.baseAmount'), t('dashboard.quoteAmount')]}
                rows={data.recent_activity.map(item => [

                    date(item.business_date),

                    status(item.transaction_type),

                    money(item.base_amount, item.base_currency__code),

                    money(item.quote_amount, item.quote_currency__code),
                ])}
            />

        </Panel>

    );
}


function RemittanceSection({
    data,
    darkMode,
}: {
    data: DashboardRemittances;
    darkMode: boolean;
}) {

    const { t, date, status } = useLocalizedFormatting();

    return (

        <Panel
            title={t('dashboard.remittances')}
            icon={<Send size={22} />}
            href="/remittances"
            darkMode={darkMode}
        >

            <div className="grid gap-3 sm:grid-cols-2">

                <Metric
                    name={t('dashboard.todayRegistrations')}
                    value={data.daily_registration_count}
                />

                <Metric
                    name={t('dashboard.outstanding')}
                    value={data.outstanding_count}
                />

            </div>

            <DataTable
                title={t('dashboard.registrationStatus')}
                headers={[t('dashboard.direction'), t('dashboard.status'), t('dashboard.count'), t('dashboard.principal')]}
                empty={t('dashboard.noRegistrations')}
                rows={data.daily_activity.map(item => [

                    status(item.direction),

                    status(item.status),

                    item.remittance_count,

                    money(item.total_amount, item.currency),
                ])}
            />

            <DataTable
                title={t('dashboard.outstanding')}
                headers={[t('dashboard.direction'), t('dashboard.count'), t('dashboard.principal')]}
                empty={t('dashboard.noOutstanding')}
                rows={data.outstanding.map(item => [

                    status(item.direction),

                    item.remittance_count,

                    money(item.total_amount, item.currency),
                ])}
            />

            <DataTable
                title={t('dashboard.recentRemittances')}
                headers={[t('dashboard.date'), t('dashboard.number'), t('dashboard.direction'), t('dashboard.status'), t('dashboard.amount')]}
                rows={data.recent_activity.map(item => [

                    date(item.business_date),

                    item.number,

                    status(item.direction),

                    status(item.status),

                    money(item.amount, item.currency__code),
                ])}
            />

        </Panel>

    );
}


function CounterpartySection({
    title,
    data,
    darkMode,
    href,
    icon,
}: {
    title: string;
    data: DashboardCounterparties;
    darkMode: boolean;
    href: string;
    icon: ReactNode;
}) {

    const { t } = useLocalizedFormatting();

    return (

        <Panel
            title={title}
            icon={icon}
            href={href}
            darkMode={darkMode}
        >

            <DataTable
                title={t('dashboard.counterpartyBalances')}
                headers={[t('dashboard.currency'), t('dashboard.receivable'), t('dashboard.payable'), t('dashboard.netBalance')]}
                empty={t('dashboard.noCounterparties')}
                rows={data.currencies.map(item => [

                    item.currency,

                    formatDashboardMoney(item.total_receivable),

                    formatDashboardMoney(item.total_payable),

                    <strong dir="ltr" className="tabular-nums">
                        {formatDashboardMoney(item.net_balance)}
                    </strong>,
                ])}
            />

            <p className="mt-3 text-xs opacity-70">
                {t('dashboard.netBalanceExplanation')}
            </p>

        </Panel>

    );
}


function FinancialSection({
    data,
    darkMode,
}: {
    data: DashboardFinancial;
    darkMode: boolean;
}) {

    const { t } = useLocalizedFormatting();

    return (

        <Panel
            title={t('dashboard.financialPerformance')}
            icon={<ChartColumn size={22} />}
            href="/reports"
            darkMode={darkMode}
        >

            <div
                role="status"
                className={`mb-4 rounded-lg border p-3 text-sm ${
                    data.is_balanced
                        ? 'border-emerald-500/30 bg-emerald-500/10'
                        : 'border-red-500/30 bg-red-500/10'
                }`}
            >

                {data.is_balanced
                    ? t('dashboard.allBalanced')
                    : t('dashboard.imbalanceWarning')}

            </div>

            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">

                {data.currencies.map(item => (

                    <div
                        key={item.currency}
                        className="rounded-xl border border-slate-500/25 p-4"
                    >

                        <div className="flex items-center justify-between gap-2">

                            <h3 className="font-bold">
                                {item.currency}
                            </h3>

                            {!item.currency_is_active && (
                                <span className="text-xs opacity-70">
                                    {t('status.inactive')}
                                </span>
                            )}

                        </div>

                        <p className="mt-4 text-sm opacity-70">
                            {t('dashboard.netProfit')}
                        </p>

                        <p className={`my-1 break-words text-xl font-bold tabular-nums ${
                            item.net_profit.startsWith('-')
                                ? 'text-red-500'
                                : ''
                        }`}>

                            <bdi dir="ltr">{formatDashboardMoney(item.net_profit)}</bdi>

                        </p>

                        <div className="mt-4 space-y-2 border-t border-slate-500/20 pt-3 text-sm">

                            <div className="flex flex-wrap justify-between gap-2">
                                <span className="opacity-70">{t('dashboard.revenue')}</span>
                                <strong>
                                    {formatDashboardMoney(item.total_revenue)}
                                </strong>
                            </div>

                            <div className="flex flex-wrap justify-between gap-2">
                                <span className="opacity-70">{t('dashboard.expenses')}</span>
                                <strong>
                                    {formatDashboardMoney(item.total_expenses)}
                                </strong>
                            </div>

                        </div>

                    </div>

                ))}

            </div>

            <DataTable
                title={t('dashboard.cashReconciliation')}
                headers={[t('dashboard.currency'), t('dashboard.opening'), t('dashboard.debit'), t('dashboard.credit'), t('dashboard.closing'), t('dashboard.status')]}
                rows={data.currencies.map(item => [

                    item.currency,

                    formatDashboardMoney(item.opening_cash),

                    formatDashboardMoney(item.cash_debit),

                    formatDashboardMoney(item.cash_credit),

                    formatDashboardMoney(item.closing_cash),

                    item.is_balanced ? t('status.balanced') : t('status.unbalanced'),
                ])}
            />

        </Panel>

    );
}


function DashboardContent({
    data,
    darkMode,
    role,
}: {
    data: DashboardResponse;
    darkMode: boolean;
    role: UserRole;
}) {

    const { t, date, dateTime } = useLocalizedFormatting();

    const sections = data.sections;

    const treasury = canAccessModule(role, 'treasury')
        ? sections.treasury
        : undefined;

    const exchange = canAccessModule(role, 'exchange')
        ? sections.exchange
        : undefined;

    const remittances = canAccessModule(role, 'remittances')
        ? sections.remittances
        : undefined;

    const customers = canAccessModule(role, 'customers')
        ? sections.customers
        : undefined;

    const partners = canAccessModule(role, 'partners')
        ? sections.partners
        : undefined;

    const financial = canAccessModule(role, 'reports')
        ? sections.financial
        : undefined;

    const trend = canAccessModule(role, 'reports')
        ? sections.financial_trend
        : undefined;

    const hasSections = Boolean(
        treasury
        || exchange
        || remittances
        || customers
        || partners
        || financial
        || trend,
    );

    return (

        <div className="space-y-5">

            <div className="flex flex-wrap justify-between gap-2 text-sm opacity-70">

                <span>
                    {t('dashboard.businessDate', { date: date(data.business_date) })}
                </span>

                <span>
                    {t('dashboard.updated', { date: dateTime(data.generated_at) })}
                </span>

            </div>

            {!hasSections && (

                <p className="rounded-xl border border-slate-500/30 p-6">

                    {t('dashboard.noPermission')}

                </p>

            )}

            {treasury && (
                <TreasurySection
                    data={treasury}
                    darkMode={darkMode}
                />
            )}

            {financial && (
                <FinancialSection
                    data={financial}
                    darkMode={darkMode}
                />
            )}

            {trend && (

                <Panel
                    title={t('dashboard.trend')}
                    icon={<ChartColumn size={22} />}
                    darkMode={darkMode}
                >

                    <FinancialTrendChart
                        report={trend}
                        darkMode={darkMode}
                    />

                </Panel>

            )}

            <div className="grid gap-5 2xl:grid-cols-2">

                {exchange && (
                    <ExchangeSection
                        data={exchange}
                        darkMode={darkMode}
                    />
                )}

                {remittances && (
                    <RemittanceSection
                        data={remittances}
                        darkMode={darkMode}
                    />
                )}

                {customers && (
                    <CounterpartySection
                        title={t('dashboard.customers')}
                        data={customers}
                        darkMode={darkMode}
                        href="/customers"
                        icon={<Users size={22} />}
                    />
                )}

                {partners && (
                    <CounterpartySection
                        title={t('dashboard.partners')}
                        data={partners}
                        darkMode={darkMode}
                        href="/partners"
                        icon={<Handshake size={22} />}
                    />
                )}

            </div>

        </div>

    );
}



function dashboardErrorKey(error: unknown): string {

    if (axios.isAxiosError(error)) {

        const status = error.response?.status;

        if (status === 401 || status === 403) {

            return 'dashboard.error.permission';
        }

        if (status === 503) {

            return 'dashboard.error.busy';
        }

        if (!error.response) {

            return 'dashboard.error.network';
        }
    }

    return 'dashboard.error.generic';
}

export default function DashboardPage() {

    const { t, direction } = useLocalizedFormatting();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { user } = useAuth();

    const query = useDashboard();

    if (!user || !user.is_active) {

        return (
            <p role="alert">
                {t('dashboard.unavailable')}
            </p>
        );
    }

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    return (

        <div
            dir={direction}
            className="space-y-5"
        >

            <header className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border p-5 ${panelClass}`}>

                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-3 text-primary">
                        <LayoutDashboard size={30} />
                    </div>

                    <div>

                        <h1 className="text-2xl font-bold">
                            {t('dashboard.title')}
                        </h1>

                        <p className="mt-1 text-sm opacity-70">
                            {t('dashboard.description')}
                        </p>

                    </div>

                </div>

                <button
                    type="button"
                    disabled={query.isFetching}
                    onClick={() => void query.refetch()}
                    className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-blue-700 disabled:opacity-50"
                >

                    <RefreshCw
                        size={17}
                        className={query.isFetching ? 'animate-spin' : ''}
                    />

                    {query.isFetching ? t('dashboard.refreshing') : t('dashboard.refresh')}

                </button>

            </header>

            {query.isError ? (

                <div
                    role="alert"
                    className="rounded-xl border border-red-500/30 bg-red-500/10 p-5"
                >

                    <h2 className="font-semibold">
                        {t('dashboard.loadError')}
                    </h2>

                    <p className="mt-2 text-sm">
                        {t(dashboardErrorKey(query.error))}
                    </p>

                </div>

            ) : !query.data ? (

                <div
                    role="status"
                    className={`rounded-2xl border p-10 text-center ${panelClass}`}
                >

                    {t('dashboard.loading')}

                </div>

            ) : (

                <DashboardContent
                    key={`${user.id}-${user.role}`}
                    data={query.data}
                    role={user.role}
                    darkMode={darkMode}
                />

            )}

        </div>

    );
}

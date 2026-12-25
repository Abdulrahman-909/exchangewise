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

import { getApiErrorMessage } from '../../lib/apiErrors';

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


function label(value: string): string {

    return value
        .replaceAll('_', ' ')
        .replace(/^./, character => character.toUpperCase());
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
                        Open {title}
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
                {value}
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
    empty = 'No records available.',
}: {
    title: string;
    headers: string[];
    rows: ReactNode[][];
    empty?: string;
}) {

    return (

        <div className="mt-5 space-y-3">

            <h3 className="font-semibold">
                {title}
            </h3>

            {rows.length === 0 ? (

                <p className="rounded-lg border border-dashed border-slate-500/30 p-4 text-sm opacity-70">
                    {empty}
                </p>

            ) : (

                <div className="overflow-x-auto">

                    <table
                        aria-label={title}
                        className="w-full text-left text-sm tabular-nums"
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
                                            {value}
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

    return (

        <Panel
            title="Treasury"
            icon={<Wallet size={22} />}
            href="/treasury"
            darkMode={darkMode}
        >

            <h3 className="mb-3 text-sm font-semibold">
                Cash register ledger balances
            </h3>

            {data.currencies.length === 0 ? (

                <p className="text-sm opacity-70">
                    No cash register accounts configured.
                </p>

            ) : (

                <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">

                    {data.currencies.map(item => (

                        <Metric
                            key={item.currency}
                            name={item.currency}
                            value={formatDashboardMoney(item.balance)}
                            currency={`${item.account_count} register account(s)`}
                        />

                    ))}

                </div>

            )}

            <div className="mt-5 grid gap-3 sm:grid-cols-3">

                <Metric
                    name="Open sessions"
                    value={data.open_session_count}
                />

                <Metric
                    name="Opened today and still open"
                    value={data.today_open_session_count}
                />

                <Metric
                    name="Today's closed sessions"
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
                        {data.earlier_open_session_count} cash session(s)
                        from earlier business dates remain open.
                    </span>

                </div>

            )}

            <p className="mt-3 text-xs opacity-70">
                Ledger balances do not represent physical cash counts.
            </p>

            <DataTable
                title="Recent treasury movements"
                headers={['Date', 'Type', 'Amount', 'Reference']}
                rows={data.recent_activity.map(item => [

                    item.transaction_date,

                    label(item.transaction_type),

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

    return (

        <Panel
            title="Currency Exchange"
            icon={<ArrowLeftRight size={22} />}
            href="/exchange"
            darkMode={darkMode}
        >

            <div className="grid gap-3 sm:grid-cols-3">

                <Metric
                    name="Today's transactions"
                    value={data.transaction_count}
                />

                <Metric
                    name="Buy transactions"
                    value={data.buy_count}
                />

                <Metric
                    name="Sell transactions"
                    value={data.sell_count}
                />

            </div>

            <DataTable
                title="Today's currency pairs"
                headers={['Direction', 'Transactions', 'Base amount', 'Quote amount']}
                empty="No exchange transactions today."
                rows={data.currency_pairs.map(item => [

                    label(item.transaction_type),

                    item.transaction_count,

                    money(item.total_base_amount, item.base_currency),

                    money(item.total_quote_amount, item.quote_currency),
                ])}
            />

            <DataTable
                title="Recent exchange transactions"
                headers={['Date', 'Direction', 'Base amount', 'Quote amount']}
                rows={data.recent_activity.map(item => [

                    item.business_date,

                    label(item.transaction_type),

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

    return (

        <Panel
            title="Remittances"
            icon={<Send size={22} />}
            href="/remittances"
            darkMode={darkMode}
        >

            <div className="grid gap-3 sm:grid-cols-2">

                <Metric
                    name="Today's registrations"
                    value={data.daily_registration_count}
                />

                <Metric
                    name="Outstanding remittances"
                    value={data.outstanding_count}
                />

            </div>

            <DataTable
                title="Today's registrations by current status"
                headers={['Direction', 'Status', 'Count', 'Principal amount']}
                empty="No remittances registered today."
                rows={data.daily_activity.map(item => [

                    label(item.direction),

                    label(item.status),

                    item.remittance_count,

                    money(item.total_amount, item.currency),
                ])}
            />

            <DataTable
                title="Outstanding remittances"
                headers={['Direction', 'Count', 'Principal amount']}
                empty="No outstanding remittances."
                rows={data.outstanding.map(item => [

                    label(item.direction),

                    item.remittance_count,

                    money(item.total_amount, item.currency),
                ])}
            />

            <DataTable
                title="Recent remittance registrations"
                headers={['Date', 'Number', 'Direction', 'Status', 'Amount']}
                rows={data.recent_activity.map(item => [

                    item.business_date,

                    item.number,

                    label(item.direction),

                    label(item.status),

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

    return (

        <Panel
            title={title}
            icon={icon}
            href={href}
            darkMode={darkMode}
        >

            <DataTable
                title="Ledger balances by currency"
                headers={['Currency', 'Receivable', 'Payable', 'Net balance']}
                empty="No counterparty accounts configured."
                rows={data.currencies.map(item => [

                    item.currency,

                    formatDashboardMoney(item.total_receivable),

                    formatDashboardMoney(item.total_payable),

                    <strong className="tabular-nums">
                        {formatDashboardMoney(item.net_balance)}
                    </strong>,
                ])}
            />

            <p className="mt-3 text-xs opacity-70">
                Net balance = receivable minus payable.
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

    return (

        <Panel
            title="Daily Financial Performance"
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
                    ? 'All reported currencies are balanced.'
                    : 'Attention: accounting reconciliation difference detected.'}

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
                                    Inactive
                                </span>
                            )}

                        </div>

                        <p className="mt-4 text-sm opacity-70">
                            Net profit
                        </p>

                        <p className={`my-1 break-words text-xl font-bold tabular-nums ${
                            item.net_profit.startsWith('-')
                                ? 'text-red-500'
                                : ''
                        }`}>

                            {formatDashboardMoney(item.net_profit)}

                        </p>

                        <div className="mt-4 space-y-2 border-t border-slate-500/20 pt-3 text-sm">

                            <div className="flex flex-wrap justify-between gap-2">
                                <span className="opacity-70">Revenue</span>
                                <strong>
                                    {formatDashboardMoney(item.total_revenue)}
                                </strong>
                            </div>

                            <div className="flex flex-wrap justify-between gap-2">
                                <span className="opacity-70">Expenses</span>
                                <strong>
                                    {formatDashboardMoney(item.total_expenses)}
                                </strong>
                            </div>

                        </div>

                    </div>

                ))}

            </div>

            <DataTable
                title="Daily cash ledger reconciliation"
                headers={['Currency', 'Opening', 'Debit', 'Credit', 'Closing', 'Status']}
                rows={data.currencies.map(item => [

                    item.currency,

                    formatDashboardMoney(item.opening_cash),

                    formatDashboardMoney(item.cash_debit),

                    formatDashboardMoney(item.cash_credit),

                    formatDashboardMoney(item.closing_cash),

                    item.is_balanced ? 'Balanced' : 'Unbalanced',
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
                    Business date: {data.business_date}
                </span>

                <span>
                    Updated: {new Date(data.generated_at).toLocaleString()}
                </span>

            </div>

            {!hasSections && (

                <p className="rounded-xl border border-slate-500/30 p-6">

                    Your account does not have access to
                    financial dashboard information.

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
                    title="Seven-Day Financial Trend"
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
                        title="Customers"
                        data={customers}
                        darkMode={darkMode}
                        href="/customers"
                        icon={<Users size={22} />}
                    />
                )}

                {partners && (
                    <CounterpartySection
                        title="Partners"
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


export default function DashboardPage() {

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { user } = useAuth();

    const query = useDashboard();

    if (!user || !user.is_active) {

        return (
            <p role="alert">
                Dashboard access is unavailable.
            </p>
        );
    }

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    return (

        <div
            dir="ltr"
            className="space-y-5"
        >

            <header className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border p-5 ${panelClass}`}>

                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-3 text-primary">
                        <LayoutDashboard size={30} />
                    </div>

                    <div>

                        <h1 className="text-2xl font-bold">
                            Business Dashboard
                        </h1>

                        <p className="mt-1 text-sm opacity-70">
                            Today's financial position and operational activity.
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

                    {query.isFetching ? 'Refreshing...' : 'Refresh dashboard'}

                </button>

            </header>

            {query.isError ? (

                <div
                    role="alert"
                    className="rounded-xl border border-red-500/30 bg-red-500/10 p-5"
                >

                    <h2 className="font-semibold">
                        Unable to load dashboard
                    </h2>

                    <p className="mt-2 text-sm">
                        {getApiErrorMessage(query.error)}
                    </p>

                </div>

            ) : !query.data ? (

                <div
                    role="status"
                    className={`rounded-2xl border p-10 text-center ${panelClass}`}
                >

                    Loading dashboard...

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

import type { ReactNode } from 'react';

import { formatMoney } from '../../../lib/treasuryMoney';

import type {
    FinancialReport,
    CurrencyReport,
    TrialBalanceCurrency,
    ProfitLossCurrency,
    BalanceSheetCurrency,
    DailyReportCurrency,
} from '../../../types/reports';


import { reportTitles } from '../reportTitles';


type Metric = [string, string];


function Metrics({
    values,
    currency,
}: {
    values: Metric[];
    currency: string;
}) {

    return (

        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">

            {values.map(([label, amount]) => (

                <div
                    key={label}
                    className="rounded-xl border border-slate-500/30 p-4"
                >

                    <p className="text-sm opacity-70">
                        {label}
                    </p>

                    <p className="mt-2 break-words text-xl font-bold tabular-nums">
                        {formatMoney(amount)}
                    </p>

                    <p className="text-sm opacity-70">
                        {currency}
                    </p>

                </div>

            ))}

        </div>

    );
}


function Reconciliation({
    balanced,
    difference,
    currency,
}: {
    balanced: boolean;
    difference: string;
    currency: string;
}) {

    return (

        <div className={`rounded-lg border p-3 ${
            balanced
                ? 'border-emerald-500/40 text-emerald-500'
                : 'border-red-500/40 text-red-500'
        }`}>

            <p className="font-semibold">
                {balanced ? 'Balanced' : 'Out of balance'}
            </p>

            <p className="mt-1 text-sm">
                Difference: {formatMoney(difference)} {currency}
            </p>

        </div>

    );
}


function ReportTable({
    title,
    headers,
    rows,
}: {
    title: string;
    headers: string[];
    rows: {
        id: number;
        cells: string[];
    }[];
}) {

    return (

        <div className="space-y-3">

            <h4 className="font-semibold">
                {title}
            </h4>

            <div className="overflow-x-auto">

                <table className="w-full text-left text-sm">

                    <thead>

                        <tr className="border-b border-slate-500/30">

                            {headers.map(header => (

                                <th
                                    key={header}
                                    scope="col"
                                    className="whitespace-nowrap p-3"
                                >
                                    {header}
                                </th>

                            ))}

                        </tr>

                    </thead>

                    <tbody>

                        {rows.map(row => (

                            <tr
                                key={row.id}
                                className="border-b border-slate-500/20"
                            >

                                {row.cells.map((cell, index) => (

                                    <td
                                        key={index}
                                        className="whitespace-nowrap p-3 tabular-nums"
                                    >
                                        {cell}
                                    </td>

                                ))}

                            </tr>

                        ))}

                        {!rows.length && (

                            <tr>

                                <td
                                    colSpan={headers.length}
                                    className="p-6 text-center opacity-70"
                                >
                                    No matching accounts.
                                </td>

                            </tr>

                        )}

                    </tbody>

                </table>

            </div>

        </div>

    );
}


function CurrencySection({
    report,
    children,
}: {
    report: CurrencyReport;
    children: ReactNode;
}) {

    return (

        <section className="space-y-5 rounded-xl border border-slate-500/30 p-5">

            <div>

                <h3 className="text-xl font-bold">
                    {report.currency} - {report.currency_name}
                </h3>

                {!report.currency_is_active && (

                    <p className="mt-1 text-sm text-amber-500">
                        Inactive currency - historical reporting
                    </p>

                )}

            </div>

            {children}

        </section>

    );
}


function TrialBalanceSection({
    report,
}: {
    report: TrialBalanceCurrency;
}) {

    return (

        <CurrencySection report={report}>

            <Metrics
                currency={report.currency}
                values={[
                    ['Total posted debits', report.total_posted_debit],
                    ['Total posted credits', report.total_posted_credit],
                    ['Total debit balance', report.total_debit_balance],
                    ['Total credit balance', report.total_credit_balance],
                ]}
            />

            <Reconciliation
                balanced={report.is_balanced}
                difference={report.difference}
                currency={report.currency}
            />

            <ReportTable
                title={`Trial balance accounts (${report.account_count})`}
                headers={[
                    'Code',
                    'Account',
                    'Type',
                    'Total debit',
                    'Total credit',
                    'Debit balance',
                    'Credit balance',
                ]}
                rows={report.accounts.map(account => ({
                    id: account.account_id,
                    cells: [
                        account.account_code,
                        account.account_name,
                        account.account_type,
                        formatMoney(account.total_debit),
                        formatMoney(account.total_credit),
                        formatMoney(account.debit_balance),
                        formatMoney(account.credit_balance),
                    ],
                }))}
            />

        </CurrencySection>

    );
}


function ProfitLossSection({
    report,
}: {
    report: ProfitLossCurrency;
}) {

    return (

        <CurrencySection report={report}>

            <Metrics
                currency={report.currency}
                values={[
                    ['Total revenue', report.total_revenue],
                    ['Total expenses', report.total_expenses],
                    ['Net profit', report.net_profit],
                ]}
            />

            <p className={`rounded-lg border p-3 font-semibold ${
                report.result === 'profit'
                    ? 'border-emerald-500/40 text-emerald-500'
                    : report.result === 'loss'
                        ? 'border-red-500/40 text-red-500'
                        : 'border-slate-500/40'
            }`}>

                {report.result === 'profit'
                    ? 'Profit'
                    : report.result === 'loss'
                        ? 'Loss'
                        : 'Break-even'}

            </p>

            {[
                {
                    title: 'Revenue accounts',
                    accounts: report.revenue_accounts,
                },
                {
                    title: 'Expense accounts',
                    accounts: report.expense_accounts,
                },
            ].map(section => (

                <ReportTable
                    key={section.title}
                    title={section.title}
                    headers={[
                        'Code',
                        'Account',
                        'Total debit',
                        'Total credit',
                        'Net amount',
                    ]}
                    rows={section.accounts.map(account => ({
                        id: account.account_id,
                        cells: [
                            account.account_code,
                            account.account_name +
                                (!account.is_active ? ' (Inactive)' : ''),
                            formatMoney(account.total_debit),
                            formatMoney(account.total_credit),
                            formatMoney(account.amount),
                        ],
                    }))}
                />

            ))}

        </CurrencySection>

    );
}


function BalanceSheetSection({
    report,
}: {
    report: BalanceSheetCurrency;
}) {

    return (

        <CurrencySection report={report}>

            <Metrics
                currency={report.currency}
                values={[
                    ['Total assets', report.total_assets],
                    ['Total liabilities', report.total_liabilities],
                    ['Recorded equity', report.recorded_equity],
                    ['Unclosed earnings', report.unclosed_earnings],
                    ['Total equity', report.total_equity],
                    ['Liabilities and equity', report.total_liabilities_and_equity],
                ]}
            />

            <Reconciliation
                balanced={report.is_balanced}
                difference={report.difference}
                currency={report.currency}
            />

            {[
                {
                    title: 'Asset accounts',
                    accounts: report.asset_accounts,
                },
                {
                    title: 'Liability accounts',
                    accounts: report.liability_accounts,
                },
                {
                    title: 'Equity accounts',
                    accounts: report.equity_accounts,
                },
            ].map(section => (

                <ReportTable
                    key={section.title}
                    title={section.title}
                    headers={[
                        'Code',
                        'Account',
                        'Normal balance',
                        'Amount',
                    ]}
                    rows={section.accounts.map(account => ({
                        id: account.account_id,
                        cells: [
                            account.account_code,
                            account.account_name,
                            account.normal_balance,
                            formatMoney(account.amount),
                        ],
                    }))}
                />

            ))}

            <h4 className="font-semibold">
                Unclosed earnings breakdown
            </h4>

            <Metrics
                currency={report.currency}
                values={[
                    ['Accumulated revenue', report.accumulated_revenue],
                    ['Accumulated expenses', report.accumulated_expenses],
                    ['Unclosed earnings', report.unclosed_earnings],
                ]}
            />

        </CurrencySection>

    );
}


function DailyReportSection({
    report,
}: {
    report: DailyReportCurrency;
}) {

    return (

        <CurrencySection report={report}>

            <h4 className="font-semibold">
                Daily cash ledger summary
            </h4>

            <Metrics
                currency={report.currency}
                values={[
                    ['Opening cash', report.opening_cash],
                    ['Cash debits', report.cash_debit],
                    ['Cash credits', report.cash_credit],
                    ['Net cash movement', report.net_cash_movement],
                    ['Closing cash', report.closing_cash],
                ]}
            />

            <p className="text-sm opacity-70">
                Cash debits and credits include internal cash transfers.
                These are ledger balances, not physical cash counts.
            </p>

            <h4 className="font-semibold">
                Daily financial performance
            </h4>

            <Metrics
                currency={report.currency}
                values={[
                    ['Total revenue', report.total_revenue],
                    ['Total expenses', report.total_expenses],
                    ['Net profit', report.net_profit],
                    ['Journal debits', report.total_debit],
                    ['Journal credits', report.total_credit],
                ]}
            />

            <Reconciliation
                balanced={report.is_balanced}
                difference={report.difference}
                currency={report.currency}
            />

            <p className="text-sm opacity-70">
                Accounts with daily movements: {report.movement_account_count}
            </p>

            <ReportTable
                title={`Account movements (${report.account_count})`}
                headers={[
                    'Code',
                    'Account',
                    'Opening balance',
                    'Debit',
                    'Credit',
                    'Net movement',
                    'Closing balance',
                ]}
                rows={report.accounts.map(account => ({
                    id: account.account_id,
                    cells: [
                        account.account_code,
                        account.account_name +
                            (account.is_cash ? ' (Cash)' : '') +
                            (!account.is_active ? ' (Inactive)' : ''),
                        formatMoney(account.opening_balance),
                        formatMoney(account.total_debit),
                        formatMoney(account.total_credit),
                        formatMoney(account.net_movement),
                        formatMoney(account.closing_balance),
                    ],
                }))}
            />

        </CurrencySection>

    );
}


export default function ReportDocument({
    report,
}: {
    report: FinancialReport;
}) {

    const period =
        report.report_type === 'profit_and_loss'
            ? `${report.date_from} to ${report.date_to}`
            : report.report_type === 'daily_financial_report'
                ? report.report_date
                : `As of ${report.as_of}`;

    let content: ReactNode;

    switch (report.report_type) {

        case 'trial_balance':

            content = report.currencies.map(currency => (

                <TrialBalanceSection
                    key={currency.currency}
                    report={currency}
                />

            ));

            break;

        case 'profit_and_loss':

            content = report.currencies.map(currency => (

                <ProfitLossSection
                    key={currency.currency}
                    report={currency}
                />

            ));

            break;

        case 'balance_sheet':

            content = report.currencies.map(currency => (

                <BalanceSheetSection
                    key={currency.currency}
                    report={currency}
                />

            ));

            break;

        case 'daily_financial_report':

            content = report.currencies.map(currency => (

                <DailyReportSection
                    key={currency.currency}
                    report={currency}
                />

            ));

            break;
    }

    return (

        <article className="space-y-5" id="financial-report-document">

            <header className="space-y-2 border-b border-slate-500/30 pb-4">

                <h2 className="text-2xl font-bold">
                    {reportTitles[report.report_type]}
                </h2>

                <p className="text-sm opacity-70">
                    Reporting period: {period}
                </p>

                <p className="text-sm opacity-70">
                    Currency: {report.currency_code ?? 'All currencies'}
                </p>

                <p className="text-sm opacity-70">
                    Unused accounts: {report.include_empty ? 'Included' : 'Excluded'}
                </p>

            </header>

            {report.currency_count > 1 && (

                <p className="text-sm opacity-70">
                    Amounts are reported separately in their original currencies.
                    No currency conversion has been applied.
                </p>

            )}

            {'is_balanced' in report && (

                <p className={`font-semibold ${
                    report.is_balanced
                        ? 'text-emerald-500'
                        : 'text-red-500'
                }`}>

                    {report.is_balanced
                        ? 'All reported currencies are balanced.'
                        : 'An accounting difference requires review.'}

                </p>

            )}

            {report.currencies.length === 0 && (

                <p>No currencies available for this report.</p>

            )}

            {content}

        </article>

    );
}

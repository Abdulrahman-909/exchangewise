import { useLocalizedFormatting } from '../../../i18n/useLocalizedFormatting';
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

    const { t } = useLocalizedFormatting();

    return (

        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">

            {values.map(([label, amount]) => (

                <div
                    key={label}
                    className="rounded-xl border border-slate-500/30 p-4"
                >

                    <p className="text-sm opacity-70">
                        {t(label)}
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

    const { t } = useLocalizedFormatting();

    return (

        <div className={`rounded-lg border p-3 ${
            balanced
                ? 'border-emerald-500/40 text-emerald-500'
                : 'border-red-500/40 text-red-500'
        }`}>

            <p className="font-semibold">
                {balanced
                    ? t('reports.document.balanced')
                    : t('reports.document.unbalanced')}
            </p>

            <p className="mt-1 text-sm">
                {t('reports.document.difference', {
                    amount: formatMoney(difference),
                    currency,
                })}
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

    const { t } = useLocalizedFormatting();

    return (

        <div className="space-y-3">

            <h4 className="font-semibold">
                {title}
            </h4>

            <div className="overflow-x-auto">

                <table className="w-full text-start text-sm">

                    <thead>

                        <tr className="border-b border-slate-500/30">

                            {headers.map(header => (

                                <th
                                    key={header}
                                    scope="col"
                                    className="whitespace-nowrap p-3"
                                >
                                    {t(header)}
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
                                    {t('reports.document.emptyAccounts')}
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

    const {
        t,
        currencyName,
    } = useLocalizedFormatting();

    return (

        <section className="space-y-5 rounded-xl border border-slate-500/30 p-5">

            <div>

                <h3 className="text-xl font-bold">
                    {report.currency} - {currencyName(report.currency, report.currency_name)}
                </h3>

                {!report.currency_is_active && (

                    <p className="mt-1 text-sm text-amber-500">
                        {t('reports.document.inactiveCurrency')}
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

    const { t } = useLocalizedFormatting();

    return (

        <CurrencySection report={report}>

            <Metrics
                currency={report.currency}
                values={[
                    ['reports.document.totalPostedDebit', report.total_posted_debit],
                    ['reports.document.totalPostedCredit', report.total_posted_credit],
                    ['reports.document.totalDebitBalance', report.total_debit_balance],
                    ['reports.document.totalCreditBalance', report.total_credit_balance],
                ]}
            />

            <Reconciliation
                balanced={report.is_balanced}
                difference={report.difference}
                currency={report.currency}
            />

            <ReportTable
                title={t('reports.document.trialAccounts', {
                    count: report.account_count,
                })}
                headers={[
                    'reports.document.code',
                    'reports.document.account',
                    'reports.document.type',
                    'reports.document.totalDebit',
                    'reports.document.totalCredit',
                    'reports.document.debitBalance',
                    'reports.document.creditBalance',
                ]}
                rows={report.accounts.map(account => ({
                    id: account.account_id,
                    cells: [
                        account.account_code,
                        account.account_name,
                        t('accounting.accounts.type.' + account.account_type, {
                            defaultValue: account.account_type,
                        }),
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

    const { t } = useLocalizedFormatting();

    return (

        <CurrencySection report={report}>

            <Metrics
                currency={report.currency}
                values={[
                    ['reports.document.totalRevenue', report.total_revenue],
                    ['reports.document.totalExpenses', report.total_expenses],
                    ['reports.document.netProfit', report.net_profit],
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
                    ? t('reports.document.profit')
                    : report.result === 'loss'
                        ? t('reports.document.loss')
                        : t('reports.document.breakEven')}

            </p>

            {[
                {
                    title: 'reports.document.revenueAccounts',
                    accounts: report.revenue_accounts,
                },
                {
                    title: 'reports.document.expenseAccounts',
                    accounts: report.expense_accounts,
                },
            ].map(section => (

                <ReportTable
                    key={section.title}
                    title={t(section.title)}
                    headers={[
                        'reports.document.code',
                        'reports.document.account',
                        'reports.document.totalDebit',
                        'reports.document.totalCredit',
                        'reports.document.netAmount',
                    ]}
                    rows={section.accounts.map(account => ({
                        id: account.account_id,
                        cells: [
                            account.account_code,
                            account.account_name +
                                (!account.is_active ? ' (' + t('reports.document.inactive') + ')' : ''),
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

    const { t } = useLocalizedFormatting();

    return (

        <CurrencySection report={report}>

            <Metrics
                currency={report.currency}
                values={[
                    ['reports.document.totalAssets', report.total_assets],
                    ['reports.document.totalLiabilities', report.total_liabilities],
                    ['reports.document.recordedEquity', report.recorded_equity],
                    ['reports.document.unclosedEarnings', report.unclosed_earnings],
                    ['reports.document.totalEquity', report.total_equity],
                    ['reports.document.liabilitiesEquity', report.total_liabilities_and_equity],
                ]}
            />

            <Reconciliation
                balanced={report.is_balanced}
                difference={report.difference}
                currency={report.currency}
            />

            {[
                {
                    title: 'reports.document.assetAccounts',
                    accounts: report.asset_accounts,
                },
                {
                    title: 'reports.document.liabilityAccounts',
                    accounts: report.liability_accounts,
                },
                {
                    title: 'reports.document.equityAccounts',
                    accounts: report.equity_accounts,
                },
            ].map(section => (

                <ReportTable
                    key={section.title}
                    title={t(section.title)}
                    headers={[
                        'reports.document.code',
                        'reports.document.account',
                        'reports.document.normalBalance',
                        'reports.document.amount',
                    ]}
                    rows={section.accounts.map(account => ({
                        id: account.account_id,
                        cells: [
                            account.account_code,
                            account.account_name,
                            t('accounting.accounts.side.' + account.normal_balance, {
                                defaultValue: account.normal_balance,
                            }),
                            formatMoney(account.amount),
                        ],
                    }))}
                />

            ))}

            <h4 className="font-semibold">
                {t('reports.document.unclosedBreakdown')}
            </h4>

            <Metrics
                currency={report.currency}
                values={[
                    ['reports.document.accumulatedRevenue', report.accumulated_revenue],
                    ['reports.document.accumulatedExpenses', report.accumulated_expenses],
                    ['reports.document.unclosedEarnings', report.unclosed_earnings],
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

    const { t } = useLocalizedFormatting();

    return (

        <CurrencySection report={report}>

            <h4 className="font-semibold">
                {t('reports.document.dailyCashSummary')}
            </h4>

            <Metrics
                currency={report.currency}
                values={[
                    ['reports.document.openingCash', report.opening_cash],
                    ['reports.document.cashDebits', report.cash_debit],
                    ['reports.document.cashCredits', report.cash_credit],
                    ['reports.document.netCashMovement', report.net_cash_movement],
                    ['reports.document.closingCash', report.closing_cash],
                ]}
            />

            <p className="text-sm opacity-70">
                {t('reports.document.cashExplanation')}
            </p>

            <h4 className="font-semibold">
                {t('reports.document.dailyPerformance')}
            </h4>

            <Metrics
                currency={report.currency}
                values={[
                    ['reports.document.totalRevenue', report.total_revenue],
                    ['reports.document.totalExpenses', report.total_expenses],
                    ['reports.document.netProfit', report.net_profit],
                    ['reports.document.journalDebits', report.total_debit],
                    ['reports.document.journalCredits', report.total_credit],
                ]}
            />

            <Reconciliation
                balanced={report.is_balanced}
                difference={report.difference}
                currency={report.currency}
            />

            <p className="text-sm opacity-70">
                {t('reports.document.movementCount', {
                    count: report.movement_account_count,
                })}
            </p>

            <ReportTable
                title={t('reports.document.accountMovements', {
                    count: report.account_count,
                })}
                headers={[
                    'reports.document.code',
                    'reports.document.account',
                    'reports.document.openingBalance',
                    'reports.document.debit',
                    'reports.document.credit',
                    'reports.document.netMovement',
                    'reports.document.closingBalance',
                ]}
                rows={report.accounts.map(account => ({
                    id: account.account_id,
                    cells: [
                        account.account_code,
                        account.account_name +
                            (account.is_cash ? ' (' + t('reports.document.cash') + ')' : '') +
                            (!account.is_active ? ' (' + t('reports.document.inactive') + ')' : ''),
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

    const {
        t,
        language,
        direction,
        date,
    } = useLocalizedFormatting();

    const period =
        report.report_type === 'profit_and_loss'
            ? t('reports.document.periodRange', {
                from: date(report.date_from),
                to: date(report.date_to),
            })
            : report.report_type === 'daily_financial_report'
                ? date(report.report_date)
                : t('reports.document.asOf', {
                    date: date(report.as_of),
                });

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

        <article
            className="space-y-5"
            id="financial-report-document"
            lang={language}
            dir={direction}
        >

            <header className="space-y-2 border-b border-slate-500/30 pb-4">

                <h2 className="text-2xl font-bold">
                    {t('reports.type.' + report.report_type, {
                        defaultValue: reportTitles[report.report_type],
                    })}
                </h2>

                <p className="text-sm opacity-70">
                    {t('reports.document.reportingPeriod', { period })}
                </p>

                <p className="text-sm opacity-70">
                    {t('reports.document.currency', {
                        currency: report.currency_code
                            ?? t('reports.document.allCurrencies'),
                    })}
                </p>

                <p className="text-sm opacity-70">
                    {t('reports.document.unusedAccounts', {
                        status: report.include_empty
                            ? t('reports.document.included')
                            : t('reports.document.excluded'),
                    })}
                </p>

            </header>

            {report.currency_count > 1 && (

                <p className="text-sm opacity-70">
                    {t('reports.document.currencySeparation')}
                </p>

            )}

            {'is_balanced' in report && (

                <p className={`font-semibold ${
                    report.is_balanced
                        ? 'text-emerald-500'
                        : 'text-red-500'
                }`}>

                    {report.is_balanced
                        ? t('reports.document.allBalanced')
                        : t('reports.document.reviewDifference')}

                </p>

            )}

            {report.currencies.length === 0 && (

                <p>{t('reports.document.emptyCurrencies')}</p>

            )}

            {content}

        </article>

    );
}

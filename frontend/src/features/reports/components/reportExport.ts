import type { AppLanguage } from '../../../i18n';

import {
    reportCsvDariHeaders,
    reportCsvDariValues,
} from '../../../i18n/reportExportResources';

import type {
    FinancialReport,
    CurrencyReport,
    ReportAccount,
} from '../../../types/reports';


const columns = [
    ['report', 'Report'],
    ['date_from', 'Date from'],
    ['date_to', 'Date to / as of'],
    ['currency', 'Currency'],
    ['currency_status', 'Currency status'],
    ['include_empty', 'Include unused accounts'],
    ['section', 'Section'],
    ['account_code', 'Account code'],
    ['account_name', 'Account name'],
    ['account_type', 'Account type'],
    ['normal_balance', 'Normal balance'],
    ['opening_balance', 'Opening balance'],
    ['debit', 'Debit'],
    ['credit', 'Credit'],
    ['net_movement', 'Net movement'],
    ['closing_balance', 'Closing balance'],
    ['debit_balance', 'Debit balance'],
    ['credit_balance', 'Credit balance'],
    ['metric', 'Metric'],
    ['amount', 'Amount'],
    ['status', 'Status'],
] as const;


type Column = typeof columns[number][0];

type CsvRow = Partial<Record<Column, string>>;


const localizedColumns = new Set<Column>([
    'report',
    'currency_status',
    'include_empty',
    'section',
    'account_type',
    'normal_balance',
    'metric',
    'status',
]);


function localizeCsvLabel(
    value: string,
    language: AppLanguage,
    labels: Readonly<Record<string, string>>,
): string {

    if (
        language !== 'fa' ||
        !Object.prototype.hasOwnProperty.call(labels, value)
    ) {

        return value;
    }

    return labels[value] ?? value;
}


const moneyColumns = new Set<Column>([
    'opening_balance',
    'debit',
    'credit',
    'net_movement',
    'closing_balance',
    'debit_balance',
    'credit_balance',
    'amount',
]);


function escapeCell(
    value: string,
    money = false,
): string {

    let safeValue = value;

    if (money && value !== '') {

        if (!/^-?\d+(?:\.\d{1,6})?$/.test(value)) {

            throw new Error(
                'Invalid financial amount in report export.',
            );
        }

    } else if (
        /^[\t\r\n]/.test(value) ||
        /^[\s\p{Cc}]*[=+\-@]/u.test(value)
    ) {

        // Prevent spreadsheet formula interpretation
        // in untrusted textual account fields.

        safeValue = "'" + value;
    }

    return `"${safeValue.replace(/"/g, '""')}"`;
}


function reportDates(report: FinancialReport) {

    switch (report.report_type) {

        case 'profit_and_loss':

            return {
                date_from: report.date_from,
                date_to: report.date_to,
            };

        case 'daily_financial_report':

            return {
                date_from: report.report_date,
                date_to: report.report_date,
            };

        default:

            return {
                date_from: '',
                date_to: report.as_of,
            };
    }
}


function accountFields(
    account: ReportAccount,
): CsvRow {

    return {

        account_code: account.account_code,

        account_name: account.account_name,

        account_type: account.account_type,
    };
}


function balanceStatus(
    balanced: boolean,
): string {

    return balanced
        ? 'Balanced'
        : 'Out of balance';
}


export function buildFinancialReportCsv(
    report: FinancialReport,
    language: AppLanguage = 'en',
): string {

    const rows: CsvRow[] = [];

    const metadata: CsvRow = {

        report: report.report_type,

        ...reportDates(report),

        include_empty:
            report.include_empty ? 'Yes' : 'No',
    };


    function currencyFields(
        currency: CurrencyReport,
    ): CsvRow {

        return {

            ...metadata,

            currency: currency.currency,

            currency_status:
                currency.currency_is_active
                    ? 'Active'
                    : 'Inactive',
        };
    }


    function addSummary(
        currency: CurrencyReport,
        metric: string,
        amount: string,
        status = '',
    ) {

        rows.push({

            ...currencyFields(currency),

            section: 'Summary',

            metric,

            amount,

            status,
        });
    }


    function addSummaries(
        currency: CurrencyReport,
        values: [string, string][],
    ) {

        for (const [metric, amount] of values) {

            addSummary(
                currency,
                metric,
                amount,
            );
        }
    }


    switch (report.report_type) {

        case 'trial_balance':

            for (const currency of report.currencies) {

                addSummaries(currency, [
                    ['Total posted debits', currency.total_posted_debit],
                    ['Total posted credits', currency.total_posted_credit],
                    ['Total debit balance', currency.total_debit_balance],
                    ['Total credit balance', currency.total_credit_balance],
                ]);

                addSummary(
                    currency,
                    'Difference',
                    currency.difference,
                    balanceStatus(currency.is_balanced),
                );

                for (const account of currency.accounts) {

                    rows.push({

                        ...currencyFields(currency),

                        ...accountFields(account),

                        section: 'Trial balance accounts',

                        normal_balance:
                            account.normal_balance,

                        debit: account.total_debit,

                        credit: account.total_credit,

                        debit_balance:
                            account.debit_balance,

                        credit_balance:
                            account.credit_balance,
                    });
                }
            }

            break;


        case 'profit_and_loss':

            for (const currency of report.currencies) {

                addSummaries(currency, [
                    ['Total revenue', currency.total_revenue],
                    ['Total expenses', currency.total_expenses],
                ]);

                addSummary(
                    currency,
                    'Net profit',
                    currency.net_profit,
                    currency.result,
                );

                const sections = [

                    {
                        name: 'Revenue accounts',
                        accounts: currency.revenue_accounts,
                    },
                    {
                        name: 'Expense accounts',
                        accounts: currency.expense_accounts,
                    },
                ];

                for (const section of sections) {

                    for (const account of section.accounts) {

                        rows.push({

                            ...currencyFields(currency),

                            ...accountFields(account),

                            section: section.name,

                            debit: account.total_debit,

                            credit: account.total_credit,

                            amount: account.amount,

                            status:
                                account.is_active
                                    ? 'Active'
                                    : 'Inactive',
                        });
                    }
                }
            }

            break;


        case 'balance_sheet':

            for (const currency of report.currencies) {

                addSummaries(currency, [
                    ['Total assets', currency.total_assets],
                    ['Total liabilities', currency.total_liabilities],
                    ['Recorded equity', currency.recorded_equity],
                    ['Accumulated revenue', currency.accumulated_revenue],
                    ['Accumulated expenses', currency.accumulated_expenses],
                    ['Unclosed earnings', currency.unclosed_earnings],
                    ['Total equity', currency.total_equity],
                    ['Liabilities and equity', currency.total_liabilities_and_equity],
                ]);

                addSummary(
                    currency,
                    'Difference',
                    currency.difference,
                    balanceStatus(currency.is_balanced),
                );

                const sections = [

                    {
                        name: 'Asset accounts',
                        accounts: currency.asset_accounts,
                    },
                    {
                        name: 'Liability accounts',
                        accounts: currency.liability_accounts,
                    },
                    {
                        name: 'Equity accounts',
                        accounts: currency.equity_accounts,
                    },
                ];

                for (const section of sections) {

                    for (const account of section.accounts) {

                        rows.push({

                            ...currencyFields(currency),

                            ...accountFields(account),

                            section: section.name,

                            normal_balance:
                                account.normal_balance,

                            amount: account.amount,
                        });
                    }
                }
            }

            break;


        case 'daily_financial_report':

            for (const currency of report.currencies) {

                addSummaries(currency, [
                    ['Opening cash', currency.opening_cash],
                    ['Cash debits', currency.cash_debit],
                    ['Cash credits', currency.cash_credit],
                    ['Net cash movement', currency.net_cash_movement],
                    ['Closing cash', currency.closing_cash],
                    ['Total revenue', currency.total_revenue],
                    ['Total expenses', currency.total_expenses],
                    ['Net profit', currency.net_profit],
                    ['Journal debits', currency.total_debit],
                    ['Journal credits', currency.total_credit],
                ]);

                addSummary(
                    currency,
                    'Difference',
                    currency.difference,
                    balanceStatus(currency.is_balanced),
                );

                for (const account of currency.accounts) {

                    rows.push({

                        ...currencyFields(currency),

                        ...accountFields(account),

                        section: account.is_cash
                            ? 'Cash account movements'
                            : 'Account movements',

                        normal_balance:
                            account.normal_balance,

                        opening_balance:
                            account.opening_balance,

                        debit: account.total_debit,

                        credit: account.total_credit,

                        net_movement:
                            account.net_movement,

                        closing_balance:
                            account.closing_balance,

                        status:
                            account.is_active
                                ? 'Active'
                                : 'Inactive',
                    });
                }
            }

            break;
    }


    if (!rows.length) {

        rows.push({

            ...metadata,

            section: 'Report',

            status: 'No currencies available',
        });
    }


    const header = columns
        .map(([, label]) =>

            escapeCell(
                localizeCsvLabel(
                    label,
                    language,
                    reportCsvDariHeaders,
                ),
            ),

        )
        .join(',');

    const body = rows.map(row =>

        columns.map(([key]) =>

            escapeCell(
                localizedColumns.has(key)
                    ? localizeCsvLabel(
                        row[key] ?? '',
                        language,
                        reportCsvDariValues,
                    )
                    : row[key] ?? '',

                moneyColumns.has(key),
            ),

        ).join(','),
    );

    return [header, ...body].join('\r\n') + '\r\n';
}


export function financialReportFilename(
    report: FinancialReport,
): string {

    const dates = reportDates(report);

    const currency =
        report.currency_code ?? 'ALL';

    const period = dates.date_from

        ? `${dates.date_from}_${dates.date_to}`

        : dates.date_to;

    return (
        `ExchangeWise_${report.report_type}_${currency}_${period}`
    ).replace(/[^a-zA-Z0-9_-]/g, '_');
}


export function downloadFinancialReportCsv(
    report: FinancialReport,
    language: AppLanguage =
        document.documentElement.lang.toLowerCase().startsWith('fa')
            ? 'fa'
            : 'en',
): void {

    const csv = buildFinancialReportCsv(
        report,
        language,
    );

    const blob = new Blob(

        ['\uFEFF', csv],

        {
            type: 'text/csv;charset=utf-8',
        },
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement('a');

    link.href = url;

    link.download =
        `${financialReportFilename(report)}.csv`;

    try {

        document.body.appendChild(link);

        link.click();

    } finally {

        link.remove();

        window.setTimeout(() => {

            URL.revokeObjectURL(url);

        }, 1000);
    }
}


export function printFinancialReport(
    report: FinancialReport,
): void {

    const source = document.getElementById(
        'financial-report-document',
    );

    if (!source) {

        throw new Error(
            'Generate a report before printing.',
        );
    }

    const printWindow = window.open(
        '',
        '_blank',
        'width=1200,height=850',
    );

    if (!printWindow) {

        throw new Error(
            'The print window was blocked. Allow pop-ups and try again.',
        );
    }

    try {

        printWindow.opener = null;

        const printDocument = printWindow.document;

        const language =
            source.getAttribute('lang')
            || document.documentElement.lang
            || 'en';

        const direction =
            source.getAttribute('dir')
            || document.documentElement.dir;

        printDocument.documentElement.lang = language;

        printDocument.documentElement.dir =
            direction === 'rtl' ? 'rtl' : 'ltr';

        printDocument.title =
            financialReportFilename(report);

        const style = printDocument.createElement(
            'style',
        );

        style.textContent = `
            * {
                box-sizing: border-box;
            }

            body {
                margin: 20px;
                background: #ffffff;
                color: #111827;
                font: 12px Tahoma, Arial, sans-serif;
            }

            h1, h2, h3, h4 {
                margin-top: 12px;
                margin-bottom: 8px;
            }

            p {
                margin: 6px 0;
            }

            header {
                border-bottom: 1px solid #d1d5db;
                padding-bottom: 12px;
                margin-bottom: 16px;
            }

            section {
                border: 1px solid #d1d5db;
                border-radius: 6px;
                margin: 16px 0;
                padding: 12px;
            }

            .grid {
                display: grid;
                grid-template-columns:
                    repeat(3, minmax(0, 1fr));
                gap: 8px;
                margin-bottom: 12px;
            }

            .grid > div {
                border: 1px solid #d1d5db;
                border-radius: 5px;
                padding: 9px;
                break-inside: avoid;
            }

            .font-bold,
            .font-semibold {
                font-weight: bold;
            }

            .overflow-x-auto {
                overflow: visible;
            }

            table {
                width: 100%;
                border-collapse: collapse;
                table-layout: auto;
                margin: 10px 0 16px;
                font-size: 10px;
            }

            th, td {
                border: 1px solid #d1d5db;
                padding: 6px;
                text-align: start;
                overflow-wrap: anywhere;
                white-space: normal;
            }

            th {
                background: #f1f5f9;
            }

            tr {
                break-inside: avoid;
            }

            thead {
                display: table-header-group;
            }

            .text-red-500 {
                color: #991b1b;
            }

            .text-emerald-500 {
                color: #166534;
            }

            .text-amber-500 {
                color: #92400e;
            }

            @page {
                size: A4 landscape;
                margin: 12mm;
            }

            @media print {
                body {
                    margin: 0;
                }
            }
        `;

        printDocument.head.appendChild(style);

        const brand =
            printDocument.createElement('h1');

        brand.textContent = 'ExchangeWise';

        const reportCopy =
            printDocument.importNode(
                source,
                true,
            );

        printDocument.body.replaceChildren(
            brand,
            reportCopy,
        );

        printWindow.focus();

        printWindow.requestAnimationFrame(() => {

            printWindow.print();
        });

    } catch (error) {

        printWindow.close();

        throw error;
    }
}

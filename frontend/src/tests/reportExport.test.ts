import {
    describe,
    expect,
    it,
} from 'vitest';

import {
    buildFinancialReportCsv,
    financialReportFilename,
} from '../features/reports/components/reportExport';

import type {
    TrialBalanceReport,
    ProfitLossReport,
    BalanceSheetReport,
    DailyFinancialReport,
} from '../types/reports';

const currency = {
    currency: 'EUR',
    currency_name: 'Euro',
    currency_is_active: true,
    decimal_places: 2,
};

const metadata = {
    currency_code: 'EUR',
    currency_count: 1,
    include_empty: false,
};

function trialBalance(): TrialBalanceReport {
    return {
        ...metadata,
        report_type: 'trial_balance',
        as_of: '2026-12-23',
        is_balanced: true,
        currencies: [{
            ...currency,
            account_count: 2,
            total_posted_debit: '550.000000',
            total_posted_credit: '550.000000',
            total_debit_balance: '200.000000',
            total_credit_balance: '200.000000',
            difference: '0.000000',
            is_balanced: true,
            accounts: [
                {
                    account_id: 1,
                    account_code: '1100-EUR',
                    account_name: 'Cash - EUR',
                    account_type: 'asset',
                    normal_balance: 'debit',
                    total_debit: '550.000000',
                    total_credit: '350.000000',
                    debit_balance: '200.000000',
                    credit_balance: '0.000000',
                },
                {
                    account_id: 2,
                    account_code: '2100-EUR',
                    account_name: 'Customer Deposits - EUR',
                    account_type: 'liability',
                    normal_balance: 'credit',
                    total_debit: '0.000000',
                    total_credit: '200.000000',
                    debit_balance: '0.000000',
                    credit_balance: '200.000000',
                },
            ],
        }],
    };
}

function profitLoss(): ProfitLossReport {
    return {
        ...metadata,
        report_type: 'profit_and_loss',
        date_from: '2026-12-01',
        date_to: '2026-12-23',
        currencies: [{
            ...currency,
            revenue_account_count: 1,
            expense_account_count: 1,
            total_revenue: '100.000000',
            total_expenses: '300.123456',
            net_profit: '-200.123456',
            result: 'loss',
            revenue_accounts: [{
                account_id: 3,
                account_code: '4300-EUR',
                account_name: 'Other Income',
                account_type: 'revenue',
                is_active: true,
                total_debit: '0.000000',
                total_credit: '100.000000',
                amount: '100.000000',
            }],
            expense_accounts: [{
                account_id: 4,
                account_code: '5100-EUR',
                account_name: 'Operating Expenses',
                account_type: 'expense',
                is_active: false,
                total_debit: '300.123456',
                total_credit: '0.000000',
                amount: '300.123456',
            }],
        }],
    };
}

function balanceSheet(): BalanceSheetReport {
    return {
        ...metadata,
        report_type: 'balance_sheet',
        as_of: '2026-12-23',
        is_balanced: true,
        currencies: [{
            ...currency,
            asset_account_count: 1,
            liability_account_count: 1,
            equity_account_count: 0,
            total_assets: '500.000000',
            total_liabilities: '300.000000',
            recorded_equity: '0.000000',
            accumulated_revenue: '300.000000',
            accumulated_expenses: '100.000000',
            unclosed_earnings: '200.000000',
            total_equity: '200.000000',
            total_liabilities_and_equity: '500.000000',
            difference: '0.000000',
            is_balanced: true,
            asset_accounts: [{
                account_id: 1,
                account_code: '1100-EUR',
                account_name: 'Cash',
                account_type: 'asset',
                normal_balance: 'debit',
                amount: '500.000000',
            }],
            liability_accounts: [{
                account_id: 2,
                account_code: '2100-EUR',
                account_name: 'Customer Deposits',
                account_type: 'liability',
                normal_balance: 'credit',
                amount: '300.000000',
            }],
            equity_accounts: [],
        }],
    };
}

function dailyReport(): DailyFinancialReport {
    return {
        ...metadata,
        report_type: 'daily_financial_report',
        report_date: '2026-12-23',
        is_balanced: true,
        currencies: [{
            ...currency,
            account_count: 1,
            movement_account_count: 1,
            opening_cash: '100.000000',
            cash_debit: '550.000000',
            cash_credit: '350.000000',
            net_cash_movement: '200.000000',
            closing_cash: '300.000000',
            total_revenue: '0.000000',
            total_expenses: '0.000000',
            net_profit: '0.000000',
            total_debit: '900.000000',
            total_credit: '900.000000',
            difference: '0.000000',
            is_balanced: true,
            accounts: [{
                account_id: 1,
                account_code: '1100-EUR',
                account_name: 'Cash',
                account_type: 'asset',
                normal_balance: 'debit',
                is_active: true,
                is_cash: true,
                opening_balance: '100.000000',
                total_debit: '550.000000',
                total_credit: '350.000000',
                net_movement: '200.000000',
                closing_balance: '300.000000',
            }],
        }],
    };
}

// Parser for the simple, single-line CSV fixtures.
// Embedded quotes and newlines are tested separately.
function parseRows(csv: string) {
    const [header, ...body] = csv
        .trimEnd()
        .split('\r\n')
        .map(line => line.slice(1, -1).split('","'));

    return {
        header,
        rows: body.map(row => {
            expect(row).toHaveLength(header.length);

            return Object.fromEntries(
                header.map((name, index) => [
                    name,
                    row[index],
                ]),
            );
        }),
    };
}

describe('Financial report CSV export', () => {

    it('preserves all 21 columns and empty date fields', () => {
        const { header, rows } = parseRows(
            buildFinancialReportCsv(trialBalance()),
        );

        expect(header).toHaveLength(21);

        expect(rows).toHaveLength(7);

        expect(rows[0]).toMatchObject({
            Report: 'trial_balance',
            'Date from': '',
            'Date to / as of': '2026-12-23',
            Currency: 'EUR',
            Metric: 'Total posted debits',
            Amount: '550.000000',
        });
    });

    it('exports trial balance account movements correctly', () => {
        const { rows } = parseRows(
            buildFinancialReportCsv(trialBalance()),
        );

        expect(rows.find(
            row => row['Account code'] === '1100-EUR',
        )).toMatchObject({
            Section: 'Trial balance accounts',
            Debit: '550.000000',
            Credit: '350.000000',
            'Debit balance': '200.000000',
            'Credit balance': '0.000000',
        });
    });

    it('exports a balanced reconciliation result', () => {
        const { rows } = parseRows(
            buildFinancialReportCsv(trialBalance()),
        );

        expect(rows.find(
            row => row.Metric === 'Difference',
        )).toMatchObject({
            Amount: '0.000000',
            Status: 'Balanced',
        });
    });

    it('does not hide an unbalanced result', () => {
        const report = trialBalance();

        report.is_balanced = false;
        report.currencies[0].is_balanced = false;
        report.currencies[0].difference = '0.000001';

        const { rows } = parseRows(
            buildFinancialReportCsv(report),
        );

        expect(rows.find(
            row => row.Metric === 'Difference',
        )).toMatchObject({
            Amount: '0.000001',
            Status: 'Out of balance',
        });
    });

    it('preserves separate currencies without combining totals', () => {
        const report = trialBalance();

        report.currency_code = null;
        report.currency_count = 2;

        report.currencies.push({
            ...report.currencies[0],
            currency: 'USD',
            currency_name: 'US Dollar',
            currency_is_active: false,
            accounts: [],
            account_count: 0,
            total_posted_debit: '1000.000000',
            total_posted_credit: '1000.000000',
        });

        const { rows } = parseRows(
            buildFinancialReportCsv(report),
        );

        const totals = rows.filter(
            row => row.Metric === 'Total posted debits',
        );

        expect(totals).toHaveLength(2);

        expect(totals[0]).toMatchObject({
            Currency: 'EUR',
            Amount: '550.000000',
            'Currency status': 'Active',
        });

        expect(totals[1]).toMatchObject({
            Currency: 'USD',
            Amount: '1000.000000',
            'Currency status': 'Inactive',
        });
    });

    it('preserves negative profit and financial precision', () => {
        const { rows } = parseRows(
            buildFinancialReportCsv(profitLoss()),
        );

        expect(rows.find(
            row => row.Metric === 'Net profit',
        )).toMatchObject({
            'Date from': '2026-12-01',
            'Date to / as of': '2026-12-23',
            Amount: '-200.123456',
            Status: 'loss',
        });
    });

    it('exports inactive expense accounts', () => {
        const { rows } = parseRows(
            buildFinancialReportCsv(profitLoss()),
        );

        expect(rows.find(
            row => row['Account code'] === '5100-EUR',
        )).toMatchObject({
            Section: 'Expense accounts',
            Amount: '300.123456',
            Status: 'Inactive',
        });
    });

    it('exports equity and unclosed earnings separately', () => {
        const { rows } = parseRows(
            buildFinancialReportCsv(balanceSheet()),
        );

        expect(rows.find(
            row => row.Metric === 'Unclosed earnings',
        )?.Amount).toBe('200.000000');

        expect(rows.find(
            row => row.Metric === 'Liabilities and equity',
        )?.Amount).toBe('500.000000');

        expect(rows.find(
            row => row['Account code'] === '2100-EUR',
        )).toMatchObject({
            Section: 'Liability accounts',
            Amount: '300.000000',
        });
    });

    it('exports daily cash reconciliation and movements', () => {
        const { rows } = parseRows(
            buildFinancialReportCsv(dailyReport()),
        );

        expect(rows.find(
            row => row.Metric === 'Closing cash',
        )?.Amount).toBe('300.000000');

        expect(rows.find(
            row => row['Account code'] === '1100-EUR',
        )).toMatchObject({
            Section: 'Cash account movements',
            'Date from': '2026-12-23',
            'Date to / as of': '2026-12-23',
            'Opening balance': '100.000000',
            Debit: '550.000000',
            Credit: '350.000000',
            'Net movement': '200.000000',
            'Closing balance': '300.000000',
        });
    });

    it('preserves amounts beyond JavaScript integer precision', () => {
        const report = trialBalance();

        const amount = '9007199254740993.123456';

        report.currencies[0].total_posted_debit = amount;

        const { rows } = parseRows(
            buildFinancialReportCsv(report),
        );

        expect(rows[0].Amount).toBe(amount);
    });

    it('escapes commas and double quotes in account names', () => {
        const report = trialBalance();

        report.currencies[0].accounts[0].account_name =
            'Cash, "Main"';

        expect(
            buildFinancialReportCsv(report),
        ).toContain('"Cash, ""Main"""');
    });

    it('preserves quoted multiline account names', () => {
        const report = trialBalance();

        report.currencies[0].accounts[0].account_name =
            'Cash\nRegister';

        expect(
            buildFinancialReportCsv(report),
        ).toContain('"Cash\nRegister"');
    });

    it.each([
        '=1+1',
        '+1+1',
        '-1+1',
        '@SUM(1,2)',
        '  =1+1',
        '\t=1+1',
        '\r=1+1',
        '\n=1+1',
        ' \u0001=1+1',
    ])('neutralizes spreadsheet formula text: %j', value => {
        const report = trialBalance();

        report.currencies[0].accounts[0].account_name =
            value;

        expect(
            buildFinancialReportCsv(report),
        ).toContain(`"'${value}"`);
    });

    it.each([
        '=1+1',
        'Infinity',
        'NaN',
        '1e10',
        '1.1234567',
        '1,000.00',
    ])('rejects invalid monetary values: %s', amount => {
        const report = trialBalance();

        report.currencies[0].total_posted_debit =
            amount;

        expect(() =>
            buildFinancialReportCsv(report),
        ).toThrow(
            'Invalid financial amount in report export.',
        );
    });

    it('exports report metadata when no currencies exist', () => {
        const report = trialBalance();

        report.currencies = [];
        report.currency_count = 0;
        report.currency_code = null;
        report.include_empty = true;

        const { rows } = parseRows(
            buildFinancialReportCsv(report),
        );

        expect(rows).toHaveLength(1);

        expect(rows[0]).toMatchObject({
            Report: 'trial_balance',
            'Date to / as of': '2026-12-23',
            'Include unused accounts': 'Yes',
            Status: 'No currencies available',
        });
    });

    it('uses consistent CRLF record separators', () => {
        const csv = buildFinancialReportCsv(
            trialBalance(),
        );

        expect(csv.endsWith('\r\n')).toBe(true);

        expect(csv.split('\r\n')).toHaveLength(9);
    });
});

describe('Financial report filenames', () => {

    it('includes the report type, currency and as-of date', () => {
        expect(
            financialReportFilename(trialBalance()),
        ).toBe(
            'ExchangeWise_trial_balance_EUR_2026-12-23',
        );
    });

    it('includes both profit and loss period dates', () => {
        expect(
            financialReportFilename(profitLoss()),
        ).toBe(
            'ExchangeWise_profit_and_loss_EUR_2026-12-01_2026-12-23',
        );
    });

    it('identifies all-currency reports', () => {
        const report = balanceSheet();

        report.currency_code = null;

        expect(
            financialReportFilename(report),
        ).toBe(
            'ExchangeWise_balance_sheet_ALL_2026-12-23',
        );
    });

    it('sanitizes unsafe filename characters', () => {
        const report = trialBalance();

        report.currency_code = '../EUR';

        expect(
            financialReportFilename(report),
        ).toMatch(/^[a-zA-Z0-9_-]+$/);
    });
});

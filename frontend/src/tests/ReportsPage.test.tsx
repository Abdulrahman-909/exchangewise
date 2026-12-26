import { changeAppLanguage } from '../i18n';

import {
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    act,
    fireEvent,
    render,
    screen,
    within,
} from '@testing-library/react';

import ReportsPage from '../features/reports/ReportsPage';

import ReportDocument from '../features/reports/components/ReportDocument';

import type {
    ReportRequest,
    TrialBalanceReport,
    ProfitLossReport,
} from '../types/reports';

const mocks = vi.hoisted(() => ({
    auth: vi.fn(),
    permissions: vi.fn(),
    outlet: vi.fn(),
    currencies: vi.fn(),
    report: vi.fn(),
    refetch: vi.fn(),
    print: vi.fn(),
    csv: vi.fn(),
}));

vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.auth,
}));

vi.mock('../hooks/useReports', () => ({
    useReportPermissions: mocks.permissions,
    useFinancialReport: mocks.report,
}));

vi.mock('../hooks/useCurrencies', () => ({
    useCurrencies: mocks.currencies,
}));

vi.mock('react-router-dom', () => ({
    useOutletContext: mocks.outlet,
}));

vi.mock('../lib/apiErrors', () => ({
    getApiErrorMessage: () => 'Unable to load financial report.',
}));

vi.mock(
    '../features/reports/components/reportExport',
    () => ({
        printFinancialReport: mocks.print,
        downloadFinancialReportCsv: mocks.csv,
    }),
);

function makeTrialBalance(): TrialBalanceReport {
    return {
        report_type: 'trial_balance',
        as_of: '2026-12-23',
        currency_code: 'EUR',
        include_empty: false,
        currency_count: 1,
        is_balanced: true,
        currencies: [{
            currency: 'EUR',
            currency_name: 'Euro',
            currency_is_active: true,
            decimal_places: 2,
            account_count: 1,
            total_posted_debit: '550.000000',
            total_posted_credit: '550.000000',
            total_debit_balance: '200.000000',
            total_credit_balance: '200.000000',
            difference: '0.000000',
            is_balanced: true,
            accounts: [{
                account_id: 1,
                account_code: '1100-EUR',
                account_name: 'Cash - EUR',
                account_type: 'asset',
                normal_balance: 'debit',
                total_debit: '550.000000',
                total_credit: '350.000000',
                debit_balance: '200.000000',
                credit_balance: '0.000000',
            }],
        }],
    };
}

function clickButton(name: string) {
    fireEvent.click(
        screen.getByRole('button', { name }),
    );
}

function changeField(label: string, value: string) {
    fireEvent.change(
        screen.getByLabelText(label),
        { target: { value } },
    );
}

function generateTrialBalance() {
    changeField('Currency', 'EUR');
    changeField('As of date', '2026-12-23');
    clickButton('Generate Report');
}

describe('Financial Reports Page', () => {

    let report: TrialBalanceReport;

    beforeEach(async () => {

        await changeAppLanguage('en');

        vi.clearAllMocks();

        report = makeTrialBalance();

        mocks.auth.mockReturnValue({
            user: {
                id: 1,
                username: 'admin',
                role: 'owner',
                is_active: true,
            },
        });

        mocks.permissions.mockReturnValue({
            canView: true,
        });

        mocks.outlet.mockReturnValue({
            darkMode: false,
            pageTitle: 'Financial Reports',
        });

        mocks.currencies.mockReturnValue({
            data: {
                results: [
                    {
                        id: 1,
                        code: 'EUR',
                        name_en: 'Euro',
                        is_active: true,
                    },
                    {
                        id: 2,
                        code: 'USD',
                        name_en: 'US Dollar',
                        is_active: true,
                    },
                ],
                next: null,
                previous: null,
            },
            isFetching: false,
            isError: false,
        });

        mocks.report.mockImplementation(
            (request: ReportRequest | null) => ({
                data: request?.type === 'trial_balance'
                    ? report
                    : undefined,
                isFetching: false,
                isError: false,
                error: null,
                refetch: mocks.refetch,
            }),
        );
    });



    it('preserves report filters and generated financial data during language switching', async () => {

        render(<ReportsPage />);

        changeField('Currency', 'EUR');

        changeField('As of date', '2026-12-23');


        fireEvent.click(
            screen.getByRole('checkbox', {
                name: 'Include unused accounts',
            }),
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('heading', {
                name: 'گزارش‌های مالی',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'بیلانس آزمایشی',
            }),
        ).toHaveAttribute('aria-pressed', 'true');

        expect(
            screen.getByLabelText('اسعار'),
        ).toHaveValue('EUR');

        expect(
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-23');

        expect(
            screen.getByRole('checkbox', {
                name: 'شامل حساب‌های بدون گردش',
            }),
        ).toBeChecked();

        expect(
            mocks.report,
        ).toHaveBeenLastCalledWith(null);


        clickButton('تهیه گزارش');


        const expected: ReportRequest = {

            type: 'trial_balance',

            filters: {

                currency_code: 'EUR',

                as_of: '2026-12-23',

                include_empty: true,
            },
        };


        expect(
            mocks.report,
        ).toHaveBeenLastCalledWith(expected);

        expect(
            screen.getByRole('article'),
        ).toBeInTheDocument();


        changeField('اسعار', 'USD');

        changeField('تا تاریخ (میلادی)', '2026-12-20');


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            mocks.report,
        ).toHaveBeenLastCalledWith(expected);

        expect(
            screen.getByLabelText('Currency'),
        ).toHaveValue('USD');

        expect(
            screen.getByLabelText('As of date'),
        ).toHaveValue('2026-12-20');

        expect(
            screen.getByRole('article'),
        ).toHaveTextContent('1100-EUR');

        expect(
            mocks.refetch,
        ).not.toHaveBeenCalled();
    });



    it('preserves profit and loss validation and Gregorian report filters in both languages', async () => {

        render(<ReportsPage />);


        clickButton('Profit and Loss');

        changeField('Currency', 'USD');

        changeField('From date', '2026-12-25');

        changeField('To date', '2026-12-01');


        clickButton('Generate Report');


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The start date cannot be after the end date.',
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('button', {
                name: 'مفاد و ضرر',
            }),
        ).toHaveAttribute('aria-pressed', 'true');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'تاریخ آغاز نمی‌تواند بعد از تاریخ پایان باشد.',
        );

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-25');

        expect(
            mocks.report,
        ).toHaveBeenLastCalledWith(null);


        changeField('از تاریخ (میلادی)', '2026-12-01');

        changeField('تا تاریخ (میلادی)', '2026-12-25');


        clickButton('تهیه گزارش');


        expect(
            mocks.report,
        ).toHaveBeenLastCalledWith({

            type: 'profit_and_loss',

            filters: {

                currency_code: 'USD',

                include_empty: false,

                date_from: '2026-12-01',

                date_to: '2026-12-25',
            },
        });

        expect(
            screen.queryByRole('alert'),
        ).not.toBeInTheDocument();
    });



    it('preserves currency selection and pagination in both languages', async () => {

        mocks.currencies.mockImplementation(
            ({ page }: { page: number }) => ({

                data: {

                    results: page === 1

                        ? [{

                            id: 1,

                            code: 'EUR',

                            name_en: 'Euro',

                            is_active: true,
                        }]

                        : [{

                            id: 2,

                            code: 'USD',

                            name_en: 'US Dollar',

                            is_active: true,
                        }],

                    next: page === 1
                        ? 'next-page'
                        : null,

                    previous: page === 2
                        ? 'previous-page'
                        : null,
                },

                isFetching: false,

                isError: false,
            }),
        );


        render(<ReportsPage />);


        changeField('Currency', 'EUR');


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('option', {
                name: /EUR.*یورو/,
            }),
        ).toBeInTheDocument();


        clickButton('اسعار بعدی');


        expect(
            screen.getByLabelText('اسعار'),
        ).toHaveValue('EUR');

        expect(
            screen.getByText('صفحه 2'),
        ).toBeInTheDocument();

        expect(
            mocks.currencies,
        ).toHaveBeenLastCalledWith({
            page: 2,
        });


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByText('Page 2'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Currency'),
        ).toHaveValue('EUR');


        clickButton('Previous currencies');


        expect(
            screen.getByText('Page 1'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Currency'),
        ).toHaveValue('EUR');
    });



    it('preserves report access restrictions during language switching', async () => {

        mocks.permissions.mockReturnValue({
            canView: false,
        });


        render(<ReportsPage />);


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to view financial reports.',
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'شما صلاحیت مشاهده گزارش‌های مالی را ندارید.',
        );

        expect(
            screen.queryByRole('button', {
                name: 'تهیه گزارش',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('article'),
        ).not.toBeInTheDocument();

        expect(
            mocks.report,
        ).not.toHaveBeenCalled();

        expect(
            mocks.csv,
        ).not.toHaveBeenCalled();

        expect(
            mocks.print,
        ).not.toHaveBeenCalled();
    });



    it('preserves generated report exports and translates existing export errors', async () => {

        mocks.print.mockImplementationOnce(() => {

            throw new Error(
                'The print window was blocked.',
            );
        });


        render(<ReportsPage />);

        generateTrialBalance();


        clickButton('Print / Save PDF');


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The print window was blocked.',
        );


        changeField('Currency', 'USD');

        changeField('As of date', '2026-12-20');


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'پنجره چاپ مسدود شده است.',
        );

        expect(
            screen.getByRole('article'),
        ).toBeInTheDocument();


        clickButton('صدور CSV');


        expect(
            mocks.csv,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.csv,
        ).toHaveBeenCalledWith(report);

        expect(
            mocks.print,
        ).toHaveBeenCalledWith(report);

        expect(
            screen.queryByRole('alert'),
        ).not.toBeInTheDocument();

        expect(
            screen.getByRole('article'),
        ).toBeInTheDocument();


        expect(
            mocks.report,
        ).toHaveBeenLastCalledWith({

            type: 'trial_balance',

            filters: {

                currency_code: 'EUR',

                include_empty: false,

                as_of: '2026-12-23',
            },
        });
    });



    it('preserves loading and error safeguards when switching report languages', async () => {

        mocks.report.mockImplementation(
            (request: ReportRequest | null) => ({

                data: report,

                isFetching: Boolean(request),

                isError: false,

                refetch: mocks.refetch,
            }),
        );


        const { rerender } = render(<ReportsPage />);


        generateTrialBalance();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'در حال بارگذاری گزارش مالی...',
        );

        expect(
            screen.getByRole('button', {
                name: 'در حال تهیه گزارش...',
            }),
        ).toBeDisabled();

        expect(
            screen.queryByRole('button', {
                name: 'صدور CSV',
            }),
        ).not.toBeInTheDocument();


        mocks.report.mockImplementation(
            (request: ReportRequest | null) => ({

                data: report,

                isFetching: false,

                isError: Boolean(request),

                error: new Error('Request failed'),

                refetch: mocks.refetch,
            }),
        );


        rerender(<ReportsPage />);


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'بارگذاری گزارش مالی امکان‌پذیر نبود.',
        );

        expect(
            screen.queryByRole('article'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'چاپ / ذخیره PDF',
            }),
        ).not.toBeInTheDocument();


        clickButton('تلاش دوباره');


        expect(
            mocks.refetch,
        ).toHaveBeenCalledTimes(1);


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Unable to load financial report.',
        );

        expect(
            mocks.report,
        ).toHaveBeenLastCalledWith({

            type: 'trial_balance',

            filters: {

                currency_code: 'EUR',

                include_empty: false,

                as_of: '2026-12-23',
            },
        });
    });

    it('blocks unauthenticated users', () => {

        mocks.auth.mockReturnValue({
            user: null,
        });

        render(<ReportsPage />);

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to view financial reports.',
        );

        expect(mocks.report).not.toHaveBeenCalled();
    });

    it('blocks users without reporting permission', () => {

        mocks.permissions.mockReturnValue({
            canView: false,
        });

        render(<ReportsPage />);

        expect(
            screen.getByRole('alert'),
        ).toBeInTheDocument();

        expect(mocks.report).not.toHaveBeenCalled();
    });

    it('selects trial balance by default without generating a report', () => {

        render(<ReportsPage />);

        expect(
            screen.getByRole('button', {
                name: 'Trial Balance',
            }),
        ).toHaveAttribute('aria-pressed', 'true');

        expect(mocks.report).toHaveBeenLastCalledWith(
            null,
        );

        expect(
            screen.getByText(
                'Select report filters and click Generate Report.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Export CSV',
            }),
        ).not.toBeInTheDocument();
    });

    it('applies currency and date filters only on submission', () => {

        render(<ReportsPage />);

        changeField('Currency', 'EUR');

        changeField('As of date', '2026-12-23');

        fireEvent.click(
            screen.getByRole('checkbox', {
                name: 'Include unused accounts',
            }),
        );

        expect(mocks.report).toHaveBeenLastCalledWith(
            null,
        );

        clickButton('Generate Report');

        expect(mocks.report).toHaveBeenLastCalledWith({
            type: 'trial_balance',
            filters: {
                currency_code: 'EUR',
                as_of: '2026-12-23',
                include_empty: true,
            },
        });
    });

    it('generates all-currency reports by default', () => {

        render(<ReportsPage />);

        changeField('As of date', '2026-12-23');

        clickButton('Generate Report');

        expect(mocks.report).toHaveBeenLastCalledWith({
            type: 'trial_balance',
            filters: {
                currency_code: undefined,
                include_empty: false,
                as_of: '2026-12-23',
            },
        });
    });

    it('generates profit and loss reports with both dates', () => {

        render(<ReportsPage />);

        clickButton('Profit and Loss');

        changeField('Currency', 'USD');

        changeField('From date', '2026-12-01');

        changeField('To date', '2026-12-23');

        clickButton('Generate Report');

        expect(mocks.report).toHaveBeenLastCalledWith({
            type: 'profit_and_loss',
            filters: {
                currency_code: 'USD',
                include_empty: false,
                date_from: '2026-12-01',
                date_to: '2026-12-23',
            },
        });
    });

    it('rejects inverted profit and loss periods', () => {

        render(<ReportsPage />);

        clickButton('Profit and Loss');

        changeField('From date', '2026-12-23');

        changeField('To date', '2026-12-01');

        clickButton('Generate Report');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The start date cannot be after the end date.',
        );

        expect(mocks.report).toHaveBeenLastCalledWith(
            null,
        );
    });

    it('requires an as-of date', () => {

        render(<ReportsPage />);

        changeField('As of date', '');

        clickButton('Generate Report');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Select an as-of date.',
        );

        expect(mocks.report).toHaveBeenLastCalledWith(
            null,
        );
    });

    it('generates historical balance sheets', () => {

        render(<ReportsPage />);

        clickButton('Balance Sheet');

        changeField('Currency', 'EUR');

        changeField('As of date', '2026-12-20');

        clickButton('Generate Report');

        expect(mocks.report).toHaveBeenLastCalledWith({
            type: 'balance_sheet',
            filters: {
                currency_code: 'EUR',
                include_empty: false,
                as_of: '2026-12-20',
            },
        });
    });

    it('generates daily financial reports', () => {

        render(<ReportsPage />);

        clickButton('Daily Financial Report');

        changeField('Currency', 'EUR');

        changeField('Report date', '2026-12-23');

        clickButton('Generate Report');

        expect(mocks.report).toHaveBeenLastCalledWith({
            type: 'daily_financial_report',
            filters: {
                currency_code: 'EUR',
                include_empty: false,
                report_date: '2026-12-23',
            },
        });
    });

    it('renders the real generated report document', () => {

        render(<ReportsPage />);

        generateTrialBalance();

        const document = screen.getByRole('article');

        expect(
            within(document).getByRole('heading', {
                name: 'Trial Balance',
            }),
        ).toBeInTheDocument();

        expect(document).toHaveTextContent(
            'Reporting period: As of 2026-12-23',
        );

        expect(document).toHaveTextContent(
            'All reported currencies are balanced.',
        );

        expect(
            within(document).getByText('1100-EUR'),
        ).toBeInTheDocument();
    });

    it('refreshes when the same filters are submitted again', () => {

        render(<ReportsPage />);

        generateTrialBalance();

        clickButton('Generate Report');

        expect(mocks.refetch).toHaveBeenCalledTimes(1);
    });

    it('preserves the generated report during draft filter changes', () => {

        render(<ReportsPage />);

        generateTrialBalance();

        changeField('Currency', 'USD');

        changeField('As of date', '2026-12-20');

        expect(mocks.report).toHaveBeenLastCalledWith({
            type: 'trial_balance',
            filters: {
                currency_code: 'EUR',
                include_empty: false,
                as_of: '2026-12-23',
            },
        });

        expect(
            screen.getByRole('article'),
        ).toHaveTextContent('Currency: EUR');
    });

    it('exports the generated response instead of draft filters', () => {

        render(<ReportsPage />);

        generateTrialBalance();

        changeField('Currency', 'USD');

        changeField('As of date', '2026-12-20');

        clickButton('Export CSV');

        expect(mocks.csv).toHaveBeenCalledTimes(1);

        expect(mocks.csv).toHaveBeenCalledWith(report);
    });

    it('prints the generated report', () => {

        render(<ReportsPage />);

        generateTrialBalance();

        clickButton('Print / Save PDF');

        expect(mocks.print).toHaveBeenCalledTimes(1);

        expect(mocks.print).toHaveBeenCalledWith(report);
    });

    it('displays export errors without discarding the report', () => {

        mocks.print.mockImplementationOnce(() => {
            throw new Error('The print window was blocked.');
        });

        render(<ReportsPage />);

        generateTrialBalance();

        clickButton('Print / Save PDF');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The print window was blocked.',
        );

        expect(
            screen.getByRole('article'),
        ).toBeInTheDocument();
    });

    it('hides report exports while a query is loading', () => {

        mocks.report.mockImplementation(
            (request: ReportRequest | null) => ({
                data: report,
                isFetching: Boolean(request),
                isError: false,
                refetch: mocks.refetch,
            }),
        );

        render(<ReportsPage />);

        generateTrialBalance();

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Loading financial report...',
        );

        expect(
            screen.getByRole('button', {
                name: 'Generating report...',
            }),
        ).toBeDisabled();

        expect(
            screen.queryByRole('article'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Export CSV',
            }),
        ).not.toBeInTheDocument();
    });

    it('displays query errors and supports retry', () => {

        mocks.report.mockImplementation(
            (request: ReportRequest | null) => ({
                data: report,
                isFetching: false,
                isError: Boolean(request),
                error: new Error('Request failed'),
                refetch: mocks.refetch,
            }),
        );

        render(<ReportsPage />);

        generateTrialBalance();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Unable to load financial report.',
        );

        expect(
            screen.queryByRole('article'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Print / Save PDF',
            }),
        ).not.toBeInTheDocument();

        clickButton('Retry');

        expect(mocks.refetch).toHaveBeenCalledTimes(1);
    });

    it('clears previous results when switching report types', () => {

        render(<ReportsPage />);

        generateTrialBalance();

        clickButton('Balance Sheet');

        expect(mocks.report).toHaveBeenLastCalledWith(
            null,
        );

        expect(
            screen.queryByRole('article'),
        ).not.toBeInTheDocument();
    });

    it('resets filters and clears generated results', () => {

        render(<ReportsPage />);

        generateTrialBalance();

        fireEvent.click(
            screen.getByRole('checkbox', {
                name: 'Include unused accounts',
            }),
        );

        clickButton('Reset Filters');

        expect(
            screen.getByLabelText('Currency'),
        ).toHaveValue('');

        expect(
            screen.getByRole('checkbox', {
                name: 'Include unused accounts',
            }),
        ).not.toBeChecked();

        expect(mocks.report).toHaveBeenLastCalledWith(
            null,
        );

        expect(
            screen.queryByRole('article'),
        ).not.toBeInTheDocument();
    });

    it('retains the selected currency when changing currency pages', () => {

        mocks.currencies.mockImplementation(
            ({ page }: { page: number }) => ({
                data: {
                    results: page === 1
                        ? [{
                            id: 1,
                            code: 'EUR',
                            name_en: 'Euro',
                            is_active: true,
                        }]
                        : [{
                            id: 2,
                            code: 'USD',
                            name_en: 'US Dollar',
                            is_active: true,
                        }],
                    next: page === 1 ? 'next-page' : null,
                    previous: page === 2 ? 'previous-page' : null,
                },
                isFetching: false,
                isError: false,
            }),
        );

        render(<ReportsPage />);

        changeField('Currency', 'EUR');

        clickButton('Next currencies');

        expect(
            screen.getByLabelText('Currency'),
        ).toHaveValue('EUR');

        expect(
            screen.getByText('Page 2'),
        ).toBeInTheDocument();

        expect(mocks.currencies).toHaveBeenLastCalledWith({
            page: 2,
        });
    });

    it('allows all-currency reports when currency options fail', () => {

        mocks.currencies.mockReturnValue({
            data: undefined,
            isFetching: false,
            isError: true,
        });

        render(<ReportsPage />);

        expect(
            screen.getByText(
                /Currency options could not be loaded/,
            ),
        ).toBeInTheDocument();

        clickButton('Generate Report');

        expect(mocks.report).toHaveBeenLastCalledWith({
            type: 'trial_balance',
            filters: expect.objectContaining({
                currency_code: undefined,
            }),
        });
    });

    it('clears financial results when the authenticated user changes', () => {

        const { rerender } = render(
            <ReportsPage />,
        );

        generateTrialBalance();

        mocks.auth.mockReturnValue({
            user: {
                id: 2,
                username: 'accountant',
                role: 'accountant',
                is_active: true,
            },
        });

        rerender(<ReportsPage />);

        expect(mocks.report).toHaveBeenLastCalledWith(
            null,
        );

        expect(
            screen.queryByRole('article'),
        ).not.toBeInTheDocument();
    });
});

describe('Financial Report Document', () => {

    it('preserves six decimal places in financial amounts', () => {

        const report = makeTrialBalance();

        report.currencies[0].total_posted_debit =
            '550.123456';

        render(<ReportDocument report={report} />);

        expect(
            screen.getByText('550.123456'),
        ).toBeInTheDocument();
    });

    it('displays each currency independently', () => {

        const report = makeTrialBalance();

        report.currency_code = null;

        report.currency_count = 2;

        report.currencies.push({
            ...report.currencies[0],
            currency: 'USD',
            currency_name: 'US Dollar',
            accounts: [],
            account_count: 0,
        });

        render(<ReportDocument report={report} />);

        expect(
            screen.getByRole('heading', {
                name: 'EUR - Euro',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('heading', {
                name: 'USD - US Dollar',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                /No currency conversion has been applied/,
            ),
        ).toBeInTheDocument();
    });

    it('clearly displays reconciliation differences', () => {

        const report = makeTrialBalance();

        report.is_balanced = false;

        report.currencies[0].is_balanced = false;

        report.currencies[0].difference = '0.123456';

        render(<ReportDocument report={report} />);

        expect(
            screen.getByText(
                'An accounting difference requires review.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Out of balance'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Difference: 0.123456 EUR'),
        ).toBeInTheDocument();
    });

    it('renders an empty report without crashing', () => {

        const report = makeTrialBalance();

        report.currencies = [];

        report.currency_count = 0;

        render(<ReportDocument report={report} />);

        expect(
            screen.getByText(
                'No currencies available for this report.',
            ),
        ).toBeInTheDocument();
    });

    it('renders negative profit as a loss', () => {

        const report: ProfitLossReport = {
            report_type: 'profit_and_loss',
            date_from: '2026-12-01',
            date_to: '2026-12-23',
            currency_code: 'EUR',
            currency_count: 1,
            include_empty: false,
            currencies: [{
                currency: 'EUR',
                currency_name: 'Euro',
                currency_is_active: true,
                decimal_places: 2,
                revenue_accounts: [],
                expense_accounts: [],
                revenue_account_count: 0,
                expense_account_count: 0,
                total_revenue: '100.000000',
                total_expenses: '300.123456',
                net_profit: '-200.123456',
                result: 'loss',
            }],
        };

        render(<ReportDocument report={report} />);

        expect(
            screen.getByText('Loss'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('-200.123456'),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Reporting period: 2026-12-01 to 2026-12-23',
            ),
        ).toBeInTheDocument();
    });
});

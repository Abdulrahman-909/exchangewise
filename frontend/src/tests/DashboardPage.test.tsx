import { changeAppLanguage } from '../i18n';

import { formatBusinessDate } from '../lib/localization';

import type { ReactNode } from 'react';

import {
    beforeEach,
    afterEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    act,
    cleanup,
    fireEvent,
    render,
    screen,
    waitFor,
    within,
} from '@testing-library/react';

import {
    QueryClient,
    QueryClientProvider,
} from '@tanstack/react-query';

import { MemoryRouter } from 'react-router-dom';

import DashboardPage from '../features/dashboard/DashboardPage';

import {
    formatDashboardMoney,
} from '../features/dashboard/dashboardFormat';

import type {
    DashboardResponse,
    DashboardFinancialCurrency,
} from '../types/dashboard';

import type { UserRole } from '../types/auth';


const mocks = vi.hoisted(() => ({

    auth: vi.fn(),

    outlet: vi.fn(),

    get: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({

    useAuth: mocks.auth,
}));


vi.mock('../services/api', () => ({

    default: {
        get: mocks.get,
    },
}));


vi.mock('react-router-dom', async importOriginal => {

    const actual =
        await importOriginal<typeof import('react-router-dom')>();

    return {

        ...actual,

        useOutletContext: mocks.outlet,
    };
});


function financialCurrency(
    currency: string,
    overrides: Partial<DashboardFinancialCurrency> = {},
): DashboardFinancialCurrency {

    return {

        currency,

        currency_name: currency,

        currency_is_active: true,

        decimal_places: 2,

        opening_cash: '0.000000',

        cash_debit: '0.000000',

        cash_credit: '0.000000',

        net_cash_movement: '0.000000',

        closing_cash: '0.000000',

        total_revenue: '0.000000',

        total_expenses: '0.000000',

        net_profit: '0.000000',

        is_balanced: true,

        ...overrides,
    };
}


function makeResponse(): DashboardResponse {

    return {

        business_date: '2026-12-25',

        generated_at: '2026-12-25T12:00:00+00:00',

        sections: {

            treasury: {

                open_session_count: 2,

                today_open_session_count: 1,

                today_closed_session_count: 0,

                earlier_open_session_count: 1,

                currencies: [

                    {
                        currency: 'AFN',
                        account_count: 1,
                        balance: '5000.000000',
                    },

                    {
                        currency: 'USD',
                        account_count: 1,
                        balance: '1004.000000',
                    },
                ],

                recent_activity: [

                    {
                        id: 1,
                        reference: 'treasury-reference-001',
                        transaction_type: 'cash_in',
                        currency__code: 'AFN',
                        amount: '500.000000',
                        transaction_date: '2026-12-25',
                        created_at: '2026-12-25T10:00:00Z',
                    },
                ],
            },

            exchange: {

                transaction_count: 1,

                buy_count: 1,

                sell_count: 0,

                currency_pairs: [

                    {
                        transaction_type: 'buy',
                        base_currency: 'USD',
                        quote_currency: 'AFN',
                        transaction_count: 1,
                        total_base_amount: '100.000000',
                        total_quote_amount: '6500.000000',
                    },
                ],

                recent_activity: [

                    {
                        id: 1,
                        reference: 'exchange-reference-001',
                        transaction_type: 'buy',
                        business_date: '2026-12-25',
                        created_at: '2026-12-25T11:00:00Z',
                        base_currency__code: 'USD',
                        quote_currency__code: 'AFN',
                        base_amount: '100.000000',
                        quote_amount: '6500.000000',
                    },
                ],
            },

            remittances: {

                daily_registration_count: 1,

                outstanding_count: 1,

                daily_activity: [

                    {
                        currency: 'AFN',
                        direction: 'outgoing',
                        status: 'pending',
                        remittance_count: 1,
                        total_amount: '10000.000000',
                    },
                ],

                outstanding: [

                    {
                        currency: 'AFN',
                        direction: 'outgoing',
                        remittance_count: 1,
                        total_amount: '10000.000000',
                    },
                ],

                recent_activity: [

                    {
                        id: 1,
                        reference: 'remittance-reference-001',
                        number: 10,
                        direction: 'outgoing',
                        status: 'pending',
                        currency__code: 'AFN',
                        amount: '10000.000000',
                        business_date: '2026-12-25',
                        created_at: '2026-12-25T11:00:00Z',
                    },
                ],
            },

            customers: {

                currency_count: 1,

                currencies: [

                    {
                        currency: 'EUR',
                        receivable_account_count: 1,
                        payable_account_count: 1,
                        total_receivable: '200.000000',
                        total_payable: '400.000000',
                        net_balance: '-200.000000',
                    },
                ],
            },

            partners: {

                currency_count: 1,

                currencies: [

                    {
                        currency: 'USD',
                        receivable_account_count: 1,
                        payable_account_count: 1,
                        total_receivable: '99.000000',
                        total_payable: '101.000000',
                        net_balance: '-2.000000',
                    },
                ],
            },

            financial: {

                currency_count: 2,

                is_balanced: true,

                currencies: [

                    financialCurrency('AFN', {

                        opening_cash: '5000.000000',

                        closing_cash: '5000.000000',
                    }),

                    financialCurrency('USD', {

                        opening_cash: '1002.000000',

                        closing_cash: '1004.000000',

                        total_revenue: '2.000000',

                        net_profit: '2.000000',
                    }),
                ],
            },

            financial_trend: {

                date_from: '2026-12-19',

                date_to: '2026-12-25',

                day_count: 7,

                currency_count: 2,

                currencies: ['AFN', 'USD'].map(currency => ({

                    currency,

                    currency_name: currency,

                    currency_is_active: true,

                    days: Array.from(
                        { length: 7 },
                        (_, index) => ({

                            date: `2026-12-${19 + index}`,

                            total_revenue:
                                currency === 'USD' && index === 6
                                    ? '2.000000'
                                    : '0.000000',

                            total_expenses:
                                currency === 'USD' && index === 1
                                    ? '3.000000'
                                    : '0.000000',

                            net_profit:
                                currency === 'USD' && index === 1
                                    ? '-3.000000'
                                    : currency === 'USD' && index === 6
                                        ? '2.000000'
                                        : '0.000000',
                        }),
                    ),
                })),
            },
        },
    };
}


function setUser(
    role: UserRole,
    id = 1,
    isActive = true,
) {

    mocks.auth.mockReturnValue({

        user: {

            id,

            username: `test-${role}`,

            role,

            is_active: isActive,
        },
    });
}


function renderPage() {

    const queryClient = new QueryClient({

        defaultOptions: {

            queries: {
                retry: false,
            },
        },
    });

    function Wrapper({
        children,
    }: {
        children: ReactNode;
    }) {

        return (

            <QueryClientProvider client={queryClient}>

                <MemoryRouter>

                    {children}

                </MemoryRouter>

            </QueryClientProvider>

        );
    }

    return render(
        <DashboardPage />,
        { wrapper: Wrapper },
    );
}


async function waitForDashboard() {

    await screen.findByText(
        `تاریخ کاری: ${formatBusinessDate('2026-12-25')}`,
    );
}


beforeEach(async () => {

    await changeAppLanguage('fa');
});


afterEach(async () => {

    cleanup();

    await changeAppLanguage('fa');
});


describe('Dashboard permissions and API integration', () => {

    beforeEach(() => {

        vi.resetAllMocks();

        setUser('owner');

        mocks.outlet.mockReturnValue({

            darkMode: false,

            pageTitle: 'Dashboard',
        });

        mocks.get.mockResolvedValue({
            data: makeResponse(),
        });
    });

    it('blocks unauthenticated users without requesting data', () => {

        mocks.auth.mockReturnValue({
            user: null,
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'دسترسی به داشبورد امکان‌پذیر نیست.',
        );

        expect(
            mocks.get,
        ).not.toHaveBeenCalled();
    });

    it('blocks inactive users without requesting data', () => {

        setUser('owner', 1, false);

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toBeInTheDocument();

        expect(
            mocks.get,
        ).not.toHaveBeenCalled();
    });

    it('displays the loading state', () => {

        mocks.get.mockImplementationOnce(
            () => new Promise(() => undefined),
        );

        renderPage();

        expect(
            screen.getByText('در حال بارگیری داشبورد...'),
        ).toBeInTheDocument();
    });

    it('uses the dashboard API endpoint with cancellation support', async () => {

        renderPage();

        await waitForDashboard();

        expect(mocks.get).toHaveBeenCalledWith(
            'dashboard/',
            {
                signal: expect.any(AbortSignal),
            },
        );
    });

    it.each([
        'owner',
        'manager',
        'accountant',
    ] as const)(
        'displays all authorized sections for %s',
        async role => {

            setUser(role);

            renderPage();

            await waitForDashboard();

            for (const name of [
                'خزانه',
                'تبادله اسعار',
                'حواله‌ها',
                'مشتریان',
                'صرافان همکار',
                'عملکرد مالی روزانه',
                'روند مالی هفت روز اخیر',
            ]) {

                expect(
                    screen.getByRole('heading', { name }),
                ).toBeInTheDocument();
            }
        },
    );

    it('restricts cashier dashboard information', async () => {

        setUser('cashier');

        renderPage();

        await waitForDashboard();

        for (const name of [
            'خزانه',
            'تبادله اسعار',
            'حواله‌ها',
        ]) {

            expect(
                screen.getByRole('heading', { name }),
            ).toBeInTheDocument();
        }

        for (const name of [
            'مشتریان',
            'صرافان همکار',
            'عملکرد مالی روزانه',
            'روند مالی هفت روز اخیر',
        ]) {

            expect(
                screen.queryByRole('heading', { name }),
            ).not.toBeInTheDocument();
        }
    });

    it('does not expose financial information to viewers', async () => {

        setUser('viewer');

        renderPage();

        await waitForDashboard();

        expect(
            screen.getByText(
                'حساب کاربری شما اجازه مشاهده معلومات مالی داشبورد را ندارد.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('heading', {
                name: 'خزانه',
            }),
        ).not.toBeInTheDocument();
    });

    it('does not render sections omitted by the server', async () => {

        const response = makeResponse();

        delete response.sections.customers;
        delete response.sections.financial;

        mocks.get.mockResolvedValueOnce({
            data: response,
        });

        renderPage();

        await waitForDashboard();

        expect(
            screen.queryByRole('heading', {
                name: 'مشتریان',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('heading', {
                name: 'عملکرد مالی روزانه',
            }),
        ).not.toBeInTheDocument();
    });

    it('renders cash balances by currency', async () => {

        renderPage();

        await waitForDashboard();

        expect(
            screen.getAllByText('1,004.000000').length,
        ).toBeGreaterThan(0);

        expect(
            screen.getAllByText('5,000.000000').length,
        ).toBeGreaterThan(0);
    });

    it('warns about earlier open cash sessions', async () => {

        renderPage();

        await waitForDashboard();

        expect(
            screen.getByText(
                '1 جلسه نقدی از تاریخ‌های کاری قبلی هنوز باز است.',
            ),
        ).toBeInTheDocument();
    });

    it('does not show a warning when no earlier sessions are open', async () => {

        const response = makeResponse();

        response.sections.treasury!.earlier_open_session_count = 0;

        mocks.get.mockResolvedValueOnce({
            data: response,
        });

        renderPage();

        await waitForDashboard();

        expect(
            screen.queryByText(
                /از تاریخ‌های کاری قبلی هنوز باز است/,
            ),
        ).not.toBeInTheDocument();
    });

    it('keeps exchange base and quote currencies separate', async () => {

        renderPage();

        await waitForDashboard();

        const table = screen.getByRole('table', {
            name: "جفت اسعار معامله‌شده امروز",
        });

        expect(
            within(table).getByText('100.000000 USD'),
        ).toBeInTheDocument();

        expect(
            within(table).getByText('6,500.000000 AFN'),
        ).toBeInTheDocument();
    });

    it('displays outstanding remittances and their currency', async () => {

        renderPage();

        await waitForDashboard();

        const table = screen.getByRole('table', {
            name: 'حواله‌های در انتظار پرداخت',
        });

        expect(
            within(table).getByText('صادره'),
        ).toBeInTheDocument();

        expect(
            within(table).getByText('10,000.000000 AFN'),
        ).toBeInTheDocument();
    });

    it('displays customer and partner net balances', async () => {

        renderPage();

        await waitForDashboard();

        expect(
            screen.getByText('-200.000000'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('-2.000000'),
        ).toBeInTheDocument();
    });

    it('switches the financial trend currency', async () => {

        renderPage();

        await waitForDashboard();

        const select = screen.getByRole('combobox', {
            name: 'واحد پولی روند مالی',
        });

        expect(select).toHaveValue('AFN');

        fireEvent.change(select, {
            target: {
                value: 'USD',
            },
        });

        expect(select).toHaveValue('USD');

        const table = screen.getByRole('table', {
            name: 'ارقام روزانه روند مالی',
        });

        expect(
            within(table).getAllByRole('row'),
        ).toHaveLength(8);

        expect(
            within(table).getAllByText('2.000000'),
        ).toHaveLength(2);
    });

    it('preserves negative financial chart values', async () => {

        renderPage();

        await waitForDashboard();

        fireEvent.change(
            screen.getByRole('combobox', {
                name: 'واحد پولی روند مالی',
            }),
            {
                target: {
                    value: 'USD',
                },
            },
        );

        const table = screen.getByRole('table', {
            name: 'ارقام روزانه روند مالی',
        });

        expect(
            within(table).getByText('-3.000000'),
        ).toBeInTheDocument();
    });

    it('handles empty financial trend data', async () => {

        const response = makeResponse();

        response.sections.financial_trend!.currencies = [];

        mocks.get.mockResolvedValueOnce({
            data: response,
        });

        renderPage();

        await waitForDashboard();

        expect(
            screen.getByText(
                'معلومات روند مالی موجود نیست.',
            ),
        ).toBeInTheDocument();
    });

    it('handles empty exchange and remittance activity', async () => {

        const response = makeResponse();

        response.sections.exchange!.currency_pairs = [];

        response.sections.remittances!.daily_activity = [];

        response.sections.remittances!.outstanding = [];

        mocks.get.mockResolvedValueOnce({
            data: response,
        });

        renderPage();

        await waitForDashboard();

        expect(
            screen.getByText(
                'امروز هیچ معامله اسعار ثبت نشده است.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'امروز هیچ حواله‌ای ثبت نشده است.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'هیچ حواله‌ای در انتظار پرداخت نیست.',
            ),
        ).toBeInTheDocument();
    });

    it('refreshes the dashboard when requested', async () => {

        renderPage();

        await waitForDashboard();

        const response = makeResponse();

        response.sections.treasury!.currencies[0].balance =
            '7500.250000';

        mocks.get.mockResolvedValueOnce({
            data: response,
        });

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی داشبورد',
            }),
        );

        expect(
            await screen.findByText('7,500.250000'),
        ).toBeInTheDocument();

        expect(mocks.get).toHaveBeenCalledTimes(2);
    });

    it('prevents duplicate refresh requests', async () => {

        renderPage();

        await waitForDashboard();

        mocks.get.mockImplementationOnce(
            () => new Promise(() => undefined),
        );

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی داشبورد',
            }),
        );

        const button = await screen.findByRole('button', {
            name: 'در حال تازه‌سازی...',
        });

        expect(button).toBeDisabled();

        fireEvent.click(button);

        expect(mocks.get).toHaveBeenCalledTimes(2);
    });

    it('displays loading errors and supports retry', async () => {

        mocks.get.mockRejectedValueOnce(
            new Error('Dashboard connection failed.'),
        );

        renderPage();

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'بارگیری داشبورد انجام نشد. دوباره تلاش کنید.',
        );

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی داشبورد',
            }),
        );

        await waitForDashboard();

        expect(
            screen.queryByRole('alert'),
        ).not.toBeInTheDocument();
    });

    it('does not display stale financial data after a failed refresh', async () => {

        renderPage();

        await waitForDashboard();

        mocks.get.mockRejectedValueOnce(
            new Error('Unable to refresh dashboard.'),
        );

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی داشبورد',
            }),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'بارگیری داشبورد انجام نشد. دوباره تلاش کنید.',
        );

        expect(
            screen.queryByRole('heading', {
                name: 'خزانه',
            }),
        ).not.toBeInTheDocument();
    });

    it('removes privileged information when the role changes', async () => {

        const view = renderPage();

        await waitForDashboard();

        setUser('viewer');

        mocks.get.mockResolvedValueOnce({

            data: {

                ...makeResponse(),

                sections: {},
            },
        });

        view.rerender(<DashboardPage />);

        expect(
            screen.queryByRole('heading', {
                name: 'خزانه',
            }),
        ).not.toBeInTheDocument();

        expect(
            await screen.findByText(
                'حساب کاربری شما اجازه مشاهده معلومات مالی داشبورد را ندارد.',
            ),
        ).toBeInTheDocument();
    });

    it('does not reuse dashboard data for a different user', async () => {

        const view = renderPage();

        await waitForDashboard();

        setUser('owner', 2);

        mocks.get.mockImplementationOnce(
            () => new Promise(() => undefined),
        );

        view.rerender(<DashboardPage />);

        expect(
            screen.queryByRole('heading', {
                name: 'خزانه',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.getByText('در حال بارگیری داشبورد...'),
        ).toBeInTheDocument();

        await waitFor(() => {

            expect(
                mocks.get,
            ).toHaveBeenCalledTimes(2);
        });
    });


    it('switches dashboard content between languages', async () => {

        renderPage();

        await waitForDashboard();

        const requestCount = mocks.get.mock.calls.length;

        await act(async () => {

            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('heading', {
                name: 'Business Dashboard',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Business date: 2026-12-25'),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('heading', {
                name: 'Treasury',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('link', {
                name: 'Open Treasury',
            }),
        ).toHaveAttribute('href', '/treasury');

        expect(
            mocks.get,
        ).toHaveBeenCalledTimes(requestCount);

        await act(async () => {

            await changeAppLanguage('fa');
        });

        await waitForDashboard();

        expect(
            mocks.get,
        ).toHaveBeenCalledTimes(requestCount);
    });


    it('preserves selected chart currency and monetary values during translation', async () => {

        renderPage();

        await waitForDashboard();

        fireEvent.change(
            screen.getByRole('combobox'),
            {
                target: {
                    value: 'USD',
                },
            },
        );

        await act(async () => {

            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('combobox', {
                name: 'Financial trend currency',
            }),
        ).toHaveValue('USD');

        const table = screen.getByRole('table', {
            name: 'Daily financial trend data',
        });

        expect(
            within(table).getByText('-3.000000'),
        ).toBeInTheDocument();

        expect(
            within(table).getAllByRole('row'),
        ).toHaveLength(8);

        expect(
            screen.getAllByText('1,004.000000').length,
        ).toBeGreaterThan(0);
    });


    it('preserves viewer restrictions in English', async () => {

        setUser('viewer');

        renderPage();

        await waitForDashboard();

        await act(async () => {

            await changeAppLanguage('en');
        });

        expect(
            screen.getByText(
                'Your account does not have access to financial dashboard information.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('heading', {
                name: 'Treasury',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('heading', {
                name: 'Daily Financial Performance',
            }),
        ).not.toBeInTheDocument();
    });


    it('translates dashboard loading errors', async () => {

        mocks.get.mockRejectedValueOnce(
            new Error('Connection failed.'),
        );

        renderPage();

        await screen.findByRole('alert');

        await act(async () => {

            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Unable to load dashboard. Please try again.',
        );
    });


    it('supports dark mode', async () => {

        mocks.outlet.mockReturnValue({

            darkMode: true,

            pageTitle: 'Dashboard',
        });

        renderPage();

        await waitForDashboard();

        expect(
            screen.getByRole('heading', {
                name: 'خزانه',
            }).closest('section'),
        ).toHaveClass('bg-slate-900');
    });

    it('provides links to the relevant modules', async () => {

        renderPage();

        await waitForDashboard();

        expect(
            screen.getByRole('link', {
                name: 'باز کردن خزانه',
            }),
        ).toHaveAttribute('href', '/treasury');

        expect(
            screen.getByRole('link', {
                name: 'باز کردن مشتریان',
            }),
        ).toHaveAttribute('href', '/customers');

        expect(
            screen.getByRole('link', {
                name: 'باز کردن عملکرد مالی روزانه',
            }),
        ).toHaveAttribute('href', '/reports');
    });
});


describe('Dashboard monetary formatting', () => {

    it('preserves large decimal amounts without floating-point conversion', () => {

        expect(
            formatDashboardMoney('9007199254740993.123456'),
        ).toBe(
            '9,007,199,254,740,993.123456',
        );
    });

    it('preserves negative monetary amounts', () => {

        expect(
            formatDashboardMoney('-1250.250000'),
        ).toBe('-1,250.250000');
    });

    it('preserves six decimal places for zero', () => {

        expect(
            formatDashboardMoney('0.000000'),
        ).toBe('0.000000');
    });
});

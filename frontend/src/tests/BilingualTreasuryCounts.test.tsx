import {
    afterEach,
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    act,
    cleanup,
    render,
    screen,
    waitFor,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import CashCountManagement from '../features/treasury/components/CashCountManagement';

import { changeAppLanguage } from '../i18n';

import { formatBusinessDate } from '../lib/localization';


const mocks = vi.hoisted(() => ({

    useCashSessions: vi.fn(),
    useRegisterAccounts: vi.fn(),
    useCashCounts: vi.fn(),
    useSessionBalance: vi.fn(),
    useTreasuryPermissions: vi.fn(),

    recordOpening: vi.fn(),
    recordClosing: vi.fn(),
    closeSession: vi.fn(),

    refresh: vi.fn(),

}));


vi.mock('../hooks/useTreasury', () => ({

    useCashSessions: mocks.useCashSessions,

    useRegisterAccounts: mocks.useRegisterAccounts,

    useCashCounts: mocks.useCashCounts,

    useSessionBalance: mocks.useSessionBalance,

    useTreasuryPermissions: mocks.useTreasuryPermissions,

    useRecordOpeningCount: () => ({
        mutateAsync: mocks.recordOpening,
        isPending: false,
    }),

    useRecordClosingCount: () => ({
        mutateAsync: mocks.recordClosing,
        isPending: false,
    }),

    useCloseCashSession: () => ({
        mutateAsync: mocks.closeSession,
        isPending: false,
    }),

}));


const session = {

    id: 41,

    register_id: 10,

    register_code: 'MAIN-01',

    register_name: 'Main Register',

    business_date: '2026-12-25',

    status: 'open',

};


const afnAccount = {

    id: 7,

    register_id: 10,

    register_code: 'MAIN-01',

    currency: 'AFN',

    decimal_places: 2,

    account_code: '1100-AFN',

    account_name: 'Cash - AFN',

    is_active: true,

};


const usdAccount = {

    id: 8,

    register_id: 10,

    register_code: 'MAIN-01',

    currency: 'USD',

    decimal_places: 2,

    account_code: '1100-USD',

    account_name: 'Cash - USD',

    is_active: true,

};


const sessionBalance = {

    session_id: 41,

    register_account_id: 7,

    currency: 'AFN',

    opening_balance: '1250.50',

    expected_balance: '1500.00',

};


const openingCount = {

    id: 101,

    session_id: 41,

    register_account_id: 7,

    currency: 'AFN',

    count_type: 'opening',

    expected_amount: '1250.50',

    counted_amount: '1250.50',

    difference: '0.000000',

    difference_status: 'balanced',

    counted_by: 'admin',

};


const closingCount = {

    id: 102,

    session_id: 41,

    register_account_id: 7,

    currency: 'AFN',

    count_type: 'closing',

    expected_amount: '1500.00',

    counted_amount: '1499.25',

    difference: '-0.750000',

    difference_status: 'shortage',

    counted_by: 'admin',

};


function successfulQuery<T>(data: T) {

    return {

        data,

        isSuccess: true,

        isError: false,

        isPending: false,

        isFetching: false,

        refetch: mocks.refresh,

    };
}


async function switchLanguage(
    language: 'en' | 'fa',
) {

    await act(async () => {

        await changeAppLanguage(language);

    });
}


async function selectSession(
    user: ReturnType<typeof userEvent.setup>,
) {

    await user.selectOptions(

        screen.getByRole('combobox', {
            name: 'Select cash session',
        }),

        '41',
    );
}


beforeEach(async () => {

    vi.resetAllMocks();

    await switchLanguage('en');

    mocks.useTreasuryPermissions.mockReturnValue({

        canView: true,

        canOperate: true,

        canApproveDiscrepancy: true,

    });


    mocks.useCashSessions.mockReturnValue(
        successfulQuery([session]),
    );


    mocks.useRegisterAccounts.mockReturnValue(
        successfulQuery([afnAccount]),
    );


    mocks.useCashCounts.mockReturnValue(
        successfulQuery([]),
    );


    mocks.useSessionBalance.mockReturnValue(
        successfulQuery(sessionBalance),
    );


    mocks.recordOpening.mockResolvedValue(
        openingCount,
    );


    mocks.recordClosing.mockResolvedValue(
        closingCount,
    );


    mocks.closeSession.mockResolvedValue({

        ...session,

        status: 'closed',

    });
});


afterEach(async () => {

    cleanup();

    await switchLanguage('fa');

});


describe('Bilingual Treasury cash counts and session closing', () => {


    it('preserves opening count information and submits the original amount in Dari', async () => {

        const user = userEvent.setup();

        render(
            <CashCountManagement darkMode={false} />,
        );


        await selectSession(user);


        await user.selectOptions(

            screen.getByRole('combobox', {
                name: 'Currency account',
            }),

            '7',
        );


        await user.type(

            screen.getByRole('textbox', {
                name: 'Physical cash amount',
            }),

            '1250.50',
        );


        await user.type(

            screen.getByRole('textbox', {
                name: 'Count notes',
            }),

            'Opening verification',
        );


        await switchLanguage('fa');


        expect(

            screen.getByRole('heading', {
                name: 'شمارش نقدی و بستن جلسات صندوق',
            }),

        ).toBeInTheDocument();


        expect(

            screen.getByRole('combobox', {
                name: 'انتخاب جلسه صندوق',
            }),

        ).toHaveValue('41');


        expect(

            screen.getByRole('option', {

                name: `MAIN-01 - ${formatBusinessDate('2026-12-25')}`,

            }),

        ).toBeInTheDocument();


        expect(

            screen.getByRole('combobox', {
                name: 'حساب ارزی',
            }),

        ).toHaveValue('7');


        expect(

            screen.getByRole('textbox', {
                name: 'مبلغ پول نقد موجود',
            }),

        ).toHaveValue('1250.50');


        expect(

            screen.getByRole('textbox', {
                name: 'ملاحظات شمارش',
            }),

        ).toHaveValue('Opening verification');


        expect(

            screen.getByText('1,250.50 AFN'),

        ).toBeInTheDocument();


        await user.click(

            screen.getByRole('button', {
                name: 'ثبت شمارش نقدی',
            }),

        );


        await waitFor(() => {

            expect(
                mocks.recordOpening,
            ).toHaveBeenCalledExactlyOnceWith({

                session_id: 41,

                register_account_id: 7,

                counted_amount: '1250.50',

                notes: 'Opening verification',

            });
        });


        expect(

            await screen.findByRole('status'),

        ).toHaveTextContent(
            'شمارش نقدی شماره 101 ثبت شد.',
        );


        expect(
            screen.getByRole('status'),
        ).toHaveTextContent('متوازن');


        await switchLanguage('en');


        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Cash count #101 recorded.',
        );


        expect(
            mocks.recordClosing,
        ).not.toHaveBeenCalled();


        expect(
            mocks.closeSession,
        ).not.toHaveBeenCalled();

    });


    it('preserves closing count eligibility and monetary differences in both languages', async () => {

        const user = userEvent.setup();


        mocks.useRegisterAccounts.mockReturnValue(
            successfulQuery([
                afnAccount,
                usdAccount,
            ]),
        );


        mocks.useCashCounts.mockReturnValue(
            successfulQuery([openingCount]),
        );


        render(
            <CashCountManagement darkMode={false} />,
        );


        await selectSession(user);


        await user.selectOptions(

            screen.getByRole('combobox', {
                name: 'Count type',
            }),

            'closing',
        );


        expect(

            screen.getByRole('option', {
                name: 'AFN - 1100-AFN',
            }),

        ).toBeInTheDocument();


        expect(

            screen.queryByRole('option', {
                name: 'USD - 1100-USD',
            }),

        ).not.toBeInTheDocument();


        await user.selectOptions(

            screen.getByRole('combobox', {
                name: 'Currency account',
            }),

            '7',
        );


        await user.type(

            screen.getByRole('textbox', {
                name: 'Physical cash amount',
            }),

            '1499.25',
        );


        await switchLanguage('fa');


        expect(

            screen.getByRole('combobox', {
                name: 'نوع شمارش',
            }),

        ).toHaveValue('closing');


        expect(

            screen.getByRole('combobox', {
                name: 'حساب ارزی',
            }),

        ).toHaveValue('7');


        expect(

            screen.getByRole('textbox', {
                name: 'مبلغ پول نقد موجود',
            }),

        ).toHaveValue('1499.25');


        expect(

            screen.getByText('1,500.00 AFN'),

        ).toBeInTheDocument();


        await user.click(

            screen.getByRole('button', {
                name: 'ثبت شمارش نقدی',
            }),

        );


        await waitFor(() => {

            expect(
                mocks.recordClosing,
            ).toHaveBeenCalledExactlyOnceWith({

                session_id: 41,

                register_account_id: 7,

                counted_amount: '1499.25',

                notes: '',

            });
        });


        expect(

            await screen.findByRole('status'),

        ).toHaveTextContent('-0.750000');


        expect(

            screen.getByRole('status'),

        ).toHaveTextContent('کمبود');


        await switchLanguage('en');


        expect(

            screen.getByRole('status'),

        ).toHaveTextContent('Shortage');


        expect(
            mocks.recordOpening,
        ).not.toHaveBeenCalled();

    });


    it('translates existing currency precision errors without modifying the count amount', async () => {

        const user = userEvent.setup();


        render(
            <CashCountManagement darkMode={false} />,
        );


        await selectSession(user);


        await user.selectOptions(

            screen.getByRole('combobox', {
                name: 'Currency account',
            }),

            '7',
        );


        await user.type(

            screen.getByRole('textbox', {
                name: 'Physical cash amount',
            }),

            '100.001',
        );


        await user.click(

            screen.getByRole('button', {
                name: 'Record Cash Count',
            }),

        );


        expect(

            await screen.findByRole('alert'),

        ).toHaveTextContent(
            'This currency supports 2 decimal places.',
        );


        await switchLanguage('fa');


        expect(

            screen.getByRole('alert'),

        ).toHaveTextContent(
            'این اسعار تا 2 رقم اعشار را پشتیبانی می‌کند.',
        );


        expect(

            screen.getByRole('textbox', {
                name: 'مبلغ پول نقد موجود',
            }),

        ).toHaveValue('100.001');


        expect(
            mocks.recordOpening,
        ).not.toHaveBeenCalled();


        expect(
            mocks.recordClosing,
        ).not.toHaveBeenCalled();

    });


    it('preserves management approval requirements for cash discrepancies', async () => {

        const user = userEvent.setup();


        mocks.useCashCounts.mockReturnValue(

            successfulQuery([
                openingCount,
                closingCount,
            ]),

        );


        mocks.useTreasuryPermissions.mockReturnValue({

            canView: true,

            canOperate: true,

            canApproveDiscrepancy: false,

        });


        render(
            <CashCountManagement darkMode={false} />,
        );


        await selectSession(user);


        expect(

            screen.getByText(
                'An owner or manager must review and close this session.',
            ),

        ).toBeInTheDocument();


        expect(

            screen.getByRole('button', {
                name: 'Close Cash Session',
            }),

        ).toBeDisabled();


        await switchLanguage('fa');


        expect(

            screen.getByText(
                'مالک یا مدیر باید این جلسه را بررسی و بسته کند.',
            ),

        ).toBeInTheDocument();


        expect(

            screen.getByRole('button', {
                name: 'بستن جلسه صندوق',
            }),

        ).toBeDisabled();


        expect(

            screen.queryByRole('checkbox'),

        ).not.toBeInTheDocument();


        expect(

            screen.queryByRole('textbox', {
                name: 'توضیح دلیل مغایرت',
            }),

        ).not.toBeInTheDocument();


        expect(

            screen.getByText('-0.750000'),

        ).toBeInTheDocument();


        expect(

            screen.getByText('کمبود'),

        ).toBeInTheDocument();


        expect(
            mocks.closeSession,
        ).not.toHaveBeenCalled();

    });


    it('preserves discrepancy explanations and closure confirmation during language switching', async () => {

        const user = userEvent.setup();


        mocks.useCashCounts.mockReturnValue(

            successfulQuery([
                openingCount,
                closingCount,
            ]),

        );


        render(
            <CashCountManagement darkMode={false} />,
        );


        await selectSession(user);


        expect(

            screen.getByRole('button', {
                name: 'Close Cash Session',
            }),

        ).toBeDisabled();


        await user.type(

            screen.getByRole('textbox', {
                name: 'Discrepancy explanation',
            }),

            'Verified cash shortage',
        );


        await user.click(

            screen.getByRole('checkbox'),

        );


        await switchLanguage('fa');


        expect(

            screen.getByRole('textbox', {
                name: 'توضیح دلیل مغایرت',
            }),

        ).toHaveValue('Verified cash shortage');


        expect(

            screen.getByRole('checkbox'),

        ).toBeChecked();


        expect(

            screen.getByRole('button', {
                name: 'بستن جلسه صندوق',
            }),

        ).toBeEnabled();


        // Editing the reason must invalidate
        // the previous closure confirmation.

        await user.type(

            screen.getByRole('textbox', {
                name: 'توضیح دلیل مغایرت',
            }),

            ' - approved',
        );


        expect(

            screen.getByRole('checkbox'),

        ).not.toBeChecked();


        expect(

            screen.getByRole('button', {
                name: 'بستن جلسه صندوق',
            }),

        ).toBeDisabled();


        expect(
            mocks.closeSession,
        ).not.toHaveBeenCalled();


        await user.click(

            screen.getByRole('checkbox'),

        );


        await user.click(

            screen.getByRole('button', {
                name: 'بستن جلسه صندوق',
            }),

        );


        await waitFor(() => {

            expect(
                mocks.closeSession,
            ).toHaveBeenCalledExactlyOnceWith({

                id: 41,

                data: {

                    discrepancy_reason:
                        'Verified cash shortage - approved',

                },

            });
        });


        expect(

            await screen.findByRole('status'),

        ).toHaveTextContent(
            'جلسه شماره 41 صندوق MAIN-01 با موفقیت بسته شد.',
        );


        await switchLanguage('en');


        expect(

            screen.getByRole('status'),

        ).toHaveTextContent(
            'Session #41 for MAIN-01 closed successfully.',
        );

    });


    it('prevents session closure when required cash counts are incomplete', async () => {

        const user = userEvent.setup();


        mocks.useCashCounts.mockReturnValue(

            successfulQuery([openingCount]),

        );


        render(
            <CashCountManagement darkMode={false} />,
        );


        await selectSession(user);


        expect(

            screen.getByText(
                'All required opening and closing counts must be completed first.',
            ),

        ).toBeInTheDocument();


        expect(

            screen.getByRole('button', {
                name: 'Close Cash Session',
            }),

        ).toBeDisabled();


        await switchLanguage('fa');


        expect(

            screen.getByText(
                'ابتدا تمام شمارش‌های افتتاحیه و اختتامیه لازم باید تکمیل شوند.',
            ),

        ).toBeInTheDocument();


        expect(

            screen.getByRole('button', {
                name: 'بستن جلسه صندوق',
            }),

        ).toBeDisabled();


        expect(

            screen.queryByRole('checkbox'),

        ).not.toBeInTheDocument();


        expect(
            mocks.closeSession,
        ).not.toHaveBeenCalled();

    });


    it('preserves read-only permissions during language switching', async () => {

        const user = userEvent.setup();


        mocks.useTreasuryPermissions.mockReturnValue({

            canView: true,

            canOperate: false,

            canApproveDiscrepancy: false,

        });


        mocks.useCashCounts.mockReturnValue(

            successfulQuery([
                openingCount,
                closingCount,
            ]),

        );


        const { container, rerender } = render(

            <CashCountManagement darkMode={false} />,

        );


        await selectSession(user);


        expect(

            screen.getByRole('heading', {
                name: 'Recorded Cash Counts',
            }),

        ).toBeInTheDocument();


        expect(

            screen.queryByRole('button', {
                name: 'Record Cash Count',
            }),

        ).not.toBeInTheDocument();


        await switchLanguage('fa');


        expect(

            screen.getByRole('heading', {
                name: 'شمارش‌های نقدی ثبت‌شده',
            }),

        ).toBeInTheDocument();


        expect(

            screen.queryByRole('button', {
                name: 'ثبت شمارش نقدی',
            }),

        ).not.toBeInTheDocument();


        expect(

            screen.queryByRole('button', {
                name: 'بستن جلسه صندوق',
            }),

        ).not.toBeInTheDocument();


        mocks.useTreasuryPermissions.mockReturnValue({

            canView: false,

            canOperate: false,

            canApproveDiscrepancy: false,

        });


        rerender(
            <CashCountManagement darkMode={false} />,
        );


        expect(
            container,
        ).toBeEmptyDOMElement();


        await switchLanguage('en');


        expect(
            container,
        ).toBeEmptyDOMElement();


        expect(
            mocks.recordOpening,
        ).not.toHaveBeenCalled();


        expect(
            mocks.recordClosing,
        ).not.toHaveBeenCalled();


        expect(
            mocks.closeSession,
        ).not.toHaveBeenCalled();

    });

});

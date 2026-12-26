import {
    act,
    render,
    screen,
    within,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import {
    beforeEach,
    afterEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import { changeAppLanguage } from '../i18n';

import {
    loadPendingMovement,
    savePendingMovement,
} from '../lib/treasuryRecovery';

import type {
    PendingMovement,
} from '../lib/treasuryRecovery';

import CashMovementManagement from '../features/treasury/components/CashMovementManagement';


const mocks = vi.hoisted(() => ({
    useAuth: vi.fn(),
    useTreasuryPermissions: vi.fn(),
    useCashSessions: vi.fn(),
    useRegisterAccounts: vi.fn(),
    useCashCounts: vi.fn(),
    useRegisterAccountBalance: vi.fn(),
    useAllLedgerAccounts: vi.fn(),

    cashIn: vi.fn(),
    cashOut: vi.fn(),
    transfer: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.useAuth,
}));


vi.mock('../hooks/useAccounting', () => ({
    useAllLedgerAccounts: mocks.useAllLedgerAccounts,
}));


vi.mock('../hooks/useTreasury', () => ({
    useTreasuryPermissions:
        mocks.useTreasuryPermissions,

    useCashSessions:
        mocks.useCashSessions,

    useRegisterAccounts:
        mocks.useRegisterAccounts,

    useCashCounts:
        mocks.useCashCounts,

    useRegisterAccountBalance:
        mocks.useRegisterAccountBalance,

    useCashIn: () => ({
        isPending: false,
        mutateAsync: mocks.cashIn,
    }),

    useCashOut: () => ({
        isPending: false,
        mutateAsync: mocks.cashOut,
    }),

    useCashTransfer: () => ({
        isPending: false,
        mutateAsync: mocks.transfer,
    }),
}));


const reference =
    'ee376cf6-c2a6-4cc7-a3ad-605cf167dde4';


const sessions = [
    {
        id: 1,
        register_id: 1,
        register_code: 'MAIN-01',
        business_date: '2026-12-25',
        status: 'open',
    },
    {
        id: 2,
        register_id: 2,
        register_code: 'MAIN-02',
        business_date: '2026-12-25',
        status: 'open',
    },
    {
        id: 3,
        register_id: 3,
        register_code: 'MAIN-03',
        business_date: '2026-12-24',
        status: 'open',
    },
];


const accounts = [
    {
        id: 11,
        register_id: 1,
        currency_id: 1,
        currency: 'USD',
        account_id: 51,
        account_code: '1100-USD-01',
        decimal_places: 2,
        is_active: true,
    },
    {
        id: 12,
        register_id: 1,
        currency_id: 2,
        currency: 'AFN',
        account_id: 52,
        account_code: '1100-AFN-01',
        decimal_places: 2,
        is_active: true,
    },
    {
        id: 21,
        register_id: 2,
        currency_id: 1,
        currency: 'USD',
        account_id: 61,
        account_code: '1100-USD-02',
        decimal_places: 2,
        is_active: true,
    },
    {
        id: 31,
        register_id: 3,
        currency_id: 1,
        currency: 'USD',
        account_id: 71,
        account_code: '1100-USD-03',
        decimal_places: 2,
        is_active: true,
    },
];


const ledgerAccounts = [{
    id: 100,
    code: '3100-USD',
    name_en: 'Owner Capital',
    name_fa: 'سرمایه مالک',
    parent_code: '3100',
    currency: 1,
    is_active: true,
    is_postable: true,
}];


function successfulQuery<T>(data: T) {

    return {
        data,
        isSuccess: true,
        isError: false,
        isPending: false,
        isFetching: false,
    };
}


async function switchLanguage(
    language: 'en' | 'fa',
) {

    await act(async () => {
        await changeAppLanguage(language);
    });
}


beforeEach(async () => {

    vi.resetAllMocks();

    localStorage.clear();

    await switchLanguage('en');

    vi.spyOn(window, 'confirm')
        .mockReturnValue(true);

    mocks.useAuth.mockReturnValue({
        user: {
            id: 1,
            is_active: true,
        },
    });

    mocks.useTreasuryPermissions.mockReturnValue({
        canMoveCash: true,
    });

    mocks.useCashSessions.mockReturnValue(
        successfulQuery(sessions),
    );

    mocks.useRegisterAccounts.mockReturnValue(
        successfulQuery(accounts),
    );

    mocks.useCashCounts.mockImplementation(
        (filters) => {

            if (filters.session_id === 1) {

                return successfulQuery([
                    {
                        register_account_id: 11,
                        count_type: 'opening',
                    },
                    {
                        register_account_id: 12,
                        count_type: 'opening',
                    },
                    {
                        register_account_id: 12,
                        count_type: 'closing',
                    },
                ]);
            }

            if (filters.session_id === 2) {

                return successfulQuery([{
                    register_account_id: 21,
                    count_type: 'opening',
                }]);
            }

            return successfulQuery([]);
        },
    );

    mocks.useRegisterAccountBalance.mockReturnValue(
        successfulQuery({
            currency: 'USD',
            balance: '1004.123456',
        }),
    );

    mocks.useAllLedgerAccounts.mockReturnValue(
        successfulQuery(ledgerAccounts),
    );

    mocks.cashIn.mockImplementation(
        async (payload) => ({
            id: 99,
            reference: payload.reference,
            transaction_type: 'cash_in',
            created_by_id: 1,
            amount: payload.amount,
            currency: 'USD',
            journal_entry_number: 'JE-TEST-01',
        }),
    );

    mocks.cashOut.mockImplementation(
        async (payload) => ({
            id: 100,
            reference: payload.reference,
            transaction_type: 'cash_out',
            created_by_id: 1,
            amount: payload.amount,
            currency: 'USD',
            journal_entry_number: 'JE-TEST-02',
        }),
    );

    mocks.transfer.mockImplementation(
        async (payload) => ({
            id: 101,
            reference: payload.reference,
            transaction_type: 'transfer',
            created_by_id: 1,
            amount: payload.amount,
            currency: 'USD',
            journal_entry_number: 'JE-TEST-03',
        }),
    );
});


afterEach(async () => {

    vi.restoreAllMocks();

    localStorage.clear();

    await switchLanguage('fa');
});


async function fillCashInForm(
    amount = '100.25',
) {

    const user = userEvent.setup();

    await user.selectOptions(
        screen.getByLabelText('Cash session'),
        '1',
    );

    await user.selectOptions(
        screen.getByLabelText('Currency account'),
        '11',
    );

    await user.selectOptions(
        screen.getByLabelText('Counterpart ledger account'),
        '100',
    );

    await user.type(
        screen.getByLabelText('Amount USD'),
        amount,
    );

    await user.type(
        screen.getByLabelText('Transaction description'),
        'Test cash movement',
    );

    return user;
}


describe('Bilingual Treasury cash movements', () => {

    it('preserves cash deposit information and financial payloads during language switching', async () => {

        render(
            <CashMovementManagement darkMode={false} />,
        );

        const user = await fillCashInForm();

        await switchLanguage('fa');

        expect(
            screen.getByLabelText('جلسه صندوق'),
        ).toHaveValue('1');

        expect(
            screen.getByLabelText('حساب ارزی'),
        ).toHaveValue('11');

        expect(
            screen.getByLabelText('حساب مقابل دفتر حسابداری'),
        ).toHaveValue('100');

        expect(
            screen.getByLabelText('مبلغ USD'),
        ).toHaveValue('100.25');

        expect(
            screen.getByLabelText('توضیحات معامله'),
        ).toHaveValue('Test cash movement');

        expect(
            screen.getByText('1,004.123456 USD'),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('option', {
                name: '3100-USD - سرمایه مالک',
            }),
        ).toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'ثبت دریافت نقدی',
            }),
        );

        expect(
            await screen.findByText(
                'معامله با موفقیت ثبت شد.',
            ),
        ).toBeInTheDocument();

        expect(mocks.cashIn).toHaveBeenCalledTimes(1);

        expect(mocks.cashIn).toHaveBeenCalledWith({
            reference: expect.any(String),
            session_id: 1,
            register_account_id: 11,
            counterpart_account_id: 100,
            amount: '100.25',
            description: 'Test cash movement',
        });

        expect(loadPendingMovement(1)).toBeNull();

        await switchLanguage('en');

        expect(
            screen.getByText(
                'Transaction recorded successfully.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Journal: JE-TEST-01'),
        ).toBeInTheDocument();

        expect(mocks.cashIn).toHaveBeenCalledTimes(1);
    });


    it('preserves transfer eligibility and selected destinations in both languages', async () => {

        const user = userEvent.setup();

        render(
            <CashMovementManagement darkMode={false} />,
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Cash Transfer',
            }),
        );

        await user.selectOptions(
            screen.getByLabelText('Source session'),
            '1',
        );

        expect(
            within(
                screen.getByLabelText('Currency account'),
            ).queryByRole('option', {
                name: /1100-AFN-01/,
            }),
        ).not.toBeInTheDocument();

        await user.selectOptions(
            screen.getByLabelText('Currency account'),
            '11',
        );

        expect(
            within(
                screen.getByLabelText('Destination session'),
            ).queryByRole('option', {
                name: 'MAIN-03',
            }),
        ).not.toBeInTheDocument();

        await user.selectOptions(
            screen.getByLabelText('Destination session'),
            '2',
        );

        await user.selectOptions(
            screen.getByLabelText('Destination currency account'),
            '21',
        );

        await user.type(
            screen.getByLabelText('Amount USD'),
            '25.50',
        );

        await user.type(
            screen.getByLabelText('Transaction description'),
            'Transfer test',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('button', {
                name: 'انتقال نقدی',
            }),
        ).toHaveAttribute('aria-pressed', 'true');

        expect(
            screen.getByLabelText('جلسه مبدأ'),
        ).toHaveValue('1');

        expect(
            screen.getByLabelText('جلسه مقصد'),
        ).toHaveValue('2');

        expect(
            screen.getByLabelText('حساب ارزی مقصد'),
        ).toHaveValue('21');

        await user.click(
            screen.getByRole('button', {
                name: 'ثبت انتقال نقدی',
            }),
        );

        expect(
            await screen.findByText(
                'معامله با موفقیت ثبت شد.',
            ),
        ).toBeInTheDocument();

        expect(mocks.transfer).toHaveBeenCalledTimes(1);

        expect(mocks.transfer).toHaveBeenCalledWith({
            reference: expect.any(String),
            source_session_id: 1,
            source_register_account_id: 11,
            destination_session_id: 2,
            destination_register_account_id: 21,
            amount: '25.50',
            description: 'Transfer test',
        });

        expect(mocks.cashIn).not.toHaveBeenCalled();
        expect(mocks.cashOut).not.toHaveBeenCalled();
    });


    it('translates currency precision errors without modifying amounts', async () => {

        render(
            <CashMovementManagement darkMode={false} />,
        );

        const user = await fillCashInForm(
            '10.123',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Record Cash In',
            }),
        );

        expect(
            await screen.findByText(
                'This currency supports 2 decimal places.',
            ),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'این واحد پولی از 2 رقم اعشار پشتیبانی می‌کند.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('مبلغ USD'),
        ).toHaveValue('10.123');

        expect(mocks.cashIn).not.toHaveBeenCalled();
    });


    it('preserves recovery locks and retries an unchanged pending withdrawal', async () => {

        const pending: PendingMovement = {
            type: 'cash_out',
            payload: {
                reference,
                session_id: 1,
                register_account_id: 11,
                counterpart_account_id: 100,
                amount: '20.50',
                description: 'Original withdrawal',
            },
        };

        savePendingMovement(1, pending);

        const user = userEvent.setup();

        render(
            <CashMovementManagement darkMode={false} />,
        );

        expect(
            screen.getByText(
                'Transaction requires verification',
            ),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'معامله نیاز به بررسی دارد',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                `شماره مرجع: ${reference}`,
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'ثبت دریافت نقدی',
            }),
        ).toBeDisabled();

        expect(
            screen.getByRole('button', {
                name: 'انتقال نقدی',
            }),
        ).toBeDisabled();

        expect(
            loadPendingMovement(1),
        ).toEqual(pending);

        await user.click(
            screen.getByRole('button', {
                name: 'تلاش مجدد معامله اصلی',
            }),
        );

        expect(
            await screen.findByText(
                'معامله با موفقیت ثبت شد.',
            ),
        ).toBeInTheDocument();

        expect(mocks.cashOut).toHaveBeenCalledTimes(1);

        expect(mocks.cashOut).toHaveBeenCalledWith(
            pending.payload,
        );

        expect(mocks.cashIn).not.toHaveBeenCalled();
        expect(mocks.transfer).not.toHaveBeenCalled();

        expect(loadPendingMovement(1)).toBeNull();
    });


    it('blocks replacement transactions when recovery storage is invalid', async () => {

        localStorage.setItem(
            'exchangewise:treasury:pending:v1:1',
            'invalid-json',
        );

        render(
            <CashMovementManagement darkMode={false} />,
        );

        expect(
            screen.getByText(
                'Transaction recovery is blocked',
            ),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'بازیابی معامله مسدود شده است',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'معلومات ذخیره‌شده بازیابی معامله نامعتبر است.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'ثبت دریافت نقدی',
            }),
        ).toBeDisabled();

        expect(
            localStorage.getItem(
                'exchangewise:treasury:pending:v1:1',
            ),
        ).toBe('invalid-json');

        expect(mocks.cashIn).not.toHaveBeenCalled();
        expect(mocks.cashOut).not.toHaveBeenCalled();
        expect(mocks.transfer).not.toHaveBeenCalled();
    });


    it('preserves cash movement permissions in both languages', async () => {

        mocks.useTreasuryPermissions.mockReturnValue({
            canMoveCash: false,
        });

        const { container } = render(
            <CashMovementManagement darkMode={false} />,
        );

        expect(container).toBeEmptyDOMElement();

        await switchLanguage('fa');

        expect(container).toBeEmptyDOMElement();

        expect(mocks.cashIn).not.toHaveBeenCalled();
        expect(mocks.cashOut).not.toHaveBeenCalled();
        expect(mocks.transfer).not.toHaveBeenCalled();
    });
});

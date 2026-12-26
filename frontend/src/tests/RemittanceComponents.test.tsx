import { changeAppLanguage } from '../i18n';
import {
    act,
    render,
    screen,
    waitFor,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import {
    afterEach,
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import RegistrationForm from '../features/remittances/components/RemittanceRegistrationForm';

import RemittanceActions from '../features/remittances/components/RemittanceActions';

import {
    loadPendingRemittance,
    savePendingRemittance,
} from '../lib/remittanceRecovery';

import type {
    RemittanceDetail,
    RemittanceCreate,
    CommissionPreview,
} from '../types/remittances';


const mocks = vi.hoisted(() => ({
    useAuth: vi.fn(),
    usePartnerAccounts: vi.fn(),
    useCashSessions: vi.fn(),
    useRegisterAccounts: vi.fn(),
    useCashCounts: vi.fn(),
    useRegisterAccountBalance: vi.fn(),
    useRemittance: vi.fn(),
    preview: vi.fn(),
    register: vi.fn(),
    payout: vi.fn(),
    confirm: vi.fn(),
    cancel: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.useAuth,
}));

vi.mock('../hooks/usePartners', () => ({
    usePartnerAccounts: mocks.usePartnerAccounts,
    partnerKeys: { all: ['partners'] },
}));

vi.mock('../hooks/useTreasury', () => ({
    useCashSessions: mocks.useCashSessions,
    useRegisterAccounts: mocks.useRegisterAccounts,
    useCashCounts: mocks.useCashCounts,
    useRegisterAccountBalance: mocks.useRegisterAccountBalance,
    treasuryKeys: { all: ['treasury'] },
}));

vi.mock('../hooks/useRemittances', async (importOriginal) => {

    const actual = await importOriginal<
        typeof import('../hooks/useRemittances')
    >();

    return {
        ...actual,
        useRemittance: mocks.useRemittance,
        useCommissionPreview: () => ({
            mutateAsync: mocks.preview,
        }),
        useCreateRemittance: () => ({
            mutateAsync: mocks.register,
        }),
        usePayoutRemittance: () => ({
            mutateAsync: mocks.payout,
        }),
        useConfirmRemittance: () => ({
            mutateAsync: mocks.confirm,
        }),
        useCancelRemittance: () => ({
            mutateAsync: mocks.cancel,
        }),
    };
});

vi.mock('../services/remittances', () => ({
    remittanceService: {},
}));

vi.mock(
    '../features/remittances/components/RemittanceDetailPanel',
    () => ({
        default: ({ detail }: { detail: RemittanceDetail }) => (
            <div>Current status: {detail.status}</div>
        ),
    }),
);


const reference = 'ee376cf6-c2a6-4cc7-a3ad-605cf167dde4';


vi.mock('../lib/treasuryMoney', () => ({
    createTransactionReference: () => reference,
}));


const preview: CommissionPreview = {
    partner_account_id: 1,
    partner_id: 1,
    currency_id: 1,
    currency_code: 'USD',
    direction: 'incoming',
    commission_rule_id: 1,
    commission_mode: 'automatic',
    commission_method: 'added',
    amount: '100.00',
    standard_commission: '2.00',
    sender_commission: '1.00',
    receiver_commission: '1.00',
    commission_discount: '0.00',
    total_commission: '2.00',
    customer_amount: '102.00',
    payout_amount: '100.00',
    calculated_at: '2026-12-20T10:00:00Z',
};


const detail: RemittanceDetail = {
    ...preview,
    id: 1,
    reference,
    number: '1',
    external_reference: 'TEST-001',
    partner_code: 'M07TEST',
    partner_name: 'Test Partner',
    status: 'pending',
    sender_name: 'Test Sender',
    receiver_name: 'Test Receiver',
    sender_phone: '',
    receiver_phone: '',
    commission_reason: '',
    commission_authorized_by_id: null,
    business_date: '2026-12-20',
    operator: 'admin',
    notes: '',
    payments: [],
    events: [],
    created_at: '2026-12-20T10:00:00Z',
    updated_at: '2026-12-20T10:00:00Z',
};


function setRole(role: string) {

    mocks.useAuth.mockReturnValue({
        user: {
            id: 1,
            username: 'admin',
            role,
            is_active: true,
        },
    });

}


function successfulQuery<T>(data: T) {

    return {
        data,
        isSuccess: true,
        isError: false,
        isPending: false,
        isFetching: false,
    };

}


beforeEach(async () => {

    vi.resetAllMocks();
    localStorage.clear();

    await changeAppLanguage('en');

    setRole('owner');

    vi.spyOn(window, 'confirm').mockReturnValue(true);

    mocks.usePartnerAccounts.mockReturnValue(
        successfulQuery({
            count: 1,
            has_next: false,
            results: [{
                id: 1,
                partner_id: 1,
                partner_code: 'M07TEST',
                partner_name: 'Test Partner',
                currency_id: 1,
                currency: 'USD',
                decimal_places: 2,
                is_active: true,
            }],
        }),
    );

    mocks.useCashSessions.mockReturnValue(
        successfulQuery([{
            id: 2,
            register_id: 1,
            register_code: 'MAIN-02',
            business_date: '2026-12-20',
            status: 'open',
        }]),
    );

    mocks.useRegisterAccounts.mockReturnValue(
        successfulQuery([{
            id: 3,
            register_id: 1,
            currency_id: 1,
            is_active: true,
        }]),
    );

    mocks.useCashCounts.mockReturnValue(
        successfulQuery([{
            register_account_id: 3,
            count_type: 'opening',
        }]),
    );

    mocks.useRegisterAccountBalance.mockReturnValue(
        successfulQuery({
            balance: '1000.00',
        }),
    );

    mocks.useRemittance.mockReturnValue(
        successfulQuery(detail),
    );

    mocks.preview.mockImplementation(async (request) => ({
        ...preview,
        direction: request.direction,
    }));

    mocks.register.mockImplementation(
        async (request: RemittanceCreate) => ({
            ...detail,
            ...request,
        }),
    );

});


afterEach(async () => {

    vi.restoreAllMocks();

    await act(async () => {
        await changeAppLanguage('fa');
    });
});


async function fillIncomingForm() {

    const user = userEvent.setup();

    await user.click(
        screen.getByRole('button', {
            name: 'Incoming remittance',
        }),
    );

    await user.selectOptions(
        screen.getByLabelText('Partner currency account'),
        '1',
    );

    await user.type(
        screen.getByLabelText('Sender name'),
        'Test Sender',
    );

    await user.type(
        screen.getByLabelText('Receiver name'),
        'Test Receiver',
    );

    await user.type(
        screen.getByLabelText('External reference'),
        'TEST-001',
    );

    await user.type(
        screen.getByLabelText(/Amount USD/i),
        '100.00',
    );

    return user;

}


describe('Remittance registration component', () => {

    it('preserves registration data and commission preview during language switching', async () => {

        render(<RegistrationForm darkMode={false} />);

        const user = await fillIncomingForm();

        await user.click(
            screen.getByRole('button', {
                name: 'Calculate commission',
            }),
        );

        expect(
            await screen.findByText('Commission preview'),
        ).toBeInTheDocument();

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText('پیش‌نمایش کمیشن'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('نام فرستنده'),
        ).toHaveValue('Test Sender');

        expect(
            screen.getByLabelText('نام گیرنده'),
        ).toHaveValue('Test Receiver');

        expect(
            screen.getByLabelText('مرجع خارجی'),
        ).toHaveValue('TEST-001');

        expect(
            screen.getByLabelText('مبلغ USD'),
        ).toHaveValue('100.00');

        expect(
            screen.getAllByText('100.00 USD').length,
        ).toBeGreaterThan(0);

        expect(mocks.preview).toHaveBeenCalledTimes(1);

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByText('Commission preview'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText(/Amount USD/i),
        ).toHaveValue('100.00');

        expect(mocks.register).not.toHaveBeenCalled();
    });


    it('translates existing registration validation errors', async () => {

        render(<RegistrationForm darkMode={false} />);

        const user = await fillIncomingForm();

        await user.clear(
            screen.getByLabelText(/Amount USD/i),
        );

        await user.type(
            screen.getByLabelText(/Amount USD/i),
            'invalid',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Calculate commission',
            }),
        );

        expect(
            await screen.findByText(
                'Enter a valid monetary amount.',
            ),
        ).toBeInTheDocument();

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText('یک مبلغ معتبر وارد کنید.'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('مبلغ USD'),
        ).toHaveValue('invalid');

        expect(mocks.preview).not.toHaveBeenCalled();
        expect(mocks.register).not.toHaveBeenCalled();
    });


    it('preserves recovery locks during language switching', async () => {

        savePendingRemittance(1, {
            action: 'register',
            reference,
        });

        render(<RegistrationForm darkMode={false} />);

        expect(
            screen.getByText('Pending remittance recovery'),
        ).toBeInTheDocument();

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText(
                'بازیابی حواله در انتظار بررسی',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'محاسبه کمیشن',
            }),
        ).toBeDisabled();

        expect(loadPendingRemittance(1)).toEqual({
            action: 'register',
            reference,
        });

        expect(mocks.register).not.toHaveBeenCalled();

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('button', {
                name: 'Calculate commission',
            }),
        ).toBeDisabled();
    });



    it('hides financial registration from accountants', () => {

        setRole('accountant');

        render(<RegistrationForm darkMode={false} />);

        expect(
            screen.queryByText('New remittance'),
        ).not.toBeInTheDocument();

    });


    it('allows the owner to register remittances', () => {

        render(<RegistrationForm darkMode={false} />);

        expect(
            screen.getByText('New remittance'),
        ).toBeInTheDocument();

    });


    it('requests open cash sessions for the Kabul business date', () => {

        render(<RegistrationForm darkMode={false} />);

        expect(
            mocks.useCashSessions,
        ).toHaveBeenCalledWith({
            status: 'open',
            business_date: expect.stringMatching(/^\d{4}-\d{2}-\d{2}$/),
        });

    });


    it('disables registration while an earlier operation needs recovery', () => {

        savePendingRemittance(1, {
            action: 'register',
            reference,
        });

        render(<RegistrationForm darkMode={false} />);

        expect(
            screen.getByText('Pending remittance recovery'),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'Calculate commission',
            }),
        ).toBeDisabled();

    });


    it('calculates commission and invalidates preview after editing', async () => {

        render(<RegistrationForm darkMode={false} />);

        const user = await fillIncomingForm();

        await user.click(
            screen.getByRole('button', {
                name: 'Calculate commission',
            }),
        );

        expect(
            await screen.findByText('Commission preview'),
        ).toBeInTheDocument();

        expect(mocks.preview).toHaveBeenCalledWith({
            partner_account_id: 1,
            direction: 'incoming',
            amount: '100.00',
            commission_method: 'added',
            commission_mode: 'automatic',
            manual_commission: null,
            sender_discount: '0',
        });

        await user.clear(screen.getByLabelText(/Amount USD/i));

        expect(
            screen.queryByText('Commission preview'),
        ).not.toBeInTheDocument();

    });


    it('registers a remittance and refreshes its recorded status', async () => {

        const view = render(
            <RegistrationForm darkMode={false} />,
        );

        const user = await fillIncomingForm();

        await user.click(
            screen.getByRole('button', {
                name: 'Calculate commission',
            }),
        );

        await user.click(
            await screen.findByRole('button', {
                name: 'Register remittance',
            }),
        );

        expect(
            await screen.findByText('Current status: pending'),
        ).toBeInTheDocument();

        expect(mocks.register).toHaveBeenCalledTimes(1);

        expect(mocks.register).toHaveBeenCalledWith(
            expect.objectContaining({
                direction: 'incoming',
                reference,
                session_id: null,
                partner_account_id: 1,
                amount: '100.00',
                sender_name: 'Test Sender',
                receiver_name: 'Test Receiver',
            }),
        );

        expect(loadPendingRemittance(1)).toBeNull();

        expect(mocks.useRemittance).toHaveBeenCalledWith(1);

        mocks.useRemittance.mockReturnValue(
            successfulQuery({
                ...detail,
                status: 'cancelled',
            }),
        );

        view.rerender(
            <RegistrationForm darkMode={false} />,
        );

        expect(
            screen.getByText('Current status: cancelled'),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('Current status: pending'),
        ).not.toBeInTheDocument();

    });

});


describe('Remittance operations component', () => {

    it('preserves cancellation information and refund safeguards during language switching', async () => {

        render(
            <RemittanceActions
                darkMode={false}
                detail={{ ...detail, direction: 'outgoing' }}
            />,
        );

        const user = userEvent.setup();

        await user.selectOptions(
            screen.getByLabelText('Operation'),
            'cancel',
        );

        await user.selectOptions(
            screen.getByLabelText('Open cash session'),
            '2',
        );

        await user.type(
            screen.getByLabelText('Cancellation reason'),
            'Test refund',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Confirm cancellation',
            }),
        );

        expect(
            await screen.findByText(
                'Confirm that the partner has not paid the recipient.',
            ),
        ).toBeInTheDocument();

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByLabelText('عملیات'),
        ).toHaveValue('cancel');

        expect(
            screen.getByLabelText('جلسه باز صندوق'),
        ).toHaveValue('2');

        expect(
            screen.getByLabelText('دلیل لغو'),
        ).toHaveValue('Test refund');

        expect(
            screen.getByText(
                'تأیید کنید که صراف همکار به گیرنده پول پرداخت نکرده است.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('checkbox'),
        ).not.toBeChecked();

        expect(mocks.cancel).not.toHaveBeenCalled();

        await user.click(
            screen.getByRole('checkbox'),
        );

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('checkbox'),
        ).toBeChecked();

        expect(
            screen.getByLabelText('Cancellation reason'),
        ).toHaveValue('Test refund');

        expect(mocks.cancel).not.toHaveBeenCalled();
    });


    it('confirms an outgoing remittance in Dari without changing the request payload', async () => {

        mocks.confirm.mockResolvedValue({
            ...detail,
            direction: 'outgoing',
            status: 'paid',
        });

        render(
            <RemittanceActions
                darkMode={false}
                detail={{ ...detail, direction: 'outgoing' }}
            />,
        );

        const user = userEvent.setup();

        await user.type(
            screen.getByLabelText('Partner confirmation'),
            'Partner confirms payment',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByLabelText('تأییدیه صراف همکار'),
        ).toHaveValue('Partner confirms payment');

        await user.click(
            screen.getByRole('button', {
                name: 'تأیید پرداخت',
            }),
        );

        expect(
            await screen.findByText(
                'حواله با موفقیت پرداخت شد.',
            ),
        ).toBeInTheDocument();

        expect(mocks.confirm).toHaveBeenCalledTimes(1);

        expect(mocks.confirm).toHaveBeenCalledWith({
            id: 1,
            data: {
                confirmation: 'Partner confirms payment',
            },
        });

        expect(loadPendingRemittance(1)).toBeNull();

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByText(
                'Remittance paid successfully.',
            ),
        ).toBeInTheDocument();

        expect(mocks.confirm).toHaveBeenCalledTimes(1);
    });


    it('preserves unresolved operation locks in both languages', async () => {

        savePendingRemittance(1, {
            action: 'confirm',
            remittanceId: 1,
        });

        render(
            <RemittanceActions
                darkMode={false}
                detail={{ ...detail, direction: 'outgoing' }}
            />,
        );

        expect(
            screen.getByRole('button', {
                name: 'Confirm payout',
            }),
        ).toBeDisabled();

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText(
                'یک عملیات نیاز به بررسی دارد. قبل از ادامه، بخش بازیابی بالا را بررسی کنید.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'تأیید پرداخت',
            }),
        ).toBeDisabled();

        expect(loadPendingRemittance(1)).toEqual({
            action: 'confirm',
            remittanceId: 1,
        });

        expect(mocks.confirm).not.toHaveBeenCalled();
        expect(mocks.payout).not.toHaveBeenCalled();
        expect(mocks.cancel).not.toHaveBeenCalled();

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('button', {
                name: 'Confirm payout',
            }),
        ).toBeDisabled();
    });



    it('hides financial operations from cashiers', () => {

        setRole('cashier');

        render(
            <RemittanceActions
                darkMode={false}
                detail={detail}
            />,
        );

        expect(
            screen.queryByText('Remittance operations'),
        ).not.toBeInTheDocument();

    });


    it('prevents additional financial actions on finalized records', () => {

        render(
            <RemittanceActions
                darkMode={false}
                detail={{ ...detail, status: 'paid' }}
            />,
        );

        expect(
            screen.getByText(/No further financial operations/),
        ).toBeInTheDocument();

        expect(
            screen.queryByLabelText('Operation'),
        ).not.toBeInTheDocument();

    });


    it('requires an eligible cash session for incoming payout', () => {

        render(
            <RemittanceActions
                darkMode={false}
                detail={detail}
            />,
        );

        expect(
            screen.getByRole('button', {
                name: 'Pay recipient',
            }),
        ).toBeDisabled();

        expect(mocks.payout).not.toHaveBeenCalled();

    });


    it('confirms outgoing remittances without a cash session', async () => {

        mocks.confirm.mockResolvedValue({
            ...detail,
            direction: 'outgoing',
            status: 'paid',
        });

        render(
            <RemittanceActions
                darkMode={false}
                detail={{ ...detail, direction: 'outgoing' }}
            />,
        );

        const user = userEvent.setup();

        await user.type(
            screen.getByLabelText('Partner confirmation'),
            'Partner confirms payment',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Confirm payout',
            }),
        );

        await waitFor(() => {

            expect(mocks.confirm).toHaveBeenCalledWith({
                id: 1,
                data: {
                    confirmation: 'Partner confirms payment',
                },
            });

        });

        expect(
            await screen.findByText('Remittance paid successfully.'),
        ).toBeInTheDocument();

        expect(mocks.payout).not.toHaveBeenCalled();

        expect(loadPendingRemittance(1)).toBeNull();

    });


    it('blocks outgoing refunds without partner unpaid confirmation', async () => {

        render(
            <RemittanceActions
                darkMode={false}
                detail={{ ...detail, direction: 'outgoing' }}
            />,
        );

        const user = userEvent.setup();

        await user.selectOptions(
            screen.getByLabelText('Operation'),
            'cancel',
        );

        await user.selectOptions(
            screen.getByLabelText('Open cash session'),
            '2',
        );

        await user.type(
            screen.getByLabelText('Cancellation reason'),
            'Test refund',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Confirm cancellation',
            }),
        );

        expect(
            await screen.findByText(
                'Confirm that the partner has not paid the recipient.',
            ),
        ).toBeInTheDocument();

        expect(mocks.cancel).not.toHaveBeenCalled();

    });

});

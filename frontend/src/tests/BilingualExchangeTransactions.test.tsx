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
    fireEvent,
    render,
    screen,
    waitFor,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import ExchangeTransactionForm from '../features/exchange/components/ExchangeTransactionForm';

import ExchangeTransactionHistory from '../features/exchange/components/ExchangeTransactionHistory';

import {
    changeAppLanguage,
} from '../i18n';

import {
    loadPendingExchange,
    savePendingExchange,
} from '../lib/exchangeRecovery';

import type { ExchangeCreate } from '../types/exchange';


const mocks = vi.hoisted(() => ({
    preview: vi.fn(),
    create: vi.fn(),
    history: vi.fn(),
    detail: vi.fn(),
    permissions: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: () => ({
        user: {
            id: 1,
            role: 'owner',
            is_active: true,
        },
    }),
}));


vi.mock('../hooks/useCurrencies', () => ({

    useCurrentRates: () => ({
        isSuccess: true,
        isError: false,
        data: {
            results: [
                {
                    id: 1,
                    base_currency: 1,
                    quote_currency: 2,
                    base_currency_code: 'USD',
                    quote_currency_code: 'AFN',
                    unit_quantity: 1,
                    buy_rate: '70.25',
                    sell_rate: '70.50',
                },
            ],
        },
    }),
}));


vi.mock('../hooks/useTreasury', () => ({

    useCashSessions: () => ({
        isSuccess: true,
        isError: false,
        data: [
            {
                id: 1,
                register_id: 1,
                register_code: 'MAIN',
                business_date: '2026-12-25',
            },
        ],
    }),

    useRegisterAccounts: () => ({
        isSuccess: true,
        isError: false,
        data: [
            {
                id: 1,
                register_id: 1,
                currency_id: 1,
                currency: 'USD',
                decimal_places: 2,
                is_active: true,
            },
            {
                id: 2,
                register_id: 1,
                currency_id: 2,
                currency: 'AFN',
                decimal_places: 2,
                is_active: true,
            },
        ],
    }),

    useCashCounts: () => ({
        isSuccess: true,
        isError: false,
        data: [
            {
                register_account_id: 1,
                count_type: 'opening',
            },
            {
                register_account_id: 2,
                count_type: 'opening',
            },
        ],
    }),

    useRegisterAccountBalance: () => ({
        isSuccess: true,
        data: {
            balance: '100000.000000',
        },
    }),
}));


vi.mock('../hooks/useExchange', () => ({

    useExchangePermissions: mocks.permissions,

    useExchangePreview: () => ({
        mutateAsync: mocks.preview,
    }),

    useCreateExchangeTransaction: () => ({
        mutateAsync: mocks.create,
    }),

    useExchangeTransactions: mocks.history,

    useExchangeTransaction: mocks.detail,
}));


const pending: ExchangeCreate = {

    reference: '12345678-1234-4123-8123-123456789abc',

    transaction_type: 'buy',

    session_id: 1,

    exchange_rate_id: 1,

    base_amount: '100.25',

    notes: 'Recovery test',
};


const transaction = {

    id: 7,

    reference: pending.reference,

    business_date: '2026-12-25',

    session_id: 1,

    register_code: 'MAIN',

    transaction_type: 'buy',

    base_amount: '100.000000',

    base_currency: 'USD',

    quote_amount: '7025.000000',

    quote_currency: 'AFN',

    applied_rate: '70.250000',

    unit_quantity: 1,

    created_by: 'admin',

    created_by_id: 1,

    incoming_movement_id: 1,

    outgoing_movement_id: 2,

    incoming_journal_number: 'J-001',

    outgoing_journal_number: 'J-002',

    created_at: '2026-12-25T10:00:00Z',

    notes: 'Test transaction',
};


beforeEach(async () => {

    vi.resetAllMocks();

    localStorage.clear();

    await changeAppLanguage('en');

    mocks.permissions.mockReturnValue({
        canExecute: true,
        canView: true,
    });

    mocks.preview.mockResolvedValue({
        transaction_type: 'buy',
        exchange_rate_id: 1,
        incoming_amount: '100.00',
        incoming_currency: 'USD',
        outgoing_amount: '7025.00',
        outgoing_currency: 'AFN',
    });

    mocks.history.mockReturnValue({
        isPending: false,
        isError: false,
        isFetching: false,
        refetch: vi.fn(),
        data: {
            count: 1,
            page: 1,
            total_pages: 1,
            has_previous: false,
            has_next: false,
            results: [transaction],
        },
    });

    mocks.detail.mockReturnValue({
        isPending: false,
        isError: false,
        refetch: vi.fn(),
        data: transaction,
    });
});


afterEach(async () => {

    cleanup();

    vi.restoreAllMocks();

    await changeAppLanguage('fa');

    localStorage.clear();
});


async function switchToDari() {

    await act(async () => {

        await changeAppLanguage('fa');

    });
}


describe('Bilingual exchange transactions', () => {

    it('preserves transaction selections and calculated amounts', async () => {

        const user = userEvent.setup();

        render(
            <ExchangeTransactionForm darkMode={false} />,
        );

        await user.selectOptions(
            screen.getByLabelText('Cash session'),
            '1',
        );

        await user.selectOptions(
            screen.getByLabelText('Currency pair'),
            '1',
        );

        await user.type(
            screen.getByLabelText(/Base amount/),
            '100',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Calculate exchange',
            }),
        );

        expect(
            await screen.findByText('Register receives'),
        ).toBeInTheDocument();

        expect(
            mocks.preview,
        ).toHaveBeenCalledWith({
            transaction_type: 'buy',
            exchange_rate_id: 1,
            base_amount: '100',
        });

        await switchToDari();

        expect(
            screen.getByRole('heading', {
                name: 'ثبت معامله اسعار',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('جلسه صندوق'),
        ).toHaveValue('1');

        expect(
            screen.getByLabelText('جفت اسعار'),
        ).toHaveValue('1');

        expect(
            screen.getByLabelText(/مبلغ اسعار اصلی/),
        ).toHaveValue('100');

        expect(
            screen.getByText('دریافت صندوق'),
        ).toBeInTheDocument();

        expect(mocks.preview).toHaveBeenCalledTimes(1);

        expect(mocks.create).not.toHaveBeenCalled();

        const confirm = vi.spyOn(
            window,
            'confirm',
        ).mockReturnValue(false);

        await user.click(
            screen.getByRole('button', {
                name: 'تایید معامله',
            }),
        );

        expect(confirm).toHaveBeenCalledTimes(1);

        expect(confirm).toHaveBeenCalledWith(
            expect.stringContaining('7025.00 AFN'),
        );

        expect(mocks.create).not.toHaveBeenCalled();
    });


    it('preserves the original pending transaction after translation', async () => {

        const user = userEvent.setup();

        await changeAppLanguage('fa');

        savePendingExchange(1, pending);

        render(
            <ExchangeTransactionForm darkMode={false} />,
        );

        expect(
            screen.getByText(
                'بازیابی معامله اسعار در انتظار',
            ),
        ).toBeInTheDocument();

        await act(async () => {

            await changeAppLanguage('en');

        });

        expect(
            loadPendingExchange(1),
        ).toEqual(pending);

        expect(mocks.create).not.toHaveBeenCalled();

        mocks.create.mockRejectedValueOnce(
            new Error('Network interrupted'),
        );

        vi.spyOn(
            window,
            'confirm',
        ).mockReturnValue(true);

        await user.click(
            screen.getByRole('button', {
                name: 'Retry original transaction',
            }),
        );

        await waitFor(() => {

            expect(
                mocks.create,
            ).toHaveBeenCalledWith(pending);

        });

        expect(mocks.create).toHaveBeenCalledTimes(1);

        expect(
            loadPendingExchange(1),
        ).toEqual(pending);
    });


    it('preserves history filters and open transaction details', async () => {

        const user = userEvent.setup();

        render(
            <ExchangeTransactionHistory darkMode={false} />,
        );

        await user.selectOptions(
            screen.getByLabelText('Transaction type'),
            'buy',
        );

        fireEvent.change(
            screen.getByLabelText('From date'),
            {
                target: {
                    value: '2026-12-20',
                },
            },
        );

        await user.click(
            screen.getByRole('button', {
                name: 'View',
            }),
        );

        expect(
            screen.getByRole('heading', {
                name: 'Transaction #7',
            }),
        ).toBeInTheDocument();

        await switchToDari();

        expect(
            screen.getByRole('heading', {
                name: 'تاریخچه معاملات اسعار',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('نوع معامله'),
        ).toHaveValue('buy');

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-20');

        expect(
            screen.getByRole('heading', {
                name: 'معامله شماره 7',
            }),
        ).toBeInTheDocument();

        expect(
            mocks.history,
        ).toHaveBeenLastCalledWith(
            expect.objectContaining({
                transaction_type: 'buy',
                date_from: '2026-12-20',
            }),
        );

        expect(mocks.create).not.toHaveBeenCalled();
    });


    it('preserves transaction permissions in both languages', async () => {

        mocks.permissions.mockReturnValue({
            canExecute: false,
            canView: false,
        });

        const { container } = render(
            <>
                <ExchangeTransactionForm darkMode={false} />

                <ExchangeTransactionHistory darkMode={false} />
            </>,
        );

        expect(container).toBeEmptyDOMElement();

        await switchToDari();

        expect(container).toBeEmptyDOMElement();
    });
});

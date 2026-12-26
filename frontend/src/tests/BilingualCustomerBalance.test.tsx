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
} from '@testing-library/react';

import CustomerBalance from '../features/customers/components/CustomerBalance';

import { changeAppLanguage } from '../i18n';

import type {
    CustomerBalance as CustomerBalanceData,
} from '../types/customers';


const mocks = vi.hoisted(() => ({
    useCustomerBalance: vi.fn(),
}));


vi.mock('../hooks/useCustomers', () => ({
    useCustomerBalance: mocks.useCustomerBalance,
}));


const balance: CustomerBalanceData = {
    customer_account_id: 17,
    customer_id: 10,
    customer_code: 'KBL-01',
    customer_name: 'Kabul Customer',
    currency: 'USD',

    receivable: '12345678901234567890.123456',
    payable: '100.123456',
    net_balance: '12345678901234567790.000000',

    balance_type: 'receivable',
    as_of: null,
};


function successfulQuery(
    data: CustomerBalanceData,
) {

    return {
        data,
        isPending: false,
        isError: false,
        isSuccess: true,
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

    await switchLanguage('en');

    mocks.useCustomerBalance.mockReturnValue(
        successfulQuery(balance),
    );
});


afterEach(async () => {

    cleanup();

    await switchLanguage('fa');

});


describe('Bilingual customer balances', () => {


    it('preserves historical dates account identity and exact monetary precision', async () => {

        render(
            <CustomerBalance accountId={17} />,
        );

        expect(
            screen.getByRole('heading', {
                name: 'Account Balance',
            }),
        ).toBeInTheDocument();

        expect(
            mocks.useCustomerBalance,
        ).toHaveBeenLastCalledWith(
            17,
            undefined,
        );

        fireEvent.change(
            screen.getByLabelText('As of'),
            {
                target: {
                    value: '2026-12-20',
                },
            },
        );

        expect(
            mocks.useCustomerBalance,
        ).toHaveBeenLastCalledWith(
            17,
            '2026-12-20',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'بیلانس حساب',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-20');

        expect(
            mocks.useCustomerBalance,
        ).toHaveBeenLastCalledWith(
            17,
            '2026-12-20',
        );

        expect(
            screen.getByText('مطالبات از مشتری'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('سپرده‌های مشتری'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('بیلانس خالص'),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                '12,345,678,901,234,567,890.123456',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText('100.123456'),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                '12,345,678,901,234,567,790.000000',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('USD'),
        ).toHaveLength(3);

        await switchLanguage('en');

        expect(
            screen.getByLabelText('As of'),
        ).toHaveValue('2026-12-20');

        fireEvent.change(
            screen.getByLabelText('As of'),
            {
                target: {
                    value: '',
                },
            },
        );

        expect(
            mocks.useCustomerBalance,
        ).toHaveBeenLastCalledWith(
            17,
            undefined,
        );
    });


    it('translates a receivable balance without reversing the financial position', async () => {

        render(
            <CustomerBalance accountId={17} />,
        );

        expect(
            screen.getByText('Net receivable from customer'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'مطالبات خالص از مشتری',
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByText(
                'بدهی خالص به مشتری',
            ),
        ).not.toBeInTheDocument();
    });


    it('preserves a payable balance and its negative sign', async () => {

        mocks.useCustomerBalance.mockReturnValue(

            successfulQuery({
                ...balance,
                receivable: '0.000000',
                payable: '100.000001',
                net_balance: '-100.000001',
                balance_type: 'payable',
            }),

        );

        render(
            <CustomerBalance accountId={17} />,
        );

        expect(
            screen.getByText('Net payable to customer'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('-100.000001'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'بدهی خالص به مشتری',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText('-100.000001'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('100.000001'),
        ).toBeInTheDocument();
    });


    it('preserves balanced accounts and zero monetary values', async () => {

        mocks.useCustomerBalance.mockReturnValue(

            successfulQuery({
                ...balance,
                receivable: '0.000000',
                payable: '0.000000',
                net_balance: '0.000000',
                balance_type: 'balanced',
            }),

        );

        render(
            <CustomerBalance accountId={17} />,
        );

        expect(
            screen.getByText('Net balance is zero'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText('بیلانس خالص صفر است'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('0.000000'),
        ).toHaveLength(3);
    });


    it('translates loading states without displaying unavailable balances', async () => {

        mocks.useCustomerBalance.mockReturnValue({
            data: undefined,
            isPending: true,
            isError: false,
            isSuccess: false,
        });

        render(
            <CustomerBalance accountId={17} />,
        );

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Loading balance...',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'در حال بارگیری بیلانس...',
        );

        expect(
            screen.queryByText('بیلانس خالص'),
        ).not.toBeInTheDocument();
    });


    it('preserves unknown backend errors without inventing a financial balance', async () => {

        mocks.useCustomerBalance.mockReturnValue({
            data: undefined,
            isPending: false,
            isError: true,
            isSuccess: false,
            error: new Error(
                'Customer balance could not be retrieved.',
            ),
        });

        render(
            <CustomerBalance accountId={17} />,
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Customer balance could not be retrieved.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Customer balance could not be retrieved.',
        );

        expect(
            screen.queryByText('بیلانس خالص'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByText('بیلانس خالص صفر است'),
        ).not.toBeInTheDocument();
    });

});

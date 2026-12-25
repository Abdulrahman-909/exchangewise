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
} from '@testing-library/react';

import CustomerTransactionHistory from '../features/customers/components/CustomerTransactionHistory';

import { changeAppLanguage } from '../i18n';

import { formatBusinessDate } from '../lib/localization';

import type {
    CustomerTransaction,
    CustomerTransactionFilters,
} from '../types/customers';


const mocks = vi.hoisted(() => ({
    history: vi.fn(),
    refresh: vi.fn(),
    onReverse: vi.fn(),
    canManage: true,
}));


vi.mock('../hooks/useCustomers', () => ({
    useCustomerTransactions: mocks.history,

    useCustomerPermissions: () => ({
        canManage: mocks.canManage,
    }),
}));


const original: CustomerTransaction = {
    id: 10,
    reference: '12345678-1234-4234-8234-123456789abc',
    customer_account_id: 17,
    customer_id: 1,
    customer_code: 'CUS-001',
    customer_name: 'Kabul Customer',
    currency_id: 2,
    currency_code: 'USD',
    operation: 'loan',
    amount: '123456789012345678.123456',
    loan_id: null,
    reversal_of_id: null,
    reversal_transaction_id: null,
    outstanding_amount: '150.000000',
    session_id: 2,
    register_code: 'MAIN-01',
    cash_transaction_id: 1,
    cash_operation: 'cash_out',
    journal_entry_id: 1,
    journal_number: 'JE-2026-000001',
    business_date: '2026-12-23',
    notes: 'Original customer loan',
    created_by_id: 1,
    created_by: 'admin',
    created_at: '2026-12-23T10:00:00Z',
};


const reversed: CustomerTransaction = {
    ...original,
    id: 11,
    operation: 'deposit',
    amount: '100.000000',
    outstanding_amount: null,
    reversal_transaction_id: 12,
    cash_operation: 'cash_in',
    journal_number: 'JE-2026-000002',
};


const reversal: CustomerTransaction = {
    ...original,
    id: 12,
    operation: 'reversal',
    amount: '100.000000',
    outstanding_amount: null,
    reversal_of_id: 11,
    journal_number: 'JE-2026-000003',
};


function historyElement(locked = false) {

    return (
        <CustomerTransactionHistory
            accountId={17}
            darkMode={false}
            locked={locked}
            onReverse={mocks.onReverse}
        />
    );
}


async function switchLanguage(language: 'en' | 'fa') {

    await act(async () => {
        await changeAppLanguage(language);
    });
}


beforeEach(async () => {

    localStorage.clear();

    await changeAppLanguage('en');

    mocks.canManage = true;

    mocks.history.mockReset();

    mocks.refresh.mockReset();

    mocks.onReverse.mockReset();

    mocks.history.mockImplementation(
        (filters: CustomerTransactionFilters) => {

            const page = filters.page ?? 1;

            return {
                data: {
                    count: 28,
                    page,
                    page_size: 25,
                    total_pages: 2,
                    has_previous: page > 1,
                    has_next: page < 2,
                    results: [original, reversed, reversal],
                },
                isPending: false,
                isFetching: false,
                isError: false,
                isSuccess: true,
                refetch: mocks.refresh,
            };
        },
    );
});


afterEach(() => {
    cleanup();
    localStorage.clear();
});


describe('Bilingual customer transaction history', () => {

    it('preserves operation and date filters during language switching', async () => {

        render(historyElement());

        fireEvent.change(
            screen.getByLabelText('Operation'),
            { target: { value: 'loan' } },
        );

        fireEvent.change(
            screen.getByLabelText('From date'),
            { target: { value: '2026-12-01' } },
        );

        fireEvent.change(
            screen.getByLabelText('To date'),
            { target: { value: '2026-12-25' } },
        );

        const expected = {
            customer_account_id: 17,
            operation: 'loan',
            outstanding_only: undefined,
            date_from: '2026-12-01',
            date_to: '2026-12-25',
            page: 1,
            page_size: 25,
        };

        expect(mocks.history).toHaveBeenLastCalledWith(expected);

        await switchLanguage('fa');

        expect(
            screen.getByLabelText('نوع عملیات'),
        ).toHaveValue('loan');

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-01');

        expect(
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-25');

        expect(mocks.history).toHaveBeenLastCalledWith(expected);

        await switchLanguage('en');

        expect(mocks.history).toHaveBeenLastCalledWith(expected);
    });


    it('translates transaction types and reversal statuses without changing monetary precision', async () => {

        render(historyElement());

        expect(
            screen.getByRole('cell', {
                name: '123,456,789,012,345,678.123456 USD',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Reversed by #12'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Reversal of #11'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByRole('cell', { name: 'قرضه' }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('cell', { name: 'سپرده' }),
        ).toBeInTheDocument();

        expect(
            screen.getByText('معکوس‌شده توسط معامله شماره 12'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('معکوس‌سازی معامله شماره 11'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByRole('cell', {
                name: formatBusinessDate('2026-12-23'),
            }),
        ).toHaveLength(3);
    });


    it('preserves outstanding loan filtering and pagination in both languages', async () => {

        render(historyElement());

        fireEvent.click(
            screen.getByLabelText('Outstanding loans only'),
        );

        expect(
            screen.getByLabelText('Operation'),
        ).toBeDisabled();

        fireEvent.click(
            screen.getByRole('button', { name: 'Next' }),
        );

        await switchLanguage('fa');

        expect(
            screen.getByLabelText('فقط قرضه‌های باقی‌مانده'),
        ).toBeChecked();

        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();

        expect(mocks.history).toHaveBeenLastCalledWith({
            customer_account_id: 17,
            operation: 'loan',
            outstanding_only: true,
            date_from: undefined,
            date_to: undefined,
            page: 2,
            page_size: 25,
        });

        fireEvent.click(
            screen.getByRole('button', { name: 'قبلی' }),
        );

        expect(
            screen.getByText('صفحه 1 از 2'),
        ).toBeInTheDocument();
    });


    it('preserves reversal eligibility permissions and recovery locks', async () => {

        const { rerender } = render(historyElement(true));

        expect(
            screen.getAllByRole('button', { name: 'Reverse' }),
        ).toHaveLength(1);

        expect(
            screen.getByRole('button', { name: 'Reverse' }),
        ).toBeDisabled();

        await switchLanguage('fa');

        const button = screen.getByRole('button', {
            name: 'معکوس‌سازی معامله',
        });

        expect(button).toBeDisabled();

        fireEvent.click(button);

        expect(mocks.onReverse).not.toHaveBeenCalled();

        rerender(historyElement(false));

        fireEvent.click(
            screen.getByRole('button', {
                name: 'معکوس‌سازی معامله',
            }),
        );

        expect(mocks.onReverse).toHaveBeenCalledExactlyOnceWith(10);

        mocks.canManage = false;

        rerender(historyElement(false));

        expect(
            screen.queryByRole('button', {
                name: 'معکوس‌سازی معامله',
            }),
        ).not.toBeInTheDocument();

        await switchLanguage('en');

        expect(
            screen.queryByRole('button', {
                name: 'Reverse',
            }),
        ).not.toBeInTheDocument();
    });


    it('refreshes and resets filters without changing the selected account', async () => {

        render(historyElement());

        fireEvent.change(
            screen.getByLabelText('Operation'),
            { target: { value: 'withdrawal' } },
        );

        fireEvent.change(
            screen.getByLabelText('From date'),
            { target: { value: '2026-12-01' } },
        );

        await switchLanguage('fa');

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی',
            }),
        );

        expect(mocks.refresh).toHaveBeenCalledTimes(1);

        fireEvent.click(
            screen.getByRole('button', {
                name: 'پاک کردن فیلترها',
            }),
        );

        expect(mocks.history).toHaveBeenLastCalledWith({
            customer_account_id: 17,
            operation: undefined,
            outstanding_only: undefined,
            date_from: undefined,
            date_to: undefined,
            page: 1,
            page_size: 25,
        });
    });


    it('translates empty and loading states while preserving unknown backend errors', async () => {

        mocks.history.mockReturnValue({
            data: undefined,
            isPending: true,
            isFetching: true,
            isError: false,
            refetch: mocks.refresh,
        });

        const { rerender } = render(historyElement());

        expect(
            screen.getByText('Loading transactions...'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText('در حال بارگیری معاملات...'),
        ).toBeInTheDocument();

        mocks.history.mockReturnValue({
            data: {
                count: 0,
                page: 1,
                page_size: 25,
                total_pages: 1,
                has_previous: false,
                has_next: false,
                results: [],
            },
            isPending: false,
            isFetching: false,
            isError: false,
            refetch: mocks.refresh,
        });

        rerender(historyElement());

        expect(
            screen.getByText('هیچ معامله‌ای یافت نشد.'),
        ).toBeInTheDocument();

        mocks.history.mockReturnValue({
            data: undefined,
            isPending: false,
            isFetching: false,
            isError: true,
            error: new Error('Customer history retrieval failed.'),
            refetch: mocks.refresh,
        });

        rerender(historyElement());

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Customer history retrieval failed.',
        );
    });
});

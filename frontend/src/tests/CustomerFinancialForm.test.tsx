import {
    beforeEach,
    afterEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    render,
    screen,
    fireEvent,
    waitFor,
    within,
    cleanup,
} from '@testing-library/react';

import {
    QueryClient,
    QueryClientProvider,
} from '@tanstack/react-query';

import CustomerFinancialForm from '../features/customers/components/CustomerFinancialForm';

import {
    loadPendingCustomerTransaction,
    savePendingCustomerTransaction,
} from '../lib/customerRecovery';

import type {
    CustomerTransactionCreate,
    CustomerTransactionReverse,
} from '../types/customers';


const mock = vi.hoisted(() => ({

    canManage: true,

    openingRecorded: true,

    closingRecorded: false,

    cash: '1000.000000',

    deposits: '500.000000',

    record: vi.fn(),

    reverse: vi.fn(),
}));


const original = {

    id: 10,
    customer_account_id: 1,
    operation: 'deposit',
    amount: '100.000000',
    currency_code: 'USD',
    business_date: '2026-12-23',
    cash_operation: 'cash_in',
    register_code: 'TEST-01',
    journal_number: 'JE-TEST-001',
    outstanding_amount: null,
    reversal_transaction_id: null,
    reversal_of_id: null,
};


const loan = {

    ...original,

    id: 20,

    operation: 'loan',

    amount: '200.000000',

    outstanding_amount: '150.000000',

    cash_operation: 'cash_out',
};


function success<T>(data: T) {

    return {

        data,

        isSuccess: true,

        isPending: false,

        isError: false,

        isFetching: false,

        refetch: vi.fn(),
    };
}


function paginated<T>(results: T[]) {

    return {

        count: results.length,

        page: 1,

        page_size: 25,

        total_pages: 1,

        has_previous: false,

        has_next: false,

        results,
    };
}


vi.mock('../hooks/useAuth', () => ({

    useAuth: () => ({

        user: {
            id: 1,
            role: 'owner',
            is_active: true,
        },
    }),
}));


vi.mock('../lib/remittanceDates', () => ({

    currentKabulBusinessDate: () => '2026-12-23',
}));


vi.mock('../hooks/useCustomers', () => ({

    useCustomerPermissions: () => ({

        canView: true,

        canManage: mock.canManage,
    }),

    useCustomerAccount: () => success({

        id: 1,

        customer_id: 1,

        customer_name: 'Test Customer',

        currency_id: 2,

        currency: 'USD',

        decimal_places: 2,

        is_active: true,
    }),

    useCustomerBalance: () => success({

        payable: mock.deposits,

        receivable: '150.000000',
    }),

    useCustomerTransactions: (
        filters: { outstanding_only?: boolean },
    ) => success(

        paginated<typeof original | typeof loan>(
            filters.outstanding_only
                ? [loan]
                : [original],
        ),
    ),

    useCustomerTransaction: (id: number) =>
        success(id === 10 ? original : undefined),

    useRecordCustomerTransaction: () => ({

        mutateAsync: mock.record,
    }),

    useReverseCustomerTransaction: () => ({

        mutateAsync: mock.reverse,
    }),
}));


vi.mock('../hooks/useTreasury', () => ({

    useCashSessions: () => success([{

        id: 2,

        register_id: 3,

        register_code: 'TEST-01',

        status: 'open',

        business_date: '2026-12-23',
    }]),

    useRegisterAccounts: () => success([{

        id: 4,

        register_id: 3,

        currency_id: 2,

        is_active: true,
    }]),

    useCashCounts: () => success([

        ...(mock.openingRecorded
            ? [{
                register_account_id: 4,
                count_type: 'opening',
            }]
            : []),

        ...(mock.closingRecorded
            ? [{
                register_account_id: 4,
                count_type: 'closing',
            }]
            : []),

    ]),

    useRegisterAccountBalance: () => success({

        balance: mock.cash,
    }),
}));


function renderForm() {

    const client = new QueryClient({

        defaultOptions: {

            queries: {
                retry: false,
            },

            mutations: {
                retry: false,
            },
        },
    });

    return render(

        <QueryClientProvider client={client}>

            <CustomerFinancialForm
                accountId={1}
                customerActive={true}
                darkMode={false}
            />

        </QueryClientProvider>,
    );
}


function financialSection() {

    const section = screen.getByRole('heading', {

        name: 'Customer Financial Operations',

    }).closest('section');

    if (!section) {

        throw new Error('Financial section not found.');
    }

    return within(section);
}


function enterTransaction(
    operation: string,
    amount: string,
) {

    const form = financialSection();

    fireEvent.change(

        form.getByLabelText('Operation'),

        { target: { value: operation } },
    );

    fireEvent.change(

        form.getByLabelText('Open cash session'),

        { target: { value: '2' } },
    );

    fireEvent.change(

        form.getByLabelText('Amount (USD)'),

        { target: { value: amount } },
    );

    return form;
}


beforeEach(() => {

    localStorage.clear();

    mock.canManage = true;

    mock.openingRecorded = true;

    mock.closingRecorded = false;

    mock.cash = '1000.000000';

    mock.deposits = '500.000000';

    mock.record.mockReset();

    mock.reverse.mockReset();

    vi.spyOn(window, 'confirm').mockReturnValue(true);

    mock.record.mockImplementation(
        async (request: CustomerTransactionCreate) => ({

            ...original,

            id: 30,

            reference: request.reference,

            operation: request.operation,

            amount: request.amount,

            customer_account_id: request.customer_account_id,

            created_by_id: 1,
        }),
    );

    mock.reverse.mockImplementation(
        async (request: {
            id: number;
            data: CustomerTransactionReverse;
        }) => ({

            ...original,

            id: 31,

            reference: request.data.reference,

            operation: 'reversal',

            reversal_of_id: request.id,

            created_by_id: 1,
        }),
    );
});


afterEach(() => {

    cleanup();

    vi.restoreAllMocks();

    localStorage.clear();
});


describe('Customer financial operations', () => {

    it('shows transaction history for read-only users', () => {

        mock.canManage = false;

        renderForm();

        expect(
            screen.queryByRole('heading', {
                name: 'Customer Financial Operations',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.getByRole('heading', {
                name: 'Customer Transaction History',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Reverse',
            }),
        ).not.toBeInTheDocument();
    });


    it('records a customer deposit', async () => {

        renderForm();

        const form = enterTransaction('deposit', '100');

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        await waitFor(() => {

            expect(mock.record).toHaveBeenCalledTimes(1);

            expect(
                loadPendingCustomerTransaction(1),
            ).toBeNull();
        });

        expect(mock.record).toHaveBeenCalledWith(
            expect.objectContaining({

                customer_account_id: 1,

                operation: 'deposit',

                amount: '100',

                session_id: 2,

                loan_id: null,
            }),
        );
    });


    it('records a withdrawal', async () => {

        renderForm();

        const form = enterTransaction('withdrawal', '100');

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        await waitFor(() => {

            expect(mock.record).toHaveBeenCalledWith(
                expect.objectContaining({
                    operation: 'withdrawal',
                    amount: '100',
                }),
            );
        });
    });


    it('blocks withdrawals exceeding customer deposits', () => {

        renderForm();

        const form = enterTransaction('withdrawal', '600');

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        expect(mock.record).not.toHaveBeenCalled();

        expect(
            form.getByRole('alert'),
        ).toHaveTextContent(
            'Withdrawal exceeds the customer deposit balance.',
        );
    });


    it('records a loan', async () => {

        renderForm();

        const form = enterTransaction('loan', '200');

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        await waitFor(() => {

            expect(mock.record).toHaveBeenCalledWith(
                expect.objectContaining({
                    operation: 'loan',
                    amount: '200',
                }),
            );
        });
    });


    it('blocks loans exceeding available cash', () => {

        mock.cash = '50.000000';

        renderForm();

        const form = enterTransaction('loan', '100');

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        expect(mock.record).not.toHaveBeenCalled();

        expect(
            form.getByRole('alert'),
        ).toHaveTextContent(
            'Insufficient cash in the selected register.',
        );
    });


    it('requires a specific outstanding loan for repayment', () => {

        renderForm();

        const form = enterTransaction('repayment', '50');

        expect(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        ).toBeDisabled();
    });


    it('records repayment against the selected loan', async () => {

        renderForm();

        const form = enterTransaction('repayment', '50');

        fireEvent.change(

            form.getByLabelText('Outstanding loan'),

            { target: { value: '20' } },
        );

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        await waitFor(() => {

            expect(mock.record).toHaveBeenCalledWith(
                expect.objectContaining({

                    operation: 'repayment',

                    loan_id: 20,

                    amount: '50',
                }),
            );
        });
    });


    it('blocks repayment above the outstanding loan balance', () => {

        renderForm();

        const form = enterTransaction('repayment', '200');

        fireEvent.change(

            form.getByLabelText('Outstanding loan'),

            { target: { value: '20' } },
        );

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        expect(mock.record).not.toHaveBeenCalled();

        expect(
            form.getByRole('alert'),
        ).toHaveTextContent(
            'Repayment exceeds the outstanding loan amount.',
        );
    });


    it('blocks transactions without an opening cash count', () => {

        mock.openingRecorded = false;

        renderForm();

        const form = enterTransaction('deposit', '100');

        expect(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        ).toBeDisabled();
    });


    it('blocks transactions after a closing cash count', () => {

        mock.closingRecorded = true;

        renderForm();

        const form = enterTransaction('deposit', '100');

        expect(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        ).toBeDisabled();
    });


    it('does not submit when the operator cancels confirmation', () => {

        vi.mocked(window.confirm).mockReturnValue(false);

        renderForm();

        const form = enterTransaction('deposit', '100');

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        expect(mock.record).not.toHaveBeenCalled();

        expect(
            loadPendingCustomerTransaction(1),
        ).toBeNull();
    });


    it('locks financial operations while recovery is required', () => {

        savePendingCustomerTransaction(

            1,

            '12345678-1234-4234-8234-123456789abc',
        );

        renderForm();

        const form = financialSection();

        expect(
            form.getByRole('button', {
                name: 'Verify transaction',
            }),
        ).toBeInTheDocument();

        expect(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        ).toBeDisabled();
    });


    it('preserves and retries the original transaction reference', async () => {

        mock.record.mockRejectedValueOnce(
            new Error('Connection lost'),
        );

        renderForm();

        const form = enterTransaction('deposit', '100');

        fireEvent.click(
            form.getByRole('button', {
                name: 'Record transaction',
            }),
        );

        const retry = await form.findByRole('button', {
            name: 'Retry original request',
        });

        await waitFor(() => {
            expect(retry).toBeEnabled();
        });

        const request = mock.record.mock.calls[0][0];

        expect(
            loadPendingCustomerTransaction(1),
        ).toBe(request.reference);

        fireEvent.click(retry);

        await waitFor(() => {

            expect(mock.record).toHaveBeenCalledTimes(2);

            expect(
                loadPendingCustomerTransaction(1),
            ).toBeNull();
        });

        expect(
            mock.record.mock.calls[1][0],
        ).toEqual(request);
    });


    it('requires a reason and records a reversal', async () => {

        renderForm();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Reverse',
            }),
        );

        const form = financialSection();

        fireEvent.change(

            form.getByLabelText('Open cash session'),

            { target: { value: '2' } },
        );

        expect(
            form.getByRole('button', {
                name: 'Reverse transaction',
            }),
        ).toBeDisabled();

        fireEvent.change(

            form.getByLabelText('Reversal reason'),

            { target: { value: 'Test correction' } },
        );

        fireEvent.click(
            form.getByRole('button', {
                name: 'Reverse transaction',
            }),
        );

        await waitFor(() => {

            expect(mock.reverse).toHaveBeenCalledTimes(1);

            expect(
                loadPendingCustomerTransaction(1),
            ).toBeNull();
        });

        expect(mock.reverse).toHaveBeenCalledWith({

            id: 10,

            data: expect.objectContaining({

                reference: expect.any(String),

                session_id: 2,

                reason: 'Test correction',
            }),
        });
    });

});

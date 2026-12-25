import { changeAppLanguage } from '../i18n';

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
} from '@testing-library/react';

import {
    QueryClient,
    QueryClientProvider,
} from '@tanstack/react-query';

import ExpenseFinancialForm from '../features/expenses/components/ExpenseFinancialForm';

import ExpenseReversalForm from '../features/expenses/components/ExpenseReversalForm';

import {
    loadPendingExpenseTransaction,
    savePendingExpenseTransaction,
} from '../lib/expenseRecovery';

import type {
    ExpenseTransaction,
    ExpenseTransactionCreate,
    ExpenseTransactionReverse,
} from '../types/expenses';


const mocks = vi.hoisted(() => ({

    record: vi.fn(),

    reverse: vi.fn(),

    canManage: true,

    openingCount: true,

    closingCount: false,

    availableCash: '1000.000000',

    sessionDate: '2026-12-23',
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


vi.mock('../lib/remittanceDates', () => ({

    currentKabulBusinessDate: () =>
        '2026-12-23',
}));


vi.mock('../hooks/useExpenses', () => ({

    expenseKeys: {

        all: ['expenses'],
    },

    useExpensePermissions: () => ({

        canView: true,

        canManage: mocks.canManage,
    }),

    useExpenseCategories: (
        filters: { kind: string },
    ) => ({

        isError: false,

        data: {

            count: 1,

            has_previous: false,

            has_next: false,

            results: [

                filters.kind === 'income'

                    ? {

                        id: 2,

                        code: 'SERVICE',

                        name_en: 'Service Income',

                        kind: 'income',

                        is_active: true,
                    }

                    : {

                        id: 1,

                        code: 'RENT',

                        name_en: 'Office Rent',

                        name_fa: 'کرایه دفتر',

                        kind: 'expense',

                        is_active: true,
                    },
            ],
        },
    }),

    useRecordExpenseTransaction: () => ({

        mutateAsync: mocks.record,
    }),

    useReverseExpenseTransaction: () => ({

        mutateAsync: mocks.reverse,
    }),
}));


vi.mock('../hooks/useCurrencies', () => ({

    useCurrencies: () => ({

        isError: false,

        data: {

            count: 1,

            previous: null,

            next: null,

            results: [

                {

                    id: 3,

                    code: 'PKR',

                    name_en: 'Pakistani Rupee',

                    decimal_places: 2,

                    is_active: true,
                },
            ],
        },
    }),
}));


vi.mock('../hooks/useTreasury', () => ({

    treasuryKeys: {

        all: ['treasury'],
    },

    useCashSessions: () => ({

        isError: false,

        isSuccess: true,

        data: [

            {

                id: 4,

                register_id: 5,

                register_code: 'M09-TEST',

                business_date: mocks.sessionDate,

                status: 'open',
            },
        ],
    }),

    useRegisterAccounts: () => ({

        isError: false,

        isSuccess: true,

        data: [

            {

                id: 6,

                register_id: 5,

                currency_id: 3,

                is_active: true,

                decimal_places: 2,
            },
        ],
    }),

    useCashCounts: () => ({

        isError: false,

        isSuccess: true,

        data: [

            ...(mocks.openingCount

                ? [{

                    register_account_id: 6,

                    count_type: 'opening',
                }]

                : []),

            ...(mocks.closingCount

                ? [{

                    register_account_id: 6,

                    count_type: 'closing',
                }]

                : []),
        ],
    }),

    useRegisterAccountBalance: () => ({

        isError: false,

        data: {

            balance: mocks.availableCash,
        },
    }),
}));


const expense: ExpenseTransaction = {

    id: 10,

    reference:
        '12345678-1234-4234-8234-123456789abc',

    category_id: 1,

    category_code: 'RENT',

    category_name_en: 'Office Rent',

    category_name_fa: '',

    category_kind: 'expense',

    currency_id: 3,

    currency_code: 'PKR',

    operation: 'expense',

    amount: '300.000000',

    reversal_of_id: null,

    reversal_transaction_id: null,

    session_id: 4,

    register_code: 'M09-TEST',

    cash_transaction_id: 12,

    cash_operation: 'cash_out',

    journal_entry_id: 18,

    journal_number: 'JE-2026-000018',

    business_date: '2026-12-23',

    external_reference: '',

    notes: '',

    created_by_id: 1,

    created_by: 'admin',

    created_at: '2026-12-23T13:10:00Z',
};


const income: ExpenseTransaction = {

    ...expense,

    id: 11,

    category_id: 2,

    category_code: 'SERVICE',

    category_name_en: 'Service Income',

    category_kind: 'income',

    operation: 'income',

    cash_operation: 'cash_in',

    amount: '1000.000000',
};


function renderFinancial(
    transaction?: ExpenseTransaction,
) {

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

            {transaction

                ? <ExpenseReversalForm
                    darkMode={false}
                    transaction={transaction}
                />

                : <ExpenseFinancialForm
                    darkMode={false}
                />}

        </QueryClientProvider>,

    );
}


function fillRegistration(
    operation: 'income' | 'expense' = 'expense',
    amount = '300',
) {

    fireEvent.change(

        screen.getByLabelText('Operation'),

        {
            target: { value: operation },
        },
    );

    fireEvent.change(

        screen.getByLabelText('Category'),

        {
            target: {
                value: operation === 'income' ? '2' : '1',
            },
        },
    );

    fireEvent.change(

        screen.getByLabelText('Currency'),

        {
            target: { value: '3' },
        },
    );

    fireEvent.change(

        screen.getByLabelText('Open cash session'),

        {
            target: { value: '4' },
        },
    );

    fireEvent.change(

        screen.getByLabelText('Amount (PKR)'),

        {
            target: { value: amount },
        },
    );
}


function fillReversal(
    reason = 'Test reversal',
) {

    fireEvent.click(

        screen.getByRole('button', {

            name: 'Reverse Transaction',
        }),
    );

    fireEvent.change(

        screen.getByLabelText('Open cash session'),

        {
            target: { value: '4' },
        },
    );

    fireEvent.change(

        screen.getByLabelText('Reversal reason'),

        {
            target: { value: reason },
        },
    );
}


beforeEach(async () => {

    await changeAppLanguage('en');

    localStorage.clear();

    vi.resetAllMocks();

    mocks.canManage = true;

    mocks.openingCount = true;

    mocks.closingCount = false;

    mocks.availableCash = '1000.000000';

    mocks.sessionDate = '2026-12-23';

    vi.spyOn(
        window,
        'confirm',
    ).mockReturnValue(true);

    mocks.record.mockImplementation(

        async (payload: ExpenseTransactionCreate) => ({

            ...expense,

            ...payload,

            id: 10,

            journal_number: 'JE-2026-000018',

            created_by_id: 1,
        }),
    );

    mocks.reverse.mockImplementation(

        async (request: {

            id: number;

            data: ExpenseTransactionReverse;

        }) => ({

            ...expense,

            id: 20,

            reference: request.data.reference,

            operation: 'reversal',

            reversal_of_id: request.id,

            journal_number: 'JE-2026-000020',

            created_by_id: 1,
        }),
    );
});


afterEach(() => {

    cleanup();

    vi.restoreAllMocks();

    localStorage.clear();
});


describe('Expense financial registration', () => {


    it('preserves expense registration information during language switching', async () => {

        renderFinancial();

        fillRegistration('expense', '125.50');

        fireEvent.change(
            screen.getByLabelText('External reference'),
            { target: { value: 'EXP-TEST-001' } },
        );

        fireEvent.change(
            screen.getByLabelText('Notes'),
            { target: { value: 'Office expense test' } },
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByLabelText('نوع عملیات'),
        ).toHaveValue('expense');

        expect(
            screen.getByLabelText('نوع عواید یا مصارف'),
        ).toHaveValue('1');

        expect(
            screen.getByRole('option', {
                name: 'RENT - کرایه دفتر',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('اسعار'),
        ).toHaveValue('3');

        expect(
            screen.getByLabelText('جلسه باز صندوق'),
        ).toHaveValue('4');

        expect(
            screen.getByLabelText('مبلغ (PKR)'),
        ).toHaveValue('125.50');

        expect(
            screen.getByLabelText('مرجع خارجی'),
        ).toHaveValue('EXP-TEST-001');

        expect(
            screen.getByLabelText('ملاحظات'),
        ).toHaveValue('Office expense test');

        expect(mocks.record).not.toHaveBeenCalled();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'ثبت مصرف',
            }),
        );

        await waitFor(() => {
            expect(mocks.record).toHaveBeenCalledTimes(1);
        });

        expect(mocks.record).toHaveBeenCalledWith(
            expect.objectContaining({
                category_id: 1,
                currency_id: 3,
                operation: 'expense',
                amount: '125.50',
                session_id: 4,
                external_reference: 'EXP-TEST-001',
                notes: 'Office expense test',
            }),
        );

        expect(window.confirm).toHaveBeenCalledWith(
            expect.stringContaining(
                'آیا مصرف مبلغ 125.50 PKR',
            ),
        );

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'معامله شماره 10 با موفقیت ثبت شد.',
        );

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Transaction #10 recorded successfully.',
        );

        expect(mocks.record).toHaveBeenCalledTimes(1);

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('records income in Dari and preserves categories without Dari names', async () => {

        renderFinancial();

        fillRegistration('income', '200.75');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByLabelText('نوع عملیات'),
        ).toHaveValue('income');

        expect(
            screen.getByRole('option', {
                name: 'SERVICE - Service Income',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('نوع عواید یا مصارف'),
        ).toHaveValue('2');

        expect(
            screen.getByLabelText('مبلغ (PKR)'),
        ).toHaveValue('200.75');

        fireEvent.click(
            screen.getByRole('button', {
                name: 'ثبت عواید',
            }),
        );

        await waitFor(() => {

            expect(mocks.record).toHaveBeenCalledExactlyOnceWith(
                expect.objectContaining({
                    category_id: 2,
                    currency_id: 3,
                    operation: 'income',
                    amount: '200.75',
                    session_id: 4,
                }),
            );
        });

        expect(window.confirm).toHaveBeenCalledWith(
            expect.stringContaining(
                'آیا عواید مبلغ 200.75 PKR',
            ),
        );

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'معامله شماره 10 با موفقیت ثبت شد.',
        );

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('translates existing precision errors without modifying financial amounts', async () => {

        renderFinancial();

        fillRegistration('expense', '12.345');

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Record Expense',
            }),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'This currency supports 2 decimal places.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'این اسعار تا 2 رقم اعشار را پشتیبانی می‌کند.',
        );

        expect(
            screen.getByLabelText('مبلغ (PKR)'),
        ).toHaveValue('12.345');

        expect(
            screen.getByLabelText('جلسه باز صندوق'),
        ).toHaveValue('4');

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'This currency supports 2 decimal places.',
        );

        expect(mocks.record).not.toHaveBeenCalled();

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('preserves expense recovery locks and identical retry payloads in both languages', async () => {

        mocks.record.mockRejectedValueOnce(
            new Error('Network unavailable'),
        );

        renderFinancial();

        fillRegistration('expense', '125.50');

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Record Expense',
            }),
        );

        const retry = await screen.findByRole('button', {
            name: 'Retry Original Transaction',
        });

        await waitFor(() => {
            expect(retry).toBeEnabled();
        });

        const original = mocks.record.mock.calls[0][0];

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(original.reference);

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText('تأیید معامله ضروری است'),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'شماره مرجع: ' + original.reference,
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'ثبت مصرف',
            }),
        ).toBeDisabled();

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(original.reference);

        expect(mocks.record).toHaveBeenCalledTimes(1);

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تلاش مجدد معامله اصلی',
            }),
        );

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'معامله شماره 10 با موفقیت ثبت شد.',
        );

        expect(mocks.record).toHaveBeenCalledTimes(2);

        expect(
            mocks.record.mock.calls[1][0],
        ).toEqual(original);

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();

        expect(
            screen.queryByText('تأیید معامله ضروری است'),
        ).not.toBeInTheDocument();
    });


    it('records an expense with the selected category and currency', async () => {

        renderFinancial();

        fillRegistration('expense', '300');

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),
        );

        await waitFor(() => {

            expect(mocks.record).toHaveBeenCalledTimes(1);
        });

        expect(mocks.record).toHaveBeenCalledWith(

            expect.objectContaining({

                category_id: 1,

                currency_id: 3,

                operation: 'expense',

                amount: '300',

                session_id: 4,
            }),
        );

        await screen.findByText(
            /Transaction #10 recorded successfully/,
        );

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('records income using the income category', async () => {

        renderFinancial();

        fillRegistration('income', '1000');

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Record Income',
            }),
        );

        await waitFor(() => {

            expect(mocks.record).toHaveBeenCalledWith(

                expect.objectContaining({

                    category_id: 2,

                    operation: 'income',

                    amount: '1000',
                }),
            );
        });

        await screen.findByText(
            /recorded successfully/,
        );
    });


    it('blocks an expense exceeding available register cash', async () => {

        mocks.availableCash = '100.000000';

        renderFinancial();

        fillRegistration('expense', '300');

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),
        );

        expect(

            await screen.findByText(
                'Insufficient available register cash.',
            ),

        ).toBeTruthy();

        expect(mocks.record).not.toHaveBeenCalled();
    });


    it('blocks amounts exceeding currency precision', async () => {

        renderFinancial();

        fillRegistration('expense', '12.345');

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),
        );

        expect(

            await screen.findByText(
                /supports 2 decimal places/,
            ),

        ).toBeTruthy();

        expect(mocks.record).not.toHaveBeenCalled();
    });


    it('blocks zero amounts', async () => {

        renderFinancial();

        fillRegistration('expense', '0');

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),
        );

        expect(

            await screen.findByText(
                'Amount must be greater than zero.',
            ),

        ).toBeTruthy();

        expect(mocks.record).not.toHaveBeenCalled();
    });


    it('requires an opening cash count', () => {

        mocks.openingCount = false;

        renderFinancial();

        fillRegistration();

        expect(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),

        ).toBeDisabled();

        expect(mocks.record).not.toHaveBeenCalled();
    });


    it('blocks operations after a closing cash count', () => {

        mocks.closingCount = true;

        renderFinancial();

        fillRegistration();

        expect(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),

        ).toBeDisabled();

        expect(mocks.record).not.toHaveBeenCalled();
    });


    it('excludes sessions from an old business date', () => {

        mocks.sessionDate = '2026-12-20';

        renderFinancial();

        fireEvent.change(

            screen.getByLabelText('Currency'),

            {
                target: { value: '3' },
            },
        );

        expect(

            screen.queryByRole('option', {

                name: 'M09-TEST - 2026-12-20',
            }),

        ).toBeNull();
    });


    it('does not submit when confirmation is cancelled', () => {

        vi.mocked(window.confirm).mockReturnValue(false);

        renderFinancial();

        fillRegistration();

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),
        );

        expect(mocks.record).not.toHaveBeenCalled();

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('hides financial operations without management permission', () => {

        mocks.canManage = false;

        renderFinancial();

        expect(

            screen.queryByText(
                'Income and Expense Operations',
            ),

        ).toBeNull();
    });


    it('locks registration when recovery is required', () => {

        savePendingExpenseTransaction(

            1,

            expense.reference,
        );

        renderFinancial();

        expect(

            screen.getByText(
                'Transaction verification required',
            ),

        ).toBeTruthy();

        expect(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),

        ).toBeDisabled();
    });


    it('preserves and retries the exact original transaction payload', async () => {

        mocks.record.mockRejectedValueOnce(

            new Error('Network unavailable'),
        );

        renderFinancial();

        fillRegistration();

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Record Expense',
            }),
        );

        const retry = await screen.findByRole('button', {

            name: 'Retry Original Transaction',
        });

        await waitFor(() => {

            expect(retry).not.toBeDisabled();
        });

        const original =
            mocks.record.mock.calls[0][0];

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(original.reference);

        fireEvent.click(retry);

        await screen.findByText(
            /recorded successfully/,
        );

        expect(mocks.record).toHaveBeenCalledTimes(2);

        expect(
            mocks.record.mock.calls[1][0],
        ).toEqual(original);

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });
});


describe('Expense transaction reversal', () => {


    it('preserves expense reversal information during language switching', async () => {

        renderFinancial(expense);

        fillReversal('Incorrect expense entry');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('heading', {
                name: 'معکوس‌سازی معامله شماره 10',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('دلیل معکوس‌سازی'),
        ).toHaveValue('Incorrect expense entry');

        expect(
            screen.getByLabelText('جلسه باز صندوق'),
        ).toHaveValue('4');

        expect(
            screen.getByText('مبلغ: 300.000000 PKR'),
        ).toBeInTheDocument();

        expect(mocks.reverse).not.toHaveBeenCalled();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تأیید معکوس‌سازی',
            }),
        );

        await waitFor(() => {

            expect(mocks.reverse).toHaveBeenCalledTimes(1);

            expect(
                loadPendingExpenseTransaction(1),
            ).toBeNull();
        });

        expect(mocks.reverse).toHaveBeenCalledWith({
            id: expense.id,
            data: {
                reference: expect.any(String),
                session_id: 4,
                reason: 'Incorrect expense entry',
            },
        });

        expect(window.confirm).toHaveBeenCalledWith(
            expect.stringContaining(
                'آیا معامله شماره 10 به مبلغ 300.000000 PKR معکوس شود؟',
            ),
        );

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'معامله با موفقیت معکوس شد.',
        );

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Transaction reversed successfully.',
        );

        expect(mocks.reverse).toHaveBeenCalledTimes(1);
    });


    it('translates insufficient cash errors without losing reversal reasons', async () => {

        mocks.availableCash = '700.000000';

        renderFinancial(income);

        fillReversal('Incorrect income entry');

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Confirm Reversal',
            }),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Insufficient cash to reverse this transaction.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'موجودی نقدی برای معکوس‌سازی این معامله کافی نیست.',
        );

        expect(
            screen.getByLabelText('دلیل معکوس‌سازی'),
        ).toHaveValue('Incorrect income entry');

        expect(
            screen.getByLabelText('جلسه باز صندوق'),
        ).toHaveValue('4');

        expect(mocks.reverse).not.toHaveBeenCalled();

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Insufficient cash to reverse this transaction.',
        );
    });


    it('preserves reversal recovery locks and identical retry requests in both languages', async () => {

        mocks.reverse.mockRejectedValueOnce(
            new Error('Network unavailable'),
        );

        renderFinancial(expense);

        fillReversal('Correction of original expense');

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Confirm Reversal',
            }),
        );

        const retry = await screen.findByRole('button', {
            name: 'Retry Original Reversal',
        });

        await waitFor(() => {
            expect(retry).toBeEnabled();
        });

        const original = mocks.reverse.mock.calls[0][0];

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(original.data.reference);

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText(
                /یک معامله مالی نیاز به بررسی و تأیید دارد/,
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'تأیید معکوس‌سازی',
            }),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('دلیل معکوس‌سازی'),
        ).toHaveValue('Correction of original expense');

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(original.data.reference);

        expect(mocks.reverse).toHaveBeenCalledTimes(1);

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تلاش مجدد معکوس‌سازی اصلی',
            }),
        );

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'معامله با موفقیت معکوس شد.',
        );

        expect(mocks.reverse).toHaveBeenCalledTimes(2);

        expect(
            mocks.reverse.mock.calls[1][0],
        ).toEqual(original);

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('preserves reversal restrictions for previously reversed financial records', async () => {

        renderFinancial({
            ...expense,
            reversal_transaction_id: 20,
        });

        expect(
            screen.queryByRole('button', {
                name: 'Reverse Transaction',
            }),
        ).not.toBeInTheDocument();

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText(
                'این معامله قبلاً معکوس شده است. شماره معامله معکوس: 20.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'معکوس‌سازی معامله',
            }),
        ).not.toBeInTheDocument();

        expect(mocks.reverse).not.toHaveBeenCalled();
    });


    it('records expense reversal with a required reason', async () => {

        renderFinancial(expense);

        fillReversal('Incorrect expense entry');

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Confirm Reversal',
            }),
        );

        await screen.findByText(
            /Transaction reversed successfully/,
        );

        expect(mocks.reverse).toHaveBeenCalledWith({

            id: expense.id,

            data: {

                reference: expect.any(String),

                session_id: 4,

                reason: 'Incorrect expense entry',
            },
        });

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('requires a nonempty reversal reason', () => {

        renderFinancial(expense);

        fillReversal('   ');

        expect(

            screen.getByRole('button', {

                name: 'Confirm Reversal',
            }),

        ).toBeDisabled();

        expect(mocks.reverse).not.toHaveBeenCalled();
    });


    it('blocks an income reversal with insufficient cash', async () => {

        mocks.availableCash = '700.000000';

        renderFinancial(income);

        fillReversal();

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Confirm Reversal',
            }),
        );

        expect(

            await screen.findByText(
                'Insufficient cash to reverse this transaction.',
            ),

        ).toBeTruthy();

        expect(mocks.reverse).not.toHaveBeenCalled();
    });


    it('does not offer another reversal for an already reversed transaction', () => {

        renderFinancial({

            ...expense,

            reversal_transaction_id: 20,
        });

        expect(

            screen.queryByRole('button', {

                name: 'Reverse Transaction',
            }),

        ).toBeNull();
    });


    it('does not allow reversing a reversal', () => {

        renderFinancial({

            ...expense,

            operation: 'reversal',

            reversal_of_id: 10,
        });

        expect(

            screen.queryByRole('button', {

                name: 'Reverse Transaction',
            }),

        ).toBeNull();
    });


    it('blocks reversals while another transaction requires verification', () => {

        savePendingExpenseTransaction(

            1,

            expense.reference,
        );

        renderFinancial(expense);

        expect(

            screen.getByRole('button', {

                name: 'Reverse Transaction',
            }),

        ).toBeDisabled();

        expect(mocks.reverse).not.toHaveBeenCalled();
    });


    it('retries a failed reversal with the original reference and reason', async () => {

        mocks.reverse.mockRejectedValueOnce(

            new Error('Network unavailable'),
        );

        renderFinancial(expense);

        fillReversal();

        fireEvent.click(

            screen.getByRole('button', {

                name: 'Confirm Reversal',
            }),
        );

        const retry =
            await screen.findByRole('button', {

                name: 'Retry Original Reversal',
            });

        await waitFor(() => {

            expect(retry).not.toBeDisabled();
        });

        const original =
            mocks.reverse.mock.calls[0][0];

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(original.data.reference);

        fireEvent.click(retry);

        await screen.findByText(
            /Transaction reversed successfully/,
        );

        expect(mocks.reverse).toHaveBeenCalledTimes(2);

        expect(
            mocks.reverse.mock.calls[1][0],
        ).toEqual(original);

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });
});

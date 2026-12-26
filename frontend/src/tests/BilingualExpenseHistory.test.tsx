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
    within,
} from '@testing-library/react';

import ExpenseTransactionHistory from '../features/expenses/components/ExpenseTransactionHistory';

import { changeAppLanguage } from '../i18n';

import {
    formatBusinessDate,
    formatKabulDateTime,
} from '../lib/localization';

import type {
    ExpenseTransaction,
    ExpenseTransactionFilters,
} from '../types/expenses';


const mocks = vi.hoisted(() => ({

    history: vi.fn(),

    detail: vi.fn(),

    currencies: vi.fn(),

    refreshHistory: vi.fn(),

    refreshDetail: vi.fn(),
}));


vi.mock('../hooks/useExpenses', () => ({

    useExpenseTransactions: mocks.history,

    useExpenseTransaction: mocks.detail,
}));


vi.mock('../hooks/useCurrencies', () => ({

    useCurrencies: mocks.currencies,
}));


vi.mock(
    '../features/expenses/components/ExpenseReversalForm',
    () => ({

        default: ({
            transaction,
        }: {
            transaction: ExpenseTransaction;
        }) => (

            <div data-testid="reversal-form">
                {transaction.id}
            </div>
        ),
    }),
);


const expense: ExpenseTransaction = {

    id: 11,

    reference: 'expense-reference-001',

    category_id: 1,

    category_code: 'RENT',

    category_name_en: 'Office Rent',

    category_name_fa: 'کرایه دفتر',

    category_kind: 'expense',

    currency_id: 3,

    currency_code: 'PKR',

    operation: 'expense',

    amount: '1234.560000',

    reversal_of_id: null,

    reversal_transaction_id: 12,

    session_id: 4,

    register_code: 'M09-TEST',

    cash_transaction_id: 20,

    cash_operation: 'cash_out',

    journal_entry_id: 30,

    journal_number: 'JE-2026-000030',

    business_date: '2026-12-23',

    external_reference: 'RENT-001',

    notes: 'December office rent',

    created_by_id: 1,

    created_by: 'admin',

    created_at: '2026-12-23T13:30:00Z',
};


const reversal: ExpenseTransaction = {

    ...expense,

    id: 12,

    reference: 'reversal-reference-002',

    operation: 'reversal',

    reversal_of_id: 11,

    reversal_transaction_id: null,

    cash_operation: 'cash_in',

    cash_transaction_id: 21,

    journal_entry_id: 31,

    journal_number: 'JE-2026-000031',
};


const income: ExpenseTransaction = {

    ...expense,

    id: 13,

    reference: 'income-reference-003',

    category_id: 2,

    category_code: 'SERVICE',

    category_name_en: 'Service Income',

    category_name_fa: '',

    category_kind: 'income',

    operation: 'income',

    amount: '500.000000',

    reversal_of_id: null,

    reversal_transaction_id: null,

    cash_operation: 'cash_in',

    journal_entry_id: 32,

    journal_number: 'JE-2026-000032',
};


const records = [

    expense,

    reversal,

    income,
];


async function switchLanguage(
    language: 'en' | 'fa',
) {

    await act(async () => {

        await changeAppLanguage(language);
    });
}


function renderHistory() {

    return render(

        <ExpenseTransactionHistory darkMode={false} />,
    );
}


function selectExpense() {

    fireEvent.click(
        screen.getAllByRole('button', {
            name: 'View',
        })[0],
    );
}


beforeEach(async () => {

    await changeAppLanguage('en');

    vi.resetAllMocks();


    mocks.history.mockImplementation(
        (filters: ExpenseTransactionFilters) => ({

            data: {

                count: 3,

                page: filters.page ?? 1,

                page_size: filters.page_size ?? 25,

                total_pages: 2,

                has_previous: (filters.page ?? 1) > 1,

                has_next: (filters.page ?? 1) === 1,

                results: records,
            },

            isPending: false,

            isFetching: false,

            isError: false,

            refetch: mocks.refreshHistory,
        }),
    );


    mocks.detail.mockImplementation(
        (id: number) => ({

            data: records.find(
                transaction => transaction.id === id,
            ),

            isPending: false,

            isFetching: false,

            isError: false,

            refetch: mocks.refreshDetail,
        }),
    );


    mocks.currencies.mockReturnValue({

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

        isError: false,

        isFetching: false,
    });
});


afterEach(() => {

    cleanup();
});


describe('Bilingual expense transaction history', () => {


    it('preserves draft filters and submits unchanged API values in Dari', async () => {

        renderHistory();

        fireEvent.change(

            screen.getByLabelText('Operation'),

            { target: { value: 'expense' } },
        );

        fireEvent.change(

            screen.getByLabelText('Category type'),

            { target: { value: 'expense' } },
        );

        fireEvent.change(

            screen.getByLabelText('Currency'),

            { target: { value: '3' } },
        );

        fireEvent.change(

            screen.getByLabelText('From date'),

            { target: { value: '2026-12-01' } },
        );

        fireEvent.change(

            screen.getByLabelText('To date'),

            { target: { value: '2026-12-25' } },
        );

        fireEvent.change(

            screen.getByLabelText('Rows per page'),

            { target: { value: '50' } },
        );

        fireEvent.change(

            screen.getByLabelText('Search transactions'),

            { target: { value: ' RENT-001 ' } },
        );


        await switchLanguage('fa');


        expect(
            screen.getByRole('heading', {
                name: 'تاریخچه عواید و مصارف',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('عملیات'),
        ).toHaveValue('expense');

        expect(
            screen.getByLabelText('نوع کتگوری'),
        ).toHaveValue('expense');

        expect(
            screen.getByLabelText('اسعار'),
        ).toHaveValue('3');

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-01');

        expect(
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-25');

        expect(
            screen.getByLabelText('جستجوی معاملات'),
        ).toHaveValue(' RENT-001 ');


        fireEvent.click(

            screen.getByRole('button', {
                name: 'تطبیق فیلترها',
            }),
        );


        expect(mocks.history).toHaveBeenLastCalledWith({

            page: 1,

            page_size: 50,

            operation: 'expense',

            category_kind: 'expense',

            currency_id: 3,

            date_from: '2026-12-01',

            date_to: '2026-12-25',

            search: 'RENT-001',
        });


        await switchLanguage('en');

        expect(
            screen.getByLabelText('Operation'),
        ).toHaveValue('expense');
    });



    it('translates existing date errors without applying invalid filters', async () => {

        renderHistory();

        fireEvent.change(

            screen.getByLabelText('From date'),

            { target: { value: '2026-12-25' } },
        );

        fireEvent.change(

            screen.getByLabelText('To date'),

            { target: { value: '2026-12-01' } },
        );

        fireEvent.click(

            screen.getByRole('button', {
                name: 'Apply Filters',
            }),
        );


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The start date cannot be after the end date.',
        );


        await switchLanguage('fa');


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'تاریخ آغاز نمی‌تواند بعد از تاریخ پایان باشد.',
        );

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-25');

        expect(
            mocks.history,
        ).toHaveBeenLastCalledWith({

            page: 1,

            page_size: 25,
        });


        fireEvent.click(

            screen.getByRole('button', {
                name: 'پاک کردن فیلترها',
            }),
        );

        expect(
            screen.queryByRole('alert'),
        ).not.toBeInTheDocument();

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('');
    });



    it('localizes transaction rows while preserving financial precision and reversal relationships', async () => {

        renderHistory();

        expect(
            screen.getByText('Reversed by #12'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Reversal of #11'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Recorded'),
        ).toBeInTheDocument();


        await switchLanguage('fa');


        const table = within(
            screen.getByRole('table'),
        );


        expect(
            table.getByRole('columnheader', {
                name: 'مبلغ',
            }),
        ).toBeInTheDocument();

        expect(
            table.getByText('معکوس‌شده توسط معامله شماره 12'),
        ).toBeInTheDocument();

        expect(
            table.getByText('معکوس‌کننده معامله شماره 11'),
        ).toBeInTheDocument();

        expect(
            table.getByText('ثبت‌شده'),
        ).toBeInTheDocument();

        expect(
            table.getAllByText('کرایه دفتر'),
        ).toHaveLength(2);

        expect(
            table.getByText('Service Income'),
        ).toBeInTheDocument();

        expect(
            table.getAllByText('1,234.560000 PKR'),
        ).toHaveLength(2);

        expect(
            table.getByText('JE-2026-000030'),
        ).toBeInTheDocument();

        expect(
            table.getAllByText(
                formatBusinessDate(expense.business_date),
            ),
        ).toHaveLength(3);
    });



    it('preserves the selected transaction and reversal form during language switching', async () => {

        renderHistory();

        selectExpense();


        expect(
            screen.getByRole('heading', {
                name: 'Transaction Details',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByTestId('reversal-form'),
        ).toHaveTextContent('11');


        await switchLanguage('fa');


        const heading = screen.getByRole('heading', {
            name: 'جزئیات معامله',
        });

        const section = within(
            heading.closest('section')!,
        );


        expect(
            mocks.detail,
        ).toHaveBeenLastCalledWith(11);

        expect(
            section.getByText('نام انگلیسی کتگوری'),
        ).toBeInTheDocument();

        expect(
            section.getByText('Office Rent'),
        ).toBeInTheDocument();

        expect(
            section.getByText('کرایه دفتر'),
        ).toBeInTheDocument();

        expect(
            section.getByText('1,234.560000 PKR'),
        ).toBeInTheDocument();

        expect(
            section.getByText(expense.reference),
        ).toBeInTheDocument();

        expect(
            section.getByText(expense.external_reference),
        ).toBeInTheDocument();

        expect(
            section.getByText(expense.notes),
        ).toBeInTheDocument();

        expect(
            section.getByText(expense.journal_number),
        ).toBeInTheDocument();

        expect(
            section.getByText(
                formatKabulDateTime(expense.created_at),
            ),
        ).toBeInTheDocument();

        expect(
            section.getByTestId('reversal-form'),
        ).toHaveTextContent('11');


        await switchLanguage('en');

        expect(
            screen.getByRole('heading', {
                name: 'Transaction Details',
            }),
        ).toBeInTheDocument();

        expect(
            mocks.detail,
        ).toHaveBeenLastCalledWith(11);
    });



    it('preserves applied filters during bilingual pagination', async () => {

        renderHistory();

        fireEvent.change(

            screen.getByLabelText('Search transactions'),

            { target: { value: 'RENT' } },
        );

        fireEvent.click(

            screen.getByRole('button', {
                name: 'Apply Filters',
            }),
        );


        await switchLanguage('fa');


        const nextButtons = screen.getAllByRole('button', {
            name: 'بعدی',
        });

        fireEvent.click(
            nextButtons[nextButtons.length - 1],
        );


        expect(
            mocks.history,
        ).toHaveBeenLastCalledWith({

            page: 2,

            page_size: 25,

            search: 'RENT',
        });

        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();


        await switchLanguage('en');


        expect(
            screen.getByText('Page 2 of 2'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Search transactions'),
        ).toHaveValue('RENT');

        expect(
            mocks.history,
        ).toHaveBeenLastCalledWith({

            page: 2,

            page_size: 25,

            search: 'RENT',
        });
    });



    it('refreshes history and selected details without changing transaction identity', async () => {

        renderHistory();

        selectExpense();

        await switchLanguage('fa');


        fireEvent.click(

            screen.getByRole('button', {
                name: 'تازه‌سازی',
            }),
        );


        expect(
            mocks.refreshHistory,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.refreshDetail,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.detail,
        ).toHaveBeenLastCalledWith(11);

        expect(
            screen.getByTestId('reversal-form'),
        ).toHaveTextContent('11');


        fireEvent.click(

            screen.getByRole('button', {
                name: 'بستن',
            }),
        );


        expect(
            screen.queryByTestId('reversal-form'),
        ).not.toBeInTheDocument();

        expect(
            mocks.detail,
        ).toHaveBeenLastCalledWith(0);
    });



    it('translates loading empty and filter warning states while retaining unknown backend errors', async () => {

        mocks.history.mockReturnValue({

            isPending: true,

            isFetching: true,

            isError: false,
        });


        const { rerender } = renderHistory();


        expect(
            screen.getByText('Loading transactions...'),
        ).toBeInTheDocument();


        await switchLanguage('fa');


        expect(
            screen.getByText('در حال بارگذاری معاملات...'),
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
        });

        rerender(
            <ExpenseTransactionHistory darkMode={false} />,
        );


        expect(
            screen.getByText('هیچ معامله‌ای یافت نشد.'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('تعداد مجموعی معاملات: 0'),
        ).toBeInTheDocument();


        mocks.history.mockReturnValue({

            isPending: false,

            isFetching: false,

            isError: true,

            error: new Error(
                'Expense history retrieval failed.',
            ),
        });

        mocks.currencies.mockReturnValue({

            isError: true,

            isFetching: false,
        });

        rerender(
            <ExpenseTransactionHistory darkMode={false} />,
        );


        expect(
            screen.getByText(
                'بارگذاری فیلترهای اسعار امکان‌پذیر نبود.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Expense history retrieval failed.',
            ),
        ).toBeInTheDocument();


        await switchLanguage('en');


        expect(
            screen.getByText(
                'Currency filters could not be loaded.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Expense history retrieval failed.',
            ),
        ).toBeInTheDocument();
    });

});

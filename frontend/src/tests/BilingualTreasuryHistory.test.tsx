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
    within,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import TransactionHistory from '../features/treasury/components/TransactionHistory';

import { changeAppLanguage } from '../i18n';

import {
    formatBusinessDate,
    formatKabulDateTime,
} from '../lib/localization';

import type {
    CashTransaction,
    CashTransactionFilters,
} from '../types/treasury';


const mocks = vi.hoisted(() => ({
    useCashRegisters: vi.fn(),
    useRegisterAccounts: vi.fn(),
    useCashTransactions: vi.fn(),
    useCashTransaction: vi.fn(),
    useTreasuryPermissions: vi.fn(),

    refreshRegisters: vi.fn(),
    refreshAccounts: vi.fn(),
    refreshTransactions: vi.fn(),
    refreshDetail: vi.fn(),
}));


vi.mock('../hooks/useTreasury', () => ({
    useCashRegisters: mocks.useCashRegisters,
    useRegisterAccounts: mocks.useRegisterAccounts,
    useCashTransactions: mocks.useCashTransactions,
    useCashTransaction: mocks.useCashTransaction,
    useTreasuryPermissions: mocks.useTreasuryPermissions,
}));


const registers = [
    {
        id: 10,
        code: 'MAIN-01',
        name_en: 'Main Register',
        name_fa: 'صندوق مرکزی',
        is_active: true,
    },
    {
        id: 11,
        code: 'OLD-01',
        name_en: 'Old Register',
        name_fa: 'صندوق قدیمی',
        is_active: false,
    },
];


const accounts = [
    {
        id: 7,
        register_id: 10,
        currency_id: 1,
        currency: 'AFN',
    },
    {
        id: 8,
        register_id: 10,
        currency_id: 2,
        currency: 'USD',
    },
];


const transaction: CashTransaction = {
    id: 501,

    reference: '550e8400-e29b-41d4-a716-446655440000',

    transaction_type: 'cash_in',

    source_account_id: null,
    destination_account_id: 7,

    source_session_id: null,
    destination_session_id: 41,

    source_register_code: null,
    destination_register_code: 'MAIN-01',

    currency_id: 1,
    currency: 'AFN',

    amount: '12345678901234567890.123456',

    transaction_date: '2026-12-25',

    description: 'Original cash deposit description',

    journal_entry_id: 201,
    journal_entry_number: 'JE-2026-000201',

    created_by_id: 1,
    created_by: 'admin',

    created_at: '2026-12-25T10:15:30Z',
};


const formattedAmount =
    '12,345,678,901,234,567,890.123456 AFN';


function successQuery<T>(
    data: T,
    refetch: ReturnType<typeof vi.fn>,
) {
    return {
        data,
        isSuccess: true,
        isError: false,
        isPending: false,
        isFetching: false,
        refetch,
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

    mocks.useTreasuryPermissions.mockReturnValue({
        canView: true,
    });

    mocks.useCashRegisters.mockReturnValue(
        successQuery(
            registers,
            mocks.refreshRegisters,
        ),
    );

    mocks.useRegisterAccounts.mockReturnValue(
        successQuery(
            accounts,
            mocks.refreshAccounts,
        ),
    );

    mocks.useCashTransactions.mockImplementation(
        (filters: CashTransactionFilters) => {

            const page = filters.page ?? 1;
            const pageSize = filters.page_size ?? 25;
            const count = 26;

            const totalPages = Math.ceil(
                count / pageSize,
            );

            return successQuery(
                {
                    count,
                    page,
                    page_size: pageSize,
                    total_pages: totalPages,
                    has_next: page < totalPages,
                    has_previous: page > 1,
                    results: [transaction],
                },
                mocks.refreshTransactions,
            );
        },
    );

    mocks.useCashTransaction.mockReturnValue(
        successQuery(
            transaction,
            mocks.refreshDetail,
        ),
    );
});


afterEach(async () => {
    cleanup();

    await switchLanguage('fa');
});


describe('Bilingual Treasury transaction history', () => {


    it('preserves filter selections and submits unchanged API values in Dari', async () => {

        const user = userEvent.setup();

        render(
            <TransactionHistory darkMode={false} />,
        );

        await user.selectOptions(
            screen.getByRole('combobox', {
                name: 'Cash register',
            }),
            '10',
        );

        await user.selectOptions(
            screen.getByRole('combobox', {
                name: 'Currency',
            }),
            '1',
        );

        await user.selectOptions(
            screen.getByRole('combobox', {
                name: 'Transaction type',
            }),
            'cash_in',
        );

        fireEvent.change(
            screen.getByLabelText('From date'),
            {
                target: { value: '2026-12-01' },
            },
        );

        fireEvent.change(
            screen.getByLabelText('To date'),
            {
                target: { value: '2026-12-25' },
            },
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'تاریخچه معاملات خزانه',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('combobox', {
                name: 'صندوق نقدی',
            }),
        ).toHaveValue('10');

        expect(
            screen.getByRole('option', {
                name: 'MAIN-01 - صندوق مرکزی',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('option', {
                name: 'OLD-01 - صندوق قدیمی (غیرفعال)',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('combobox', {
                name: 'اسعار',
            }),
        ).toHaveValue('1');

        expect(
            screen.getByRole('combobox', {
                name: 'نوع معامله',
            }),
        ).toHaveValue('cash_in');

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-01');

        expect(
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-25');

        await user.click(
            screen.getByRole('button', {
                name: 'اعمال فیلترها',
            }),
        );

        const expectedFilters = {
            page: 1,
            page_size: 25,
            register_id: 10,
            currency_id: 1,
            transaction_type: 'cash_in',
            date_from: '2026-12-01',
            date_to: '2026-12-25',
        };

        expect(
            mocks.useCashTransactions,
        ).toHaveBeenLastCalledWith(expectedFilters);

        await switchLanguage('en');

        expect(
            mocks.useCashTransactions,
        ).toHaveBeenLastCalledWith(expectedFilters);

        expect(
            screen.getByLabelText('From date'),
        ).toHaveValue('2026-12-01');
    });


    it('translates date validation errors without applying invalid filters', async () => {

        const user = userEvent.setup();

        render(
            <TransactionHistory darkMode={false} />,
        );

        fireEvent.change(
            screen.getByLabelText('From date'),
            {
                target: { value: '2026-12-25' },
            },
        );

        fireEvent.change(
            screen.getByLabelText('To date'),
            {
                target: { value: '2026-12-01' },
            },
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Apply Filters',
            }),
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Start date cannot be later than end date.',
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
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-01');

        expect(
            mocks.useCashTransactions,
        ).toHaveBeenLastCalledWith({
            page: 1,
            page_size: 25,
        });
    });


    it('preserves selected transaction details and exact monetary precision', async () => {

        const user = userEvent.setup();

        render(
            <TransactionHistory darkMode={false} />,
        );

        expect(
            screen.getByText(formattedAmount),
        ).toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'View transaction 501',
            }),
        );

        expect(
            mocks.useCashTransaction,
        ).toHaveBeenLastCalledWith(501);

        let detail = within(
            screen.getByRole('region', {
                name: 'Transaction details',
            }),
        );

        expect(
            detail.getByRole('heading', {
                name: 'Transaction #501',
            }),
        ).toBeInTheDocument();

        expect(
            detail.getByText(formattedAmount),
        ).toBeInTheDocument();

        expect(
            detail.getByText(transaction.reference),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        detail = within(
            screen.getByRole('region', {
                name: 'جزئیات معامله',
            }),
        );

        expect(
            detail.getByRole('heading', {
                name: 'معامله شماره 501',
            }),
        ).toBeInTheDocument();

        expect(
            detail.getByText('دریافت نقدی'),
        ).toBeInTheDocument();

        expect(
            detail.getByText(
                formatBusinessDate(
                    transaction.transaction_date,
                ),
            ),
        ).toBeInTheDocument();

        expect(
            detail.getByText(
                formatKabulDateTime(
                    transaction.created_at,
                ),
            ),
        ).toBeInTheDocument();

        expect(
            detail.getByText(formattedAmount),
        ).toBeInTheDocument();

        expect(
            detail.getByText(transaction.reference),
        ).toBeInTheDocument();

        expect(
            detail.getByText(
                transaction.journal_entry_number,
            ),
        ).toBeInTheDocument();

        expect(
            detail.getByText(transaction.description),
        ).toBeInTheDocument();

        expect(
            detail.getByText(
                'معاملات ثبت‌شده فقط قابل مشاهده هستند.',
            ),
        ).toBeInTheDocument();

        expect(
            mocks.useCashTransaction,
        ).toHaveBeenLastCalledWith(501);

        await user.click(
            detail.getByRole('button', {
                name: 'بستن جزئیات معامله',
            }),
        );

        expect(
            screen.queryByRole('region', {
                name: 'جزئیات معامله',
            }),
        ).not.toBeInTheDocument();

        expect(
            mocks.useCashTransaction,
        ).toHaveBeenLastCalledWith(0);
    });


    it('preserves applied filters during bilingual pagination', async () => {

        const user = userEvent.setup();

        render(
            <TransactionHistory darkMode={false} />,
        );

        await user.selectOptions(
            screen.getByRole('combobox', {
                name: 'Transaction type',
            }),
            'cash_in',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Apply Filters',
            }),
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Next',
            }),
        );

        expect(
            screen.getByText('Page 2 of 2'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();

        expect(
            mocks.useCashTransactions,
        ).toHaveBeenLastCalledWith({
            page: 2,
            page_size: 25,
            transaction_type: 'cash_in',
        });

        expect(
            screen.getByRole('button', {
                name: 'بعدی',
            }),
        ).toBeDisabled();

        await user.click(
            screen.getByRole('button', {
                name: 'قبلی',
            }),
        );

        expect(
            mocks.useCashTransactions,
        ).toHaveBeenLastCalledWith({
            page: 1,
            page_size: 25,
            transaction_type: 'cash_in',
        });

        expect(
            screen.getByRole('button', {
                name: 'قبلی',
            }),
        ).toBeDisabled();

        await user.selectOptions(
            screen.getByRole('combobox', {
                name: 'تعداد ریکاردها در صفحه',
            }),
            '10',
        );

        expect(
            mocks.useCashTransactions,
        ).toHaveBeenLastCalledWith({
            page: 1,
            page_size: 10,
            transaction_type: 'cash_in',
        });

        expect(
            screen.getByText('صفحه 1 از 3'),
        ).toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'پاک کردن فیلترها',
            }),
        );

        expect(
            mocks.useCashTransactions,
        ).toHaveBeenLastCalledWith({
            page: 1,
            page_size: 25,
        });
    });


    it('translates empty results and filter loading warnings', async () => {

        mocks.useCashTransactions.mockReturnValue(
            successQuery(
                {
                    count: 0,
                    page: 1,
                    page_size: 25,
                    total_pages: 0,
                    has_next: false,
                    has_previous: false,
                    results: [],
                },
                mocks.refreshTransactions,
            ),
        );

        mocks.useCashRegisters.mockReturnValue({
            data: [],
            isSuccess: false,
            isError: true,
            isPending: false,
            isFetching: false,
            refetch: mocks.refreshRegisters,
        });

        render(
            <TransactionHistory darkMode={false} />,
        );

        expect(
            screen.getByText(
                'No transactions match the selected filters.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Some filter options could not be loaded.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'هیچ معامله‌ای مطابق فیلترهای انتخاب‌شده یافت نشد.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'بعضی گزینه‌های فیلتر بارگیری نشد.',
        );

        expect(
            screen.getByText('0 معامله یافت شد'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('صفحه 1 از 1'),
        ).toBeInTheDocument();
    });


    it('refreshes history and selected details without changing their identity', async () => {

        const user = userEvent.setup();

        render(
            <TransactionHistory darkMode={false} />,
        );

        await user.click(
            screen.getByRole('button', {
                name: 'View transaction 501',
            }),
        );

        await switchLanguage('fa');

        await user.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی',
            }),
        );

        expect(
            mocks.refreshRegisters,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.refreshAccounts,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.refreshTransactions,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.refreshDetail,
        ).toHaveBeenCalledTimes(1);

        expect(
            screen.getByRole('heading', {
                name: 'معامله شماره 501',
            }),
        ).toBeInTheDocument();

        expect(
            mocks.useCashTransaction,
        ).toHaveBeenLastCalledWith(501);
    });


    it('preserves transaction history access restrictions in both languages', async () => {

        mocks.useTreasuryPermissions.mockReturnValue({
            canView: false,
        });

        const { container } = render(
            <TransactionHistory darkMode={false} />,
        );

        expect(
            container,
        ).toBeEmptyDOMElement();

        await switchLanguage('fa');

        expect(
            container,
        ).toBeEmptyDOMElement();

        expect(
            screen.queryByText(formattedAmount),
        ).not.toBeInTheDocument();

        expect(
            mocks.refreshTransactions,
        ).not.toHaveBeenCalled();
    });

});

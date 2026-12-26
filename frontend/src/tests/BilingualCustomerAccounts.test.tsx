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
    within,
    waitFor,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import CustomerAccountManagement from '../features/customers/components/CustomerAccountManagement';

import { changeAppLanguage } from '../i18n';

import type {
    Customer,
    CustomerAccount,
    CustomerAccountFilters,
} from '../types/customers';


const mocks = vi.hoisted(() => ({
    useCustomerAccounts: vi.fn(),
    useCustomerPermissions: vi.fn(),
    useCurrencies: vi.fn(),
    createAccount: vi.fn(),
}));


vi.mock('../hooks/useCustomers', () => ({
    useCustomerAccounts: mocks.useCustomerAccounts,
    useCustomerPermissions: mocks.useCustomerPermissions,

    useCreateCustomerAccount: () => ({
        mutateAsync: mocks.createAccount,
        isPending: false,
    }),
}));


vi.mock('../hooks/useCurrencies', () => ({
    useCurrencies: mocks.useCurrencies,
}));


vi.mock(
    '../features/customers/components/CustomerBalance',
    () => ({
        default: ({ accountId }: { accountId: number }) => (
            <div data-testid="selected-balance">
                {accountId}
            </div>
        ),
    }),
);


vi.mock(
    '../features/customers/components/CustomerStatement',
    () => ({
        default: ({ accountId }: { accountId: number }) => (
            <div data-testid="selected-statement">
                {accountId}
            </div>
        ),
    }),
);


const customer: Customer = {
    id: 10,
    code: 'KBL-01',
    name: 'Kabul Customer',
    province: 'Kabul',
    city: 'Kabul',
    phone: '0700123456',
    address: '',
    notes: '',
    is_active: true,
    created_by_id: 1,
    created_by: 'admin',
    created_at: '2026-12-25T10:00:00Z',
    updated_at: '2026-12-25T10:00:00Z',
};


const afnAccount: CustomerAccount = {
    id: 17,
    customer_id: 10,
    customer_code: 'KBL-01',
    customer_name: 'Kabul Customer',
    currency_id: 1,
    currency: 'AFN',
    decimal_places: 2,
    receivable_account_id: 101,
    receivable_account_code: '1300-AFN-KBL01',
    payable_account_id: 102,
    payable_account_code: '2200-AFN-KBL01',
    is_active: true,
    created_by_id: 1,
    created_at: '2026-12-25T10:00:00Z',
    updated_at: '2026-12-25T10:00:00Z',
};


const eurAccount: CustomerAccount = {
    ...afnAccount,
    id: 18,
    currency_id: 3,
    currency: 'EUR',
    receivable_account_id: 103,
    receivable_account_code: '1300-EUR-KBL01',
    payable_account_id: 104,
    payable_account_code: '2200-EUR-KBL01',
    is_active: false,
};


const usdAccount: CustomerAccount = {
    ...afnAccount,
    id: 19,
    currency_id: 2,
    currency: 'USD',
    receivable_account_id: 105,
    receivable_account_code: '1300-USD-KBL01',
    payable_account_id: 106,
    payable_account_code: '2200-USD-KBL01',
};


const currencies = [
    {
        id: 1,
        code: 'AFN',
        name_en: 'Afghan Afghani',
        is_active: true,
    },
    {
        id: 2,
        code: 'USD',
        name_en: 'US Dollar',
        is_active: true,
    },
    {
        id: 3,
        code: 'EUR',
        name_en: 'Euro',
        is_active: true,
    },
    {
        id: 4,
        code: 'GBP',
        name_en: 'British Pound',
        is_active: false,
    },
];


const secondPageCurrencies = [
    {
        id: 5,
        code: 'PKR',
        name_en: 'Pakistani Rupee',
        is_active: true,
    },
];


async function switchLanguage(
    language: 'en' | 'fa',
) {
    await act(async () => {
        await changeAppLanguage(language);
    });
}


function renderAccounts(
    selectedCustomer: Customer = customer,
) {
    return render(
        <CustomerAccountManagement
            customer={selectedCustomer}
            darkMode={false}
        />,
    );
}


beforeEach(async () => {

    vi.resetAllMocks();

    await switchLanguage('en');

    mocks.useCustomerPermissions.mockReturnValue({
        canView: true,
        canManage: true,
    });

    mocks.useCustomerAccounts.mockImplementation(
        (filters: CustomerAccountFilters) => {

            const page = filters.page ?? 1;

            return {
                data: {
                    count: 26,
                    page,
                    page_size: 25,
                    total_pages: 2,
                    has_previous: page > 1,
                    has_next: page < 2,
                    results: [
                        afnAccount,
                        eurAccount,
                    ],
                },
                isPending: false,
                isError: false,
                isSuccess: true,
            };
        },
    );

    mocks.useCurrencies.mockImplementation(
        (filters: { page?: number }) => {

            const page = filters.page ?? 1;

            return {
                data: {
                    count: 5,
                    previous:
                        page > 1
                            ? '/api/currencies/?page=1'
                            : null,

                    next:
                        page < 2
                            ? '/api/currencies/?page=2'
                            : null,

                    results:
                        page === 1
                            ? currencies
                            : secondPageCurrencies,
                },
                isPending: false,
                isError: false,
                isSuccess: true,
            };
        },
    );

    mocks.createAccount.mockResolvedValue(
        usdAccount,
    );

});


afterEach(async () => {

    cleanup();

    await switchLanguage('fa');

});


describe('Bilingual customer currency accounts', () => {


    it('preserves currency eligibility and submits an unchanged account creation request in Dari', async () => {

        const user = userEvent.setup();

        renderAccounts();

        expect(
            screen.getByRole('option', {
                name: 'USD - US Dollar',
            }),
        ).toBeInTheDocument();

        // Existing currencies and inactive currencies
        // must not become eligible for creation.

        expect(
            screen.queryByRole('option', {
                name: 'AFN - Afghan Afghani',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('option', {
                name: 'EUR - Euro',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('option', {
                name: 'GBP - British Pound',
            }),
        ).not.toBeInTheDocument();

        await user.selectOptions(
            screen.getByRole('combobox', {
                name: 'Currency',
            }),
            '2',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'حساب‌های مشتری',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('combobox', {
                name: 'اسعار',
            }),
        ).toHaveValue('2');

        expect(
            screen.getByRole('option', {
                name: 'USD - دالر امریکایی',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('option', {
                name: 'AFN - افغانی',
            }),
        ).not.toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'ایجاد حساب',
            }),
        );

        await waitFor(() => {

            expect(
                mocks.createAccount,
            ).toHaveBeenCalledExactlyOnceWith({
                customer_id: 10,
                currency_id: 2,
            });

        });

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'حساب ارزی با موفقیت ایجاد شد.',
        );

        expect(
            screen.getByTestId('selected-balance'),
        ).toHaveTextContent('19');

        expect(
            screen.getByTestId('selected-statement'),
        ).toHaveTextContent('19');

        await switchLanguage('en');

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Currency account created successfully.',
        );

        expect(
            mocks.createAccount,
        ).toHaveBeenCalledTimes(1);
    });


    it('preserves selected account identity and ledger codes during language switching', async () => {

        const user = userEvent.setup();

        renderAccounts();

        const afnRow = within(
            screen.getByRole('row', {
                name: /1300-AFN-KBL01/,
            }),
        );

        await user.click(
            afnRow.getByRole('button', {
                name: 'View Account',
            }),
        );

        expect(
            screen.getByTestId('selected-balance'),
        ).toHaveTextContent('17');

        expect(
            screen.getByTestId('selected-statement'),
        ).toHaveTextContent('17');

        await switchLanguage('fa');

        expect(
            screen.getByTestId('selected-balance'),
        ).toHaveTextContent('17');

        expect(
            screen.getByTestId('selected-statement'),
        ).toHaveTextContent('17');

        expect(
            screen.getByRole('columnheader', {
                name: 'حساب مطالبات',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('columnheader', {
                name: 'حساب سپرده',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText('1300-AFN-KBL01'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('2200-AFN-KBL01'),
        ).toBeInTheDocument();

        const activeRow = within(
            screen.getByRole('row', {
                name: /1300-AFN-KBL01/,
            }),
        );

        expect(
            activeRow.getByText('فعال'),
        ).toBeInTheDocument();

        const inactiveRow = within(
            screen.getByRole('row', {
                name: /1300-EUR-KBL01/,
            }),
        );

        expect(
            inactiveRow.getByText('غیرفعال'),
        ).toBeInTheDocument();

        await switchLanguage('en');

        expect(
            screen.getByTestId('selected-balance'),
        ).toHaveTextContent('17');

        expect(
            mocks.createAccount,
        ).not.toHaveBeenCalled();
    });


    it('preserves currency and account pagination in both languages', async () => {

        const user = userEvent.setup();

        renderAccounts();

        await user.click(
            screen.getByRole('button', {
                name: 'Next currencies',
            }),
        );

        expect(
            screen.getByRole('option', {
                name: 'PKR - Pakistani Rupee',
            }),
        ).toBeInTheDocument();

        await user.selectOptions(
            screen.getByRole('combobox', {
                name: 'Currency',
            }),
            '5',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Next',
            }),
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('combobox', {
                name: 'اسعار',
            }),
        ).toHaveValue('5');

        expect(
            screen.getByRole('option', {
                name: 'PKR - روپیه پاکستانی',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText('صفحه 2'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();

        expect(
            mocks.useCurrencies,
        ).toHaveBeenLastCalledWith({
            is_active: true,
            page: 2,
        });

        expect(
            mocks.useCustomerAccounts,
        ).toHaveBeenLastCalledWith({
            customer_id: 10,
            page: 2,
            page_size: 25,
        });

        await user.click(
            screen.getByRole('button', {
                name: 'اسعار قبلی',
            }),
        );

        expect(
            screen.getByRole('combobox', {
                name: 'اسعار',
            }),
        ).toHaveValue('');

        expect(
            mocks.useCurrencies,
        ).toHaveBeenLastCalledWith({
            is_active: true,
            page: 1,
        });

        await user.click(
            screen.getByRole('button', {
                name: 'قبلی',
            }),
        );

        expect(
            mocks.useCustomerAccounts,
        ).toHaveBeenLastCalledWith({
            customer_id: 10,
            page: 1,
            page_size: 25,
        });
    });


    it('preserves the selected currency after an unsuccessful creation request', async () => {

        const user = userEvent.setup();

        mocks.createAccount.mockRejectedValue(
            new Error('Currency account already exists.'),
        );

        renderAccounts();

        await user.selectOptions(
            screen.getByRole('combobox', {
                name: 'Currency',
            }),
            '2',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Create Account',
            }),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Currency account already exists.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('combobox', {
                name: 'اسعار',
            }),
        ).toHaveValue('2');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Currency account already exists.',
        );

        expect(
            mocks.createAccount,
        ).toHaveBeenCalledTimes(1);

        expect(
            screen.queryByRole('status'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByTestId('selected-balance'),
        ).not.toBeInTheDocument();
    });


    it('preserves read-only account management permissions in both languages', async () => {

        const user = userEvent.setup();

        mocks.useCustomerPermissions.mockReturnValue({
            canView: true,
            canManage: false,
        });

        renderAccounts();

        expect(
            screen.queryByRole('heading', {
                name: 'Create Currency Account',
            }),
        ).not.toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.queryByRole('heading', {
                name: 'ایجاد حساب ارزی',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'ایجاد حساب',
            }),
        ).not.toBeInTheDocument();

        const row = within(
            screen.getByRole('row', {
                name: /1300-AFN-KBL01/,
            }),
        );

        await user.click(
            row.getByRole('button', {
                name: 'مشاهده حساب',
            }),
        );

        expect(
            screen.getByTestId('selected-balance'),
        ).toHaveTextContent('17');

        expect(
            mocks.createAccount,
        ).not.toHaveBeenCalled();
    });


    it('prevents currency account creation for inactive customers in both languages', async () => {

        renderAccounts({
            ...customer,
            is_active: false,
        });

        expect(
            screen.queryByRole('button', {
                name: 'Create Account',
            }),
        ).not.toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.queryByRole('button', {
                name: 'ایجاد حساب',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.getByText('1300-AFN-KBL01'),
        ).toBeInTheDocument();

        expect(
            mocks.createAccount,
        ).not.toHaveBeenCalled();
    });


    it('translates empty account states without creating financial records', async () => {

        mocks.useCustomerAccounts.mockReturnValue({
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
            isError: false,
            isSuccess: true,
        });

        renderAccounts();

        expect(
            screen.getByText(
                'No currency accounts found.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Total accounts: 0'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'هیچ حساب ارزی یافت نشد.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'تعداد مجموعی حساب‌ها: 0',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'ایجاد حساب',
            }),
        ).toBeDisabled();

        expect(
            mocks.createAccount,
        ).not.toHaveBeenCalled();
    });

});


vi.mock(
    '../features/customers/components/CustomerFinancialForm',
    () => ({
        default: () => null,
    }),
);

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
    waitFor,
    within,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import {
    MemoryRouter,
    Outlet,
    Route,
    Routes,
} from 'react-router-dom';

import CustomersPage from '../features/customers/CustomersPage';

import CustomerManagement from '../features/customers/components/CustomerManagement';

import { changeAppLanguage } from '../i18n';

import type {
    Customer,
    CustomerFilters,
} from '../types/customers';


const mocks = vi.hoisted(() => ({
    useAuth: vi.fn(),
    useCustomerPermissions: vi.fn(),
    useCustomers: vi.fn(),
    useCustomer: vi.fn(),
    createCustomer: vi.fn(),
    updateCustomer: vi.fn(),
    onSelect: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.useAuth,
}));


vi.mock('../hooks/useCustomers', () => ({
    useCustomerPermissions: mocks.useCustomerPermissions,
    useCustomers: mocks.useCustomers,
    useCustomer: mocks.useCustomer,

    useCreateCustomer: () => ({
        mutateAsync: mocks.createCustomer,
        isPending: false,
    }),

    useUpdateCustomer: () => ({
        mutateAsync: mocks.updateCustomer,
        isPending: false,
    }),
}));


vi.mock(
    '../features/customers/components/CustomerAccountManagement',
    () => ({
        default: ({ customer }: { customer: Customer }) => (
            <div data-testid="selected-customer-account">
                {customer.id} - {customer.name}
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
    address: 'Kabul address',
    notes: 'Existing customer notes',
    is_active: true,
    created_by_id: 1,
    created_by: 'admin',
    created_at: '2026-12-25T10:00:00Z',
    updated_at: '2026-12-25T10:00:00Z',
};


const inactiveCustomer: Customer = {
    ...customer,
    id: 11,
    code: 'OLD-01',
    name: 'Old Customer',
    province: 'Balkh',
    is_active: false,
};


async function switchLanguage(
    language: 'en' | 'fa',
) {
    await act(async () => {
        await changeAppLanguage(language);
    });
}


function renderManagement() {

    return render(
        <CustomerManagement
            darkMode={false}
            selectedId={0}
            onSelect={mocks.onSelect}
        />,
    );
}


function renderCustomersPage() {

    return render(
        <MemoryRouter>
            <Routes>
                <Route
                    element={
                        <Outlet
                            context={{
                                darkMode: false,
                                pageTitle: 'Customers',
                            }}
                        />
                    }
                >
                    <Route
                        path="/"
                        element={<CustomersPage />}
                    />
                </Route>
            </Routes>
        </MemoryRouter>,
    );
}


beforeEach(async () => {

    vi.resetAllMocks();

    await switchLanguage('en');

    mocks.useAuth.mockReturnValue({
        user: {
            id: 1,
            username: 'admin',
            role: 'owner',
            is_active: true,
        },
    });

    mocks.useCustomerPermissions.mockReturnValue({
        canView: true,
        canManage: true,
    });

    mocks.useCustomers.mockImplementation(
        (filters: CustomerFilters) => {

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
                        customer,
                        inactiveCustomer,
                    ],
                },
                isPending: false,
                isError: false,
                isSuccess: true,
            };
        },
    );

    mocks.useCustomer.mockImplementation(
        (id: number) => ({
            data:
                id === customer.id
                    ? customer
                    : undefined,

            isPending: false,
            isError: false,
        }),
    );

    mocks.createCustomer.mockResolvedValue({
        ...customer,
        id: 21,
        code: 'NEW-01',
        name: 'New Customer',
    });

    mocks.updateCustomer.mockResolvedValue({
        ...customer,
        name: 'Updated Kabul Customer',
    });
});


afterEach(async () => {

    cleanup();

    await switchLanguage('fa');

});


describe('Bilingual Customer Management', () => {


    it('preserves registration data and submits unchanged customer information in Dari', async () => {

        const user = userEvent.setup();

        renderManagement();

        await user.click(
            screen.getByRole('button', {
                name: '+ New Customer',
            }),
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Customer Code',
            }),
            'new-01',
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Customer Name',
            }),
            'New Customer',
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Province',
            }),
            'Kabul',
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Phone',
            }),
            '0700111222',
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Notes',
            }),
            'Original English notes',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'مشتری جدید',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('textbox', {
                name: 'کد مشتری',
            }),
        ).toHaveValue('new-01');

        expect(
            screen.getByRole('textbox', {
                name: 'نام مشتری',
            }),
        ).toHaveValue('New Customer');

        expect(
            screen.getByRole('textbox', {
                name: 'ولایت',
            }),
        ).toHaveValue('Kabul');

        expect(
            screen.getByRole('textbox', {
                name: 'شماره تماس',
            }),
        ).toHaveValue('0700111222');

        expect(
            screen.getByRole('textbox', {
                name: 'ملاحظات',
            }),
        ).toHaveValue('Original English notes');

        await user.click(
            screen.getByRole('button', {
                name: 'ذخیره معلومات مشتری',
            }),
        );

        await waitFor(() => {

            expect(
                mocks.createCustomer,
            ).toHaveBeenCalledExactlyOnceWith({
                code: 'NEW-01',
                name: 'New Customer',
                province: 'Kabul',
                city: '',
                phone: '0700111222',
                address: '',
                notes: 'Original English notes',
            });

        });

        expect(
            mocks.onSelect,
        ).toHaveBeenCalledWith(21);

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'مشتری با موفقیت ثبت شد.',
        );

        await switchLanguage('en');

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Customer created successfully.',
        );

        expect(
            mocks.updateCustomer,
        ).not.toHaveBeenCalled();
    });


    it('preserves edit mode and protects the existing customer code', async () => {

        const user = userEvent.setup();

        renderManagement();

        const row = within(
            screen.getByRole('row', {
                name: /KBL-01/,
            }),
        );

        await user.click(
            row.getByRole('button', {
                name: 'Edit',
            }),
        );

        expect(
            screen.getByRole('textbox', {
                name: 'Customer Code',
            }),
        ).toBeDisabled();

        await user.clear(
            screen.getByRole('textbox', {
                name: 'Customer Name',
            }),
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Customer Name',
            }),
            'Updated Kabul Customer',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'ویرایش مشتری',
            }),
        ).toBeInTheDocument();

        const code = screen.getByRole('textbox', {
            name: 'کد مشتری',
        });

        expect(code).toBeDisabled();
        expect(code).toHaveValue('KBL-01');

        expect(
            screen.getByRole('textbox', {
                name: 'نام مشتری',
            }),
        ).toHaveValue('Updated Kabul Customer');

        expect(
            screen.getByRole('textbox', {
                name: 'شماره تماس',
            }),
        ).toHaveValue('0700123456');

        await user.click(
            screen.getByRole('button', {
                name: 'ذخیره معلومات مشتری',
            }),
        );

        await waitFor(() => {

            expect(
                mocks.updateCustomer,
            ).toHaveBeenCalledExactlyOnceWith({
                id: 10,
                data: {
                    name: 'Updated Kabul Customer',
                    province: 'Kabul',
                    city: 'Kabul',
                    phone: '0700123456',
                    address: 'Kabul address',
                    notes: 'Existing customer notes',
                },
            });

        });

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'معلومات مشتری با موفقیت به‌روز شد.',
        );

        await switchLanguage('en');

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Customer updated successfully.',
        );

        expect(
            mocks.createCustomer,
        ).not.toHaveBeenCalled();
    });


    it('preserves search pagination and customer status in both languages', async () => {

        const user = userEvent.setup();

        renderManagement();

        await user.type(
            screen.getByRole('textbox', {
                name: 'Search customers',
            }),
            'Kabul',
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
            screen.getByRole('textbox', {
                name: 'جستجوی مشتریان',
            }),
        ).toHaveValue('Kabul');

        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();

        expect(
            mocks.useCustomers,
        ).toHaveBeenLastCalledWith({
            search: 'Kabul',
            page: 2,
            page_size: 25,
        });

        const activeRow = within(
            screen.getByRole('row', {
                name: /KBL-01/,
            }),
        );

        const inactiveRow = within(
            screen.getByRole('row', {
                name: /OLD-01/,
            }),
        );

        expect(
            activeRow.getByText('فعال'),
        ).toBeInTheDocument();

        expect(
            inactiveRow.getByText('غیرفعال'),
        ).toBeInTheDocument();

        expect(
            activeRow.getByText('Kabul Customer'),
        ).toBeInTheDocument();

        expect(
            activeRow.getByText('0700123456'),
        ).toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'قبلی',
            }),
        );

        expect(
            mocks.useCustomers,
        ).toHaveBeenLastCalledWith({
            search: 'Kabul',
            page: 1,
            page_size: 25,
        });
    });


    it('preserves form information and backend errors after an unsuccessful save', async () => {

        const user = userEvent.setup();

        mocks.createCustomer.mockRejectedValue(
            new Error('Customer code is already registered.'),
        );

        renderManagement();

        await user.click(
            screen.getByRole('button', {
                name: '+ New Customer',
            }),
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Customer Code',
            }),
            'KBL-01',
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Customer Name',
            }),
            'Duplicate Code Test',
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Province',
            }),
            'Kabul',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Save Customer',
            }),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Customer code is already registered.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Customer code is already registered.',
        );

        expect(
            screen.getByRole('textbox', {
                name: 'کد مشتری',
            }),
        ).toHaveValue('KBL-01');

        expect(
            screen.getByRole('textbox', {
                name: 'نام مشتری',
            }),
        ).toHaveValue('Duplicate Code Test');

        expect(
            mocks.createCustomer,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.onSelect,
        ).not.toHaveBeenCalled();

        expect(
            screen.queryByRole('status'),
        ).not.toBeInTheDocument();
    });


    it('preserves read-only customer management permissions', async () => {

        const user = userEvent.setup();

        mocks.useCustomerPermissions.mockReturnValue({
            canView: true,
            canManage: false,
        });

        renderManagement();

        expect(
            screen.queryByRole('button', {
                name: '+ New Customer',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Edit',
            }),
        ).not.toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.queryByRole('button', {
                name: '+ مشتری جدید',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'ویرایش',
            }),
        ).not.toBeInTheDocument();

        const row = within(
            screen.getByRole('row', {
                name: /KBL-01/,
            }),
        );

        await user.click(
            row.getByRole('button', {
                name: 'مشاهده',
            }),
        );

        expect(
            mocks.onSelect,
        ).toHaveBeenCalledWith(10);

        expect(
            mocks.createCustomer,
        ).not.toHaveBeenCalled();

        expect(
            mocks.updateCustomer,
        ).not.toHaveBeenCalled();
    });


    it('preserves the selected customer when switching the entire page language', async () => {

        const user = userEvent.setup();

        renderCustomersPage();

        expect(
            screen.getByRole('heading', {
                name: 'Customer Management',
            }),
        ).toBeInTheDocument();

        const row = within(
            screen.getByRole('row', {
                name: /KBL-01/,
            }),
        );

        await user.click(
            row.getByRole('button', {
                name: 'View',
            }),
        );

        expect(
            screen.getByTestId('selected-customer-account'),
        ).toHaveTextContent('10 - Kabul Customer');

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'مدیریت مشتریان',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByTestId('selected-customer-account'),
        ).toHaveTextContent('10 - Kabul Customer');

        expect(
            mocks.useCustomer,
        ).toHaveBeenLastCalledWith(10);

        await switchLanguage('en');

        expect(
            screen.getByTestId('selected-customer-account'),
        ).toHaveTextContent('10 - Kabul Customer');
    });


    it('prevents unauthorized access to the Customer Management page in both languages', async () => {

        mocks.useCustomerPermissions.mockReturnValue({
            canView: false,
            canManage: false,
        });

        renderCustomersPage();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to view customers.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'شما اجازه مشاهده مشتریان را ندارید.',
        );

        expect(
            screen.queryByText('Kabul Customer'),
        ).not.toBeInTheDocument();

        expect(
            mocks.useCustomers,
        ).not.toHaveBeenCalled();

        expect(
            mocks.useCustomer,
        ).not.toHaveBeenCalled();
    });

});

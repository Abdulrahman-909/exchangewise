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
    within,
} from '@testing-library/react';

import ExpenseCategoryManagement from '../features/expenses/components/ExpenseCategoryManagement';

import ExpensesPage from '../features/expenses/ExpensesPage';

import { changeAppLanguage } from '../i18n';

import type {
    ExpenseCategory,
    ExpenseCategoryFilters,
} from '../types/expenses';


const mocks = vi.hoisted(() => ({
    categories: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    refresh: vi.fn(),
    canManage: true,
    canView: true,
}));


vi.mock('../hooks/useExpenses', () => ({
    useExpenseCategories: mocks.categories,

    useCreateExpenseCategory: () => ({
        mutateAsync: mocks.create,
        isPending: false,
    }),

    useUpdateExpenseCategory: () => ({
        mutateAsync: mocks.update,
        isPending: false,
    }),

    useExpensePermissions: () => ({
        canManage: mocks.canManage,
        canView: mocks.canView,
    }),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: () => ({
        user: {
            id: 1,
            username: 'admin',
            role: 'owner',
        },
    }),
}));


vi.mock('react-router-dom', () => ({
    useOutletContext: () => ({
        darkMode: false,
        pageTitle: 'Expenses',
    }),
}));


vi.mock(
    '../features/expenses/components/ExpenseFinancialForm',
    () => ({
        default: () => null,
    }),
);


vi.mock(
    '../features/expenses/components/ExpenseTransactionHistory',
    () => ({
        default: () => null,
    }),
);


const category: ExpenseCategory = {
    id: 1,
    code: 'RENT',
    name_en: 'Office Rent',
    name_fa: 'کرایه دفتر',
    kind: 'expense',
    description: 'Monthly office rent',
    is_active: true,
    created_by_id: 1,
    created_by: 'admin',
    created_at: '2026-12-23T10:00:00Z',
    updated_at: '2026-12-23T10:00:00Z',
};


async function switchLanguage(language: 'en' | 'fa') {

    await act(async () => {
        await changeAppLanguage(language);
    });
}


function renderCategories() {

    return render(
        <ExpenseCategoryManagement darkMode={false} />,
    );
}


function categoryForm(title: string) {

    const form = screen.getByRole('heading', {
        name: title,
    }).closest('form');

    if (!form) {
        throw new Error('Category form not found.');
    }

    return within(form);
}


beforeEach(async () => {

    localStorage.clear();

    await changeAppLanguage('en');

    mocks.canManage = true;

    mocks.canView = true;

    mocks.categories.mockReset();

    mocks.create.mockReset();

    mocks.update.mockReset();

    mocks.refresh.mockReset();

    mocks.create.mockResolvedValue(category);

    mocks.update.mockResolvedValue(category);

    mocks.categories.mockImplementation(
        (filters: ExpenseCategoryFilters) => {

            const page = filters.page ?? 1;

            return {
                data: {
                    count: 26,
                    page,
                    page_size: 25,
                    total_pages: 2,
                    has_previous: page > 1,
                    has_next: page < 2,
                    results: [category],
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


describe('Bilingual expense category management', () => {

    it('preserves category creation fields and submits original data in Dari', async () => {

        renderCategories();

        fireEvent.click(
            screen.getByRole('button', {
                name: '+ New Category',
            }),
        );

        const form = categoryForm('Create Category');

        fireEvent.change(
            form.getByLabelText('Category code'),
            { target: { value: 'SERVICE' } },
        );

        fireEvent.change(
            form.getByLabelText('Category type'),
            { target: { value: 'income' } },
        );

        fireEvent.change(
            form.getByLabelText('English name'),
            { target: { value: 'Service Income' } },
        );

        fireEvent.change(
            form.getByLabelText('Dari name'),
            { target: { value: 'عواید خدمات' } },
        );

        fireEvent.change(
            form.getByLabelText('Description'),
            { target: { value: 'Service charges' } },
        );

        await switchLanguage('fa');

        expect(
            form.getByLabelText('کود نوع'),
        ).toHaveValue('SERVICE');

        expect(
            form.getByLabelText('نوع عواید یا مصارف'),
        ).toHaveValue('income');

        expect(
            form.getByLabelText('نام انگلیسی'),
        ).toHaveValue('Service Income');

        expect(
            form.getByLabelText('نام دری'),
        ).toHaveValue('عواید خدمات');

        expect(
            form.getByLabelText('شرح'),
        ).toHaveValue('Service charges');

        expect(mocks.create).not.toHaveBeenCalled();

        fireEvent.click(
            form.getByRole('button', {
                name: 'ذخیره نوع',
            }),
        );

        await waitFor(() => {
            expect(mocks.create).toHaveBeenCalledTimes(1);
        });

        expect(mocks.create).toHaveBeenCalledWith({
            code: 'SERVICE',
            kind: 'income',
            name_en: 'Service Income',
            name_fa: 'عواید خدمات',
            description: 'Service charges',
        });

        expect(
            await screen.findByText(
                'نوع جدید با موفقیت ایجاد شد.',
            ),
        ).toBeInTheDocument();

        await switchLanguage('en');

        expect(
            screen.getByText('Category created successfully.'),
        ).toBeInTheDocument();

        expect(mocks.create).toHaveBeenCalledTimes(1);
    });


    it('preserves edit mode and protects immutable category fields', async () => {

        renderCategories();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Edit',
            }),
        );

        const form = categoryForm('Edit Category');

        expect(
            form.getByLabelText('Category code'),
        ).toBeDisabled();

        expect(
            form.getByLabelText('Category type'),
        ).toBeDisabled();

        fireEvent.change(
            form.getByLabelText('English name'),
            { target: { value: 'Updated Office Rent' } },
        );

        fireEvent.click(
            form.getByLabelText('Category is active'),
        );

        await switchLanguage('fa');

        expect(
            form.getByLabelText('کود نوع'),
        ).toHaveValue('RENT');

        expect(
            form.getByLabelText('کود نوع'),
        ).toBeDisabled();

        expect(
            form.getByLabelText('نوع عواید یا مصارف'),
        ).toBeDisabled();

        expect(
            form.getByLabelText('نام انگلیسی'),
        ).toHaveValue('Updated Office Rent');

        expect(
            form.getByLabelText('این نوع فعال است'),
        ).not.toBeChecked();

        fireEvent.click(
            form.getByRole('button', {
                name: 'ذخیره نوع',
            }),
        );

        await waitFor(() => {
            expect(mocks.update).toHaveBeenCalledTimes(1);
        });

        expect(mocks.update).toHaveBeenCalledWith({
            id: 1,
            data: {
                name_en: 'Updated Office Rent',
                name_fa: 'کرایه دفتر',
                description: 'Monthly office rent',
                is_active: false,
            },
        });

        expect(mocks.create).not.toHaveBeenCalled();
    });


    it('translates existing validation errors without clearing the form', async () => {

        renderCategories();

        fireEvent.click(
            screen.getByRole('button', {
                name: '+ New Category',
            }),
        );

        const form = categoryForm('Create Category');

        fireEvent.change(
            form.getByLabelText('Category code'),
            { target: { value: 'BAD CODE' } },
        );

        fireEvent.change(
            form.getByLabelText('English name'),
            { target: { value: 'Test Category' } },
        );

        fireEvent.click(
            form.getByRole('button', {
                name: 'Save Category',
            }),
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Enter a valid category code',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'کود معتبر را با حداکثر ۲۰ حرف انگلیسی',
        );

        expect(
            form.getByLabelText('کود نوع'),
        ).toHaveValue('BAD CODE');

        expect(
            form.getByLabelText('نام انگلیسی'),
        ).toHaveValue('Test Category');

        expect(mocks.create).not.toHaveBeenCalled();
    });


    it('preserves category filters and pagination in both languages', async () => {

        renderCategories();

        fireEvent.change(
            screen.getByLabelText('Search categories'),
            { target: { value: 'RENT' } },
        );

        fireEvent.change(
            screen.getByLabelText('Category type'),
            { target: { value: 'expense' } },
        );

        fireEvent.change(
            screen.getByLabelText('Category status'),
            { target: { value: 'active' } },
        );

        fireEvent.click(
            screen.getByRole('button', { name: 'Next' }),
        );

        await switchLanguage('fa');

        expect(
            screen.getByLabelText('جستجوی انواع'),
        ).toHaveValue('RENT');

        expect(
            screen.getByLabelText('نوع عواید یا مصارف'),
        ).toHaveValue('expense');

        expect(
            screen.getByLabelText('وضعیت نوع'),
        ).toHaveValue('active');

        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();

        expect(mocks.categories).toHaveBeenLastCalledWith({
            search: 'RENT',
            kind: 'expense',
            is_active: true,
            page: 2,
            page_size: 25,
        });

        fireEvent.click(
            screen.getByRole('button', {
                name: 'پاک کردن فیلترها',
            }),
        );

        expect(mocks.categories).toHaveBeenLastCalledWith({
            search: undefined,
            kind: undefined,
            is_active: undefined,
            page: 1,
            page_size: 25,
        });
    });


    it('preserves backend errors and category data after unsuccessful creation', async () => {

        mocks.create.mockRejectedValueOnce(
            new Error('Category code already exists.'),
        );

        renderCategories();

        fireEvent.click(
            screen.getByRole('button', {
                name: '+ New Category',
            }),
        );

        const form = categoryForm('Create Category');

        fireEvent.change(
            form.getByLabelText('Category code'),
            { target: { value: 'RENT' } },
        );

        fireEvent.change(
            form.getByLabelText('English name'),
            { target: { value: 'Another Rent Category' } },
        );

        fireEvent.click(
            form.getByRole('button', {
                name: 'Save Category',
            }),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Category code already exists.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Category code already exists.',
        );

        expect(
            form.getByLabelText('کود نوع'),
        ).toHaveValue('RENT');

        expect(
            form.getByLabelText('نام انگلیسی'),
        ).toHaveValue('Another Rent Category');

        expect(mocks.create).toHaveBeenCalledTimes(1);
    });


    it('preserves read-only category access in both languages', async () => {

        mocks.canManage = false;

        renderCategories();

        expect(
            screen.getByText('Office Rent'),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: '+ New Category',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Edit',
            }),
        ).not.toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText('کرایه دفتر'),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: '+ نوع جدید',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'ویرایش',
            }),
        ).not.toBeInTheDocument();

        expect(mocks.create).not.toHaveBeenCalled();

        expect(mocks.update).not.toHaveBeenCalled();
    });


    it('translates the expenses page and preserves access restrictions', async () => {

        const { rerender } = render(<ExpensesPage />);

        expect(
            screen.getByRole('heading', {
                name: 'Income and Expense Management',
            }),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'مدیریت عواید و مصارف',
            }),
        ).toBeInTheDocument();

        mocks.canView = false;

        rerender(<ExpensesPage />);

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'شما صلاحیت مشاهده مصارف را ندارید.',
        );

        expect(
            screen.queryByText('Office Rent'),
        ).not.toBeInTheDocument();

        await switchLanguage('en');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to view expenses.',
        );
    });
});

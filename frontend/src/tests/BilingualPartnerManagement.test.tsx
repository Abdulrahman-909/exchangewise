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

import PartnersPage from '../features/partners/PartnersPage';

import PartnerManagement from '../features/partners/components/PartnerManagement';

import { changeAppLanguage } from '../i18n';

import type {
    Partner,
    PartnerFilters,
} from '../types/partners';


const mocks = vi.hoisted(() => ({
    useAuth: vi.fn(),
    usePartnerPermissions: vi.fn(),
    usePartners: vi.fn(),
    usePartner: vi.fn(),
    createPartner: vi.fn(),
    updatePartner: vi.fn(),
    onSelect: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.useAuth,
}));


vi.mock('../hooks/usePartners', () => ({
    usePartnerPermissions: mocks.usePartnerPermissions,
    usePartners: mocks.usePartners,
    usePartner: mocks.usePartner,

    useCreatePartner: () => ({
        mutateAsync: mocks.createPartner,
        isPending: false,
    }),

    useUpdatePartner: () => ({
        mutateAsync: mocks.updatePartner,
        isPending: false,
    }),
}));


vi.mock(
    '../features/partners/components/PartnerAccountManagement',
    () => ({
        default: ({ partner }: { partner: Partner }) => (
            <div data-testid="selected-partner-account">
                {partner.id} - {partner.name}
            </div>
        ),
    }),
);


const partner: Partner = {
    id: 10,
    code: 'KBL-01',
    name: 'Kabul Exchange',
    province: 'Kabul',
    city: 'Kabul',
    contact_person: 'Ahmad',
    phone: '0700123456',
    address: 'Kabul address',
    notes: 'Existing partner notes',
    is_active: true,
    created_by_id: 1,
    created_by: 'admin',
    created_at: '2026-12-25T10:00:00Z',
    updated_at: '2026-12-25T10:00:00Z',
};


const inactivePartner: Partner = {
    ...partner,
    id: 11,
    code: 'OLD-01',
    name: 'Old Exchange',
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
        <PartnerManagement
            darkMode={false}
            selectedId={0}
            onSelect={mocks.onSelect}
        />,
    );
}


function renderPartnersPage() {

    return render(
        <MemoryRouter>
            <Routes>
                <Route
                    element={
                        <Outlet
                            context={{
                                darkMode: false,
                                pageTitle: 'Partners',
                            }}
                        />
                    }
                >
                    <Route
                        path="/"
                        element={<PartnersPage />}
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

    mocks.usePartnerPermissions.mockReturnValue({
        canView: true,
        canManage: true,
    });

    mocks.usePartners.mockImplementation(
        (filters: PartnerFilters) => {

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
                        partner,
                        inactivePartner,
                    ],
                },
                isPending: false,
                isError: false,
                isSuccess: true,
            };
        },
    );

    mocks.usePartner.mockImplementation(
        (id: number) => ({
            data:
                id === partner.id
                    ? partner
                    : undefined,

            isPending: false,
            isError: false,
        }),
    );

    mocks.createPartner.mockResolvedValue({
        ...partner,
        id: 21,
        code: 'NEW-01',
        name: 'New Exchange',
    });

    mocks.updatePartner.mockResolvedValue({
        ...partner,
        name: 'Updated Kabul Exchange',
    });
});


afterEach(async () => {

    cleanup();

    await switchLanguage('fa');

});


describe('Bilingual Partner Management', () => {


    it('preserves registration data and submits unchanged partner information in Dari', async () => {

        const user = userEvent.setup();

        renderManagement();

        await user.click(
            screen.getByRole('button', {
                name: '+ New Partner',
            }),
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Partner Code',
            }),
            'new-01',
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Partner Name',
            }),
            'New Exchange',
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
                name: 'صراف همکار جدید',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('textbox', {
                name: 'کد صراف همکار',
            }),
        ).toHaveValue('new-01');

        expect(
            screen.getByRole('textbox', {
                name: 'نام صراف همکار',
            }),
        ).toHaveValue('New Exchange');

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
                name: 'ذخیره معلومات صراف همکار',
            }),
        );

        await waitFor(() => {

            expect(
                mocks.createPartner,
            ).toHaveBeenCalledExactlyOnceWith({
                code: 'NEW-01',
                name: 'New Exchange',
                province: 'Kabul',
                city: '',
                contact_person: '',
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
            'صراف همکار با موفقیت ثبت شد.',
        );

        await switchLanguage('en');

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Partner created successfully.',
        );

        expect(
            mocks.updatePartner,
        ).not.toHaveBeenCalled();
    });


    it('preserves edit mode and protects the existing partner code', async () => {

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
                name: 'Partner Code',
            }),
        ).toBeDisabled();

        await user.clear(
            screen.getByRole('textbox', {
                name: 'Partner Name',
            }),
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Partner Name',
            }),
            'Updated Kabul Exchange',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'ویرایش صراف همکار',
            }),
        ).toBeInTheDocument();

        const code = screen.getByRole('textbox', {
            name: 'کد صراف همکار',
        });

        expect(code).toBeDisabled();
        expect(code).toHaveValue('KBL-01');

        expect(
            screen.getByRole('textbox', {
                name: 'نام صراف همکار',
            }),
        ).toHaveValue('Updated Kabul Exchange');

        expect(
            screen.getByRole('textbox', {
                name: 'شماره تماس',
            }),
        ).toHaveValue('0700123456');

        await user.click(
            screen.getByRole('button', {
                name: 'ذخیره معلومات صراف همکار',
            }),
        );

        await waitFor(() => {

            expect(
                mocks.updatePartner,
            ).toHaveBeenCalledExactlyOnceWith({
                id: 10,
                data: {
                    name: 'Updated Kabul Exchange',
                    province: 'Kabul',
                    city: 'Kabul',
                    contact_person: 'Ahmad',
                    phone: '0700123456',
                    address: 'Kabul address',
                    notes: 'Existing partner notes',
                },
            });

        });

        expect(
            await screen.findByRole('status'),
        ).toHaveTextContent(
            'معلومات صراف همکار با موفقیت به‌روز شد.',
        );

        await switchLanguage('en');

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Partner updated successfully.',
        );

        expect(
            mocks.createPartner,
        ).not.toHaveBeenCalled();
    });


    it('preserves search pagination and partner status in both languages', async () => {

        const user = userEvent.setup();

        renderManagement();

        await user.type(
            screen.getByRole('textbox', {
                name: 'Search by code, name or province...',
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
                name: 'جستجو بر اساس کد، نام یا ولایت...',
            }),
        ).toHaveValue('Kabul');

        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();

        expect(
            mocks.usePartners,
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
            activeRow.getByText('Kabul Exchange'),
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
            mocks.usePartners,
        ).toHaveBeenLastCalledWith({
            search: 'Kabul',
            page: 1,
            page_size: 25,
        });
    });


    it('preserves form information and backend errors after an unsuccessful save', async () => {

        const user = userEvent.setup();

        mocks.createPartner.mockRejectedValue(
            new Error('Partner code is already registered.'),
        );

        renderManagement();

        await user.click(
            screen.getByRole('button', {
                name: '+ New Partner',
            }),
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Partner Code',
            }),
            'KBL-01',
        );

        await user.type(
            screen.getByRole('textbox', {
                name: 'Partner Name',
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
                name: 'Save Partner',
            }),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Partner code is already registered.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Partner code is already registered.',
        );

        expect(
            screen.getByRole('textbox', {
                name: 'کد صراف همکار',
            }),
        ).toHaveValue('KBL-01');

        expect(
            screen.getByRole('textbox', {
                name: 'نام صراف همکار',
            }),
        ).toHaveValue('Duplicate Code Test');

        expect(
            mocks.createPartner,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.onSelect,
        ).not.toHaveBeenCalled();

        expect(
            screen.queryByRole('status'),
        ).not.toBeInTheDocument();
    });


    it('preserves read-only partner management permissions', async () => {

        const user = userEvent.setup();

        mocks.usePartnerPermissions.mockReturnValue({
            canView: true,
            canManage: false,
        });

        renderManagement();

        expect(
            screen.queryByRole('button', {
                name: '+ New Partner',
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
                name: '+ صراف همکار جدید',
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
            mocks.createPartner,
        ).not.toHaveBeenCalled();

        expect(
            mocks.updatePartner,
        ).not.toHaveBeenCalled();
    });


    it('preserves the selected partner when switching the entire page language', async () => {

        const user = userEvent.setup();

        renderPartnersPage();

        expect(
            screen.getByRole('heading', {
                name: 'Partner Management',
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
            screen.getByTestId('selected-partner-account'),
        ).toHaveTextContent('10 - Kabul Exchange');

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'مدیریت صرافان همکار',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByTestId('selected-partner-account'),
        ).toHaveTextContent('10 - Kabul Exchange');

        expect(
            mocks.usePartner,
        ).toHaveBeenLastCalledWith(10);

        await switchLanguage('en');

        expect(
            screen.getByTestId('selected-partner-account'),
        ).toHaveTextContent('10 - Kabul Exchange');
    });


    it('prevents unauthorized access to the Partner Management page in both languages', async () => {

        mocks.usePartnerPermissions.mockReturnValue({
            canView: false,
            canManage: false,
        });

        renderPartnersPage();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to view partners.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'شما اجازه مشاهده صرافان همکار را ندارید.',
        );

        expect(
            screen.queryByText('Kabul Exchange'),
        ).not.toBeInTheDocument();

        expect(
            mocks.usePartners,
        ).not.toHaveBeenCalled();

        expect(
            mocks.usePartner,
        ).not.toHaveBeenCalled();
    });

});

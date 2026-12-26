import { formatKabulDateTime } from '../lib/localization';

import { changeAppLanguage } from '../i18n';

import {
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    act,
    fireEvent,
    render,
    screen,
    waitFor,
} from '@testing-library/react';

import {
    QueryClient,
    QueryClientProvider,
} from '@tanstack/react-query';

import UsersPage from '../features/users/UsersPage';

import UserForm from '../features/users/components/UserForm';

import UserAccessActions from '../features/users/components/UserAccessActions';

import { usersService } from '../services/users';

import type { ManagedUser } from '../types/users';


const mocks = vi.hoisted(() => ({
    auth: vi.fn(),
    outlet: vi.fn(),
    refreshUser: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.auth,
}));


vi.mock('react-router-dom', () => ({
    useOutletContext: mocks.outlet,
}));


vi.mock('../services/users', () => ({
    usersService: {
        list: vi.fn(),
        detail: vi.fn(),
        create: vi.fn(),
        updateProfile: vi.fn(),
        changeRole: vi.fn(),
        setActive: vi.fn(),
        resetPassword: vi.fn(),
        changeOwnPassword: vi.fn(),
    },
}));


const owner: ManagedUser = {
    id: 1,
    username: 'owner-test',
    first_name: 'System',
    last_name: 'Owner',
    full_name: 'System Owner',
    email: '',
    phone_number: '',
    role: 'owner',
    is_active: true,
    is_protected: false,
    last_login: null,
    created_at: '2026-12-24T08:00:00Z',
    updated_at: '2026-12-24T08:00:00Z',
};


const cashier: ManagedUser = {
    ...owner,
    id: 2,
    username: 'cashier-test',
    first_name: 'Test',
    last_name: 'Cashier',
    full_name: 'Test Cashier',
    role: 'cashier',
};


const password = 'TestPassword!2026';


function button(name: string) {

    return screen.getByRole('button', {
        name,
    });
}


function fill(label: string, value: string) {

    fireEvent.change(
        screen.getByLabelText(label),
        {
            target: { value },
        },
    );
}


function renderPage() {

    const queryClient = new QueryClient({
        defaultOptions: {
            queries: {
                retry: false,
            },
        },
    });

    return render(
        <QueryClientProvider client={queryClient}>
            <UsersPage />
        </QueryClientProvider>,
    );
}


function renderForm(user?: ManagedUser) {

    const onSaved = vi.fn();

    const onCancel = vi.fn();

    render(
        <UserForm
            darkMode={false}
            user={user}
            onSaved={onSaved}
            onCancel={onCancel}
        />,
    );

    return {
        onSaved,
        onCancel,
    };
}


function fillRegistration(
    confirmation = password,
) {

    fill('Username', 'new-cashier');

    fill('First name', ' Test ');

    fill('Last name', 'Cashier');

    fill('Role', 'cashier');

    fill('Initial password', password);

    fill('Confirm password', confirmation);
}


function renderActions(
    user: ManagedUser = cashier,
    actorId = owner.id,
) {

    const onChanged = vi.fn();

    const onBusyChange = vi.fn();

    render(
        <UserAccessActions
            user={user}
            actorId={actorId}
            darkMode={false}
            onChanged={onChanged}
            onBusyChange={onBusyChange}
        />,
    );

    return {
        onChanged,
        onBusyChange,
    };
}


function confirmOperation() {

    fireEvent.click(
        screen.getByRole('checkbox'),
    );

    fireEvent.click(
        button('Confirm operation'),
    );
}


beforeEach(async () => {

    await changeAppLanguage('en');

    vi.resetAllMocks();

    mocks.auth.mockReturnValue({
        user: owner,
        refreshUser: mocks.refreshUser,
    });

    mocks.refreshUser.mockResolvedValue(undefined);

    mocks.outlet.mockReturnValue({
        darkMode: false,
        pageTitle: 'Users',
    });

    vi.mocked(usersService.list).mockResolvedValue({
        count: 2,
        next: null,
        previous: null,
        results: [owner, cashier],
    });

    vi.mocked(usersService.detail).mockResolvedValue(
        cashier,
    );

    vi.mocked(usersService.create).mockResolvedValue(
        cashier,
    );

    vi.mocked(usersService.updateProfile).mockResolvedValue(
        cashier,
    );

    vi.mocked(usersService.changeRole).mockResolvedValue({
        ...cashier,
        role: 'accountant',
    });

    vi.mocked(usersService.setActive).mockResolvedValue({
        ...cashier,
        is_active: false,
    });

    vi.mocked(usersService.resetPassword).mockResolvedValue({
        message: 'Password reset successfully.',
    });
});


describe('User Management directory', () => {

    it('blocks unauthenticated users', () => {

        mocks.auth.mockReturnValue({
            user: null,
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to manage users.',
        );

        expect(usersService.list).not.toHaveBeenCalled();
    });


    it.each([
        'manager',
        'accountant',
        'cashier',
        'viewer',
    ])('blocks the %s role', role => {

        mocks.auth.mockReturnValue({
            user: {
                ...owner,
                role,
            },
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toBeInTheDocument();

        expect(usersService.list).not.toHaveBeenCalled();
    });


    it('blocks inactive owners', () => {

        mocks.auth.mockReturnValue({
            user: {
                ...owner,
                is_active: false,
            },
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toBeInTheDocument();

        expect(usersService.list).not.toHaveBeenCalled();
    });


    it('displays the user directory for an active owner', async () => {

        renderPage();

        await screen.findByText('Total matching users: 2');

        expect(
            screen.getByText('cashier-test'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('(You)'),
        ).toBeInTheDocument();

        expect(usersService.list).toHaveBeenCalledWith(
            {
                page: 1,
                page_size: 25,
            },
            expect.any(AbortSignal),
        );

        expect(usersService.detail).not.toHaveBeenCalled();
    });


    it('applies filters only after submission', async () => {

        renderPage();

        await screen.findByText('Total matching users: 2');

        const initialCalls =
            vi.mocked(usersService.list).mock.calls.length;

        fill('Search users', ' cashier ');

        fill('Role', 'cashier');

        fill('Account status', 'true');

        expect(usersService.list).toHaveBeenCalledTimes(
            initialCalls,
        );

        fireEvent.click(button('Apply Filters'));

        await waitFor(() => {

            expect(usersService.list).toHaveBeenLastCalledWith(
                {
                    search: 'cashier',
                    role: 'cashier',
                    is_active: 'true',
                    page: 1,
                    page_size: 25,
                },
                expect.any(AbortSignal),
            );
        });
    });


    it('preserves filters when navigating to the next page', async () => {

        vi.mocked(usersService.list).mockResolvedValue({
            count: 30,
            next: 'next-page',
            previous: null,
            results: [cashier],
        });

        renderPage();

        await screen.findByText('Total matching users: 30');

        fill('Role', 'cashier');

        fireEvent.click(button('Apply Filters'));

        await waitFor(() => {

            expect(usersService.list).toHaveBeenLastCalledWith(
                expect.objectContaining({
                    role: 'cashier',
                    page: 1,
                }),
                expect.any(AbortSignal),
            );
        });

        await waitFor(() => {

            expect(button('Next')).toBeEnabled();
        });

        fireEvent.click(button('Next'));

        await waitFor(() => {

            expect(usersService.list).toHaveBeenLastCalledWith(
                expect.objectContaining({
                    role: 'cashier',
                    page: 2,
                    page_size: 25,
                }),
                expect.any(AbortSignal),
            );
        });
    });


    it('opens the selected user details', async () => {

        renderPage();

        fireEvent.click(
            await screen.findByRole('button', {
                name: 'View cashier-test',
            }),
        );

        await screen.findByRole('heading', {
            name: 'User details',
        });

        expect(usersService.detail).toHaveBeenCalledWith(
            cashier.id,
            expect.any(AbortSignal),
        );

        expect(button('Edit profile')).toBeInTheDocument();

        expect(button('Change role')).toBeInTheDocument();
    });


    it('hides administrative controls for the current user', async () => {

        vi.mocked(usersService.detail).mockResolvedValue(
            owner,
        );

        renderPage();

        fireEvent.click(
            await screen.findByRole('button', {
                name: 'View owner-test',
            }),
        );

        await screen.findByText(
            'User details — Your account',
        );

        expect(
            screen.queryByRole('button', {
                name: 'Change role',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Reset password',
            }),
        ).not.toBeInTheDocument();

        expect(button('Edit profile')).toBeInTheDocument();
    });


    it('protects Django administrative accounts', async () => {

        vi.mocked(usersService.detail).mockResolvedValue({
            ...cashier,
            is_protected: true,
        });

        renderPage();

        fireEvent.click(
            await screen.findByRole('button', {
                name: 'View cashier-test',
            }),
        );

        await screen.findByText(
            /This Django administrative account is protected/,
        );

        expect(
            screen.queryByRole('button', {
                name: 'Edit profile',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Reset password',
            }),
        ).not.toBeInTheDocument();
    });


    it('displays an empty result', async () => {

        vi.mocked(usersService.list).mockResolvedValue({
            count: 0,
            next: null,
            previous: null,
            results: [],
        });

        renderPage();

        expect(
            await screen.findByText('No users found.'),
        ).toBeInTheDocument();
    });


    it('displays request errors and allows retry', async () => {

        vi.mocked(usersService.list).mockRejectedValueOnce(
            new Error('Unable to load users.'),
        );

        renderPage();

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Unable to load users.',
        );

        fireEvent.click(button('Retry'));

        expect(
            await screen.findByText('Total matching users: 2'),
        ).toBeInTheDocument();
    });
});


describe('User registration and editing', () => {

    it('defaults to the viewer role', () => {

        renderForm();

        expect(
            screen.getByLabelText('Role'),
        ).toHaveValue('viewer');
    });


    it('rejects mismatched registration passwords', () => {

        renderForm();

        fillRegistration('DifferentPassword!2026');

        fireEvent.click(button('Register user'));

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Passwords do not match.',
        );

        expect(usersService.create).not.toHaveBeenCalled();
    });


    it('registers a user with normalized profile fields', async () => {

        const { onSaved } = renderForm();

        fillRegistration();

        fireEvent.click(button('Register user'));

        await waitFor(() => {

            expect(usersService.create).toHaveBeenCalledWith({
                username: 'new-cashier',
                role: 'cashier',
                password,
                first_name: 'Test',
                last_name: 'Cashier',
                email: '',
                phone_number: '',
            });

            expect(onSaved).toHaveBeenCalledWith(cashier);
        });

        expect(
            screen.getByLabelText('Initial password'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('Confirm password'),
        ).toHaveValue('');
    });


    it('clears credentials and displays registration errors', async () => {

        vi.mocked(usersService.create).mockRejectedValueOnce(
            new Error('Username already exists.'),
        );

        const { onSaved } = renderForm();

        fillRegistration();

        fireEvent.click(button('Register user'));

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Username already exists.',
        );

        expect(
            screen.getByLabelText('Initial password'),
        ).toHaveValue('');

        expect(onSaved).not.toHaveBeenCalled();

        expect(usersService.create).toHaveBeenCalledTimes(1);
    });


    it('prevents duplicate registration while saving', async () => {

        let finish!: (user: ManagedUser) => void;

        vi.mocked(usersService.create).mockReturnValueOnce(
            new Promise(resolve => {
                finish = resolve;
            }),
        );

        const { onSaved } = renderForm();

        fillRegistration();

        const form = button('Register user').closest('form')!;

        fireEvent.submit(form);

        fireEvent.submit(form);

        expect(usersService.create).toHaveBeenCalledTimes(1);

        expect(button('Cancel')).toBeDisabled();

        await act(async () => {
            finish(cashier);
        });

        expect(onSaved).toHaveBeenCalledTimes(1);
    });


    it('updates profile fields without changing username or role', async () => {

        const { onSaved } = renderForm(cashier);

        expect(
            screen.queryByLabelText('Username'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByLabelText('Role'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByLabelText('Initial password'),
        ).not.toBeInTheDocument();

        fill('First name', 'Updated');

        fireEvent.click(button('Save profile'));

        await waitFor(() => {

            expect(usersService.updateProfile).toHaveBeenCalledWith(
                cashier.id,
                {
                    first_name: 'Updated',
                    last_name: 'Cashier',
                    email: '',
                    phone_number: '',
                },
            );

            expect(onSaved).toHaveBeenCalledWith(cashier);
        });

        expect(usersService.create).not.toHaveBeenCalled();
    });


    it('prevents editing protected users', () => {

        renderForm({
            ...cashier,
            is_protected: true,
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'This administrative account is protected.',
        );

        expect(
            screen.queryByRole('button', {
                name: 'Save profile',
            }),
        ).not.toBeInTheDocument();
    });


    it('allows cancellation without modifying users', () => {

        const { onCancel } = renderForm();

        fireEvent.click(button('Cancel'));

        expect(onCancel).toHaveBeenCalledTimes(1);

        expect(usersService.create).not.toHaveBeenCalled();
    });
});


describe('Administrative account access controls', () => {

    it('hides controls for the current account', () => {

        renderActions(owner);

        expect(
            screen.queryByRole('button', {
                name: 'Change role',
            }),
        ).not.toBeInTheDocument();
    });


    it('hides controls for protected accounts', () => {

        renderActions({
            ...cashier,
            is_protected: true,
        });

        expect(
            screen.queryByRole('button', {
                name: 'Reset password',
            }),
        ).not.toBeInTheDocument();
    });


    it('requires a different role and explicit confirmation', () => {

        renderActions();

        fireEvent.click(button('Change role'));

        expect(
            button('Confirm operation'),
        ).toBeDisabled();

        fireEvent.click(screen.getByRole('checkbox'));

        expect(
            button('Confirm operation'),
        ).toBeDisabled();

        fill('New role', 'accountant');

        expect(
            screen.getByRole('checkbox'),
        ).not.toBeChecked();

        expect(
            button('Confirm operation'),
        ).toBeDisabled();

        expect(usersService.changeRole).not.toHaveBeenCalled();
    });


    it('changes a role and reports session invalidation', async () => {

        const { onChanged } = renderActions();

        fireEvent.click(button('Change role'));

        fill('New role', 'accountant');

        confirmOperation();

        await waitFor(() => {

            expect(usersService.changeRole).toHaveBeenCalledWith(
                cashier.id,
                'accountant',
            );

            expect(onChanged).toHaveBeenCalledWith(
                'Role changed to Accountant. The user must log in again.',
            );
        });
    });


    it('warns before granting owner privileges', () => {

        renderActions();

        fireEvent.click(button('Change role'));

        fill('New role', 'owner');

        expect(
            screen.getByText(
                'The owner role grants full application administration access.',
            ),
        ).toBeInTheDocument();

        expect(usersService.changeRole).not.toHaveBeenCalled();
    });


    it('deactivates an active user after confirmation', async () => {

        const { onChanged } = renderActions();

        fireEvent.click(button('Deactivate account'));

        confirmOperation();

        await waitFor(() => {

            expect(usersService.setActive).toHaveBeenCalledWith(
                cashier.id,
                false,
            );

            expect(onChanged).toHaveBeenCalledWith(
                'Account deactivated successfully.',
            );
        });
    });


    it('reactivates an inactive user after confirmation', async () => {

        const { onChanged } = renderActions({
            ...cashier,
            is_active: false,
        });

        fireEvent.click(button('Activate account'));

        confirmOperation();

        await waitFor(() => {

            expect(usersService.setActive).toHaveBeenCalledWith(
                cashier.id,
                true,
            );

            expect(onChanged).toHaveBeenCalledWith(
                'Account activated successfully.',
            );
        });
    });


    it('rejects mismatched reset passwords', () => {

        renderActions();

        fireEvent.click(button('Reset password'));

        fill('New password', password);

        fill('Confirm new password', 'DifferentPassword!2026');

        confirmOperation();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Passwords do not match.',
        );

        expect(usersService.resetPassword).not.toHaveBeenCalled();
    });


    it('resets a password after confirmation', async () => {

        const { onChanged, onBusyChange } = renderActions();

        fireEvent.click(button('Reset password'));

        fill('New password', password);

        fill('Confirm new password', password);

        confirmOperation();

        await waitFor(() => {

            expect(usersService.resetPassword).toHaveBeenCalledWith(
                cashier.id,
                {
                    new_password: password,
                },
            );

            expect(onChanged).toHaveBeenCalledWith(
                'Password reset successfully. The user must log in again.',
            );

            expect(onBusyChange).toHaveBeenLastCalledWith(false);
        });

        expect(onBusyChange).toHaveBeenCalledWith(true);

        expect(
            screen.queryByLabelText('New password'),
        ).not.toBeInTheDocument();
    });


    it('clears reset credentials after an API failure', async () => {

        vi.mocked(usersService.resetPassword).mockRejectedValueOnce(
            new Error('Password rejected.'),
        );

        const { onChanged } = renderActions();

        fireEvent.click(button('Reset password'));

        fill('New password', password);

        fill('Confirm new password', password);

        confirmOperation();

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent('Password rejected.');

        expect(
            screen.getByLabelText('New password'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('Confirm new password'),
        ).toHaveValue('');

        expect(onChanged).not.toHaveBeenCalled();

        expect(usersService.resetPassword).toHaveBeenCalledTimes(1);
    });


    it('prevents duplicate administrative submissions', async () => {

        let finish!: (user: ManagedUser) => void;

        vi.mocked(usersService.setActive).mockReturnValueOnce(
            new Promise(resolve => {
                finish = resolve;
            }),
        );

        const { onChanged } = renderActions();

        fireEvent.click(button('Deactivate account'));

        fireEvent.click(screen.getByRole('checkbox'));

        const form =
            button('Confirm operation').closest('form')!;

        fireEvent.submit(form);

        fireEvent.submit(form);

        expect(usersService.setActive).toHaveBeenCalledTimes(1);

        expect(button('Cancel')).toBeDisabled();

        await act(async () => {
            finish({
                ...cashier,
                is_active: false,
            });
        });

        expect(onChanged).toHaveBeenCalledTimes(1);
    });
});

describe('Bilingual user directory', () => {

    it('preserves draft search filters and submits unchanged API values in Dari', async () => {

        renderPage();

        await screen.findByText('Total matching users: 2');

        const initialCalls =
            vi.mocked(usersService.list).mock.calls.length;

        fill('Search users', ' cashier ');

        fill('Role', 'cashier');

        fill('Account status', 'true');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('heading', {
                name: 'مدیریت کاربران',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('heading', {
                name: 'مدیریت کاربران',
            }).closest('[dir]'),
        ).toHaveAttribute('dir', 'rtl');

        expect(
            screen.getByLabelText('جستجوی کاربران'),
        ).toHaveValue(' cashier ');

        expect(
            screen.getByLabelText('نقش'),
        ).toHaveValue('cashier');

        expect(
            screen.getByLabelText('وضعیت حساب'),
        ).toHaveValue('true');

        expect(usersService.list)
            .toHaveBeenCalledTimes(initialCalls);

        expect(
            screen.getByText('cashier-test'),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('cell', {
                name: 'صندوق‌دار',
            }),
        ).toBeInTheDocument();

        fireEvent.click(
            button('تطبیق فیلترها'),
        );

        await waitFor(() => {

            expect(usersService.list)
                .toHaveBeenLastCalledWith(
                    {
                        search: 'cashier',
                        role: 'cashier',
                        is_active: 'true',
                        page: 1,
                        page_size: 25,
                    },
                    expect.any(AbortSignal),
                );
        });

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByLabelText('Search users'),
        ).toHaveValue(' cashier ');

        expect(
            screen.getByLabelText('Role'),
        ).toHaveValue('cashier');

        expect(
            screen.getByRole('heading', {
                name: 'User Management',
            }).closest('[dir]'),
        ).toHaveAttribute('dir', 'ltr');
    });


    it('preserves applied filters and pagination during language switching', async () => {

        vi.mocked(usersService.list).mockResolvedValue({
            count: 30,
            next: 'next-page',
            previous: null,
            results: [cashier],
        });

        renderPage();

        await screen.findByText('Total matching users: 30');

        fill('Role', 'cashier');

        fireEvent.click(button('Apply Filters'));

        await waitFor(() => {

            expect(usersService.list)
                .toHaveBeenLastCalledWith(
                    expect.objectContaining({
                        role: 'cashier',
                        page: 1,
                    }),
                    expect.any(AbortSignal),
                );
        });

        await waitFor(() => {
            expect(button('Next')).toBeEnabled();
        });

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByLabelText('نقش'),
        ).toHaveValue('cashier');

        fireEvent.click(button('بعدی'));

        await waitFor(() => {

            expect(usersService.list)
                .toHaveBeenLastCalledWith(
                    expect.objectContaining({
                        role: 'cashier',
                        page: 2,
                        page_size: 25,
                    }),
                    expect.any(AbortSignal),
                );
        });

        expect(
            await screen.findByText('صفحه 2'),
        ).toBeInTheDocument();

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByText('Page 2'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Role'),
        ).toHaveValue('cashier');
    });


    it('localizes selected user details and Kabul timestamps without changing user identity', async () => {

        const selected = {
            ...cashier,
            email: 'cashier@example.com',
            phone_number: '0700123456',
        };

        vi.mocked(usersService.detail)
            .mockResolvedValue(selected);

        renderPage();

        fireEvent.click(
            await screen.findByRole('button', {
                name: 'View cashier-test',
            }),
        );

        await screen.findByRole('heading', {
            name: 'User details',
        });

        const detailCalls =
            vi.mocked(usersService.detail).mock.calls.length;

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('heading', {
                name: 'جزئیات کاربر',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText('cashier-test'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Test Cashier'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('cashier@example.com'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('0700123456'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('صندوق‌دار'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('هرگز'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText(
                formatKabulDateTime(selected.created_at),
            ).length,
        ).toBeGreaterThan(0);

        expect(usersService.detail)
            .toHaveBeenCalledTimes(detailCalls);

        expect(usersService.detail)
            .toHaveBeenLastCalledWith(
                cashier.id,
                expect.any(AbortSignal),
            );

        expect(
            button('ویرایش مشخصات'),
        ).toBeInTheDocument();
    });


    it('preserves current-account restrictions in both languages', async () => {

        vi.mocked(usersService.detail)
            .mockResolvedValue(owner);

        renderPage();

        fireEvent.click(
            await screen.findByRole('button', {
                name: 'View owner-test',
            }),
        );

        await screen.findByRole('heading', {
            name: 'User details — Your account',
        });

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('heading', {
                name: 'جزئیات کاربر — حساب شما',
            }),
        ).toBeInTheDocument();

        expect(
            button('ویرایش مشخصات'),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: /^(Change role|تغییر نقش)$/,
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: /^(Reset password|بازنشانی رمز عبور)$/,
            }),
        ).not.toBeInTheDocument();

        expect(usersService.changeRole)
            .not.toHaveBeenCalled();

        expect(usersService.setActive)
            .not.toHaveBeenCalled();

        expect(usersService.resetPassword)
            .not.toHaveBeenCalled();
    });


    it('localizes protected-account warnings without enabling administrative controls', async () => {

        vi.mocked(usersService.detail)
            .mockResolvedValue({
                ...cashier,
                is_protected: true,
            });

        renderPage();

        fireEvent.click(
            await screen.findByRole('button', {
                name: 'View cashier-test',
            }),
        );

        await screen.findByText(
            /This Django administrative account is protected/,
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText(
                /این حساب مدیریتی Django محافظت شده است/,
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'ویرایش مشخصات',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: /^(Change role|تغییر نقش)$/,
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: /^(Reset password|بازنشانی رمز عبور)$/,
            }),
        ).not.toBeInTheDocument();

        expect(usersService.updateProfile)
            .not.toHaveBeenCalled();

        expect(usersService.resetPassword)
            .not.toHaveBeenCalled();
    });


    it('preserves user directory permission restrictions in both languages', async () => {

        mocks.auth.mockReturnValue({
            user: cashier,
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to manage users.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'شما صلاحیت مدیریت کاربران را ندارید.',
        );

        expect(
            screen.queryByRole('button', {
                name: '+ کاربر جدید',
            }),
        ).not.toBeInTheDocument();

        expect(usersService.list)
            .not.toHaveBeenCalled();

        expect(usersService.detail)
            .not.toHaveBeenCalled();
    });


    it('translates known directory errors and preserves retry and empty-result behavior', async () => {

        vi.mocked(usersService.list)
            .mockRejectedValueOnce(
                new Error(
                    'Authentication or permission denied.',
                ),
            )
            .mockResolvedValueOnce({
                count: 0,
                next: null,
                previous: null,
                results: [],
            });

        renderPage();

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Authentication or permission denied.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'احراز هویت یا صلاحیت دسترسی رد شد.',
        );

        fireEvent.click(
            button('تلاش مجدد'),
        );

        expect(
            await screen.findByText('هیچ کاربر یافت نشد.'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('تعداد مجموعی کاربران: 0'),
        ).toBeInTheDocument();

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByText('No users found.'),
        ).toBeInTheDocument();
    });

});

describe('Bilingual user registration and editing', () => {

    it('preserves registration fields and submits original account data in Dari', async () => {

        const { onSaved } = renderForm();

        fillRegistration();

        fill('Email', 'cashier@example.com');

        fill('Phone number', '0700123456');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('heading', {
                name: 'ثبت کاربر جدید',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('نام کاربری'),
        ).toHaveValue('new-cashier');

        expect(
            screen.getByLabelText('نام'),
        ).toHaveValue(' Test ');

        expect(
            screen.getByLabelText('تخلص'),
        ).toHaveValue('Cashier');

        expect(
            screen.getByLabelText('نقش'),
        ).toHaveValue('cashier');

        expect(
            screen.getByLabelText('ایمیل'),
        ).toHaveValue('cashier@example.com');

        expect(
            screen.getByLabelText('شماره تماس'),
        ).toHaveValue('0700123456');

        expect(
            screen.getByLabelText('رمز عبور ابتدایی'),
        ).toHaveValue(password);

        expect(
            screen.getByLabelText('تأیید رمز عبور'),
        ).toHaveValue(password);

        expect(
            button('ثبت کاربر').closest('form'),
        ).toHaveAttribute('dir', 'rtl');

        expect(usersService.create)
            .not.toHaveBeenCalled();

        fireEvent.click(button('ثبت کاربر'));

        await waitFor(() => {

            expect(usersService.create)
                .toHaveBeenCalledWith({
                    username: 'new-cashier',
                    role: 'cashier',
                    password,
                    first_name: 'Test',
                    last_name: 'Cashier',
                    email: 'cashier@example.com',
                    phone_number: '0700123456',
                });

            expect(onSaved).toHaveBeenCalledWith(cashier);
        });

        expect(
            screen.getByLabelText('رمز عبور ابتدایی'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('تأیید رمز عبور'),
        ).toHaveValue('');

        expect(usersService.create)
            .toHaveBeenCalledTimes(1);
    });


    it('preserves profile editing and immutable username restrictions', async () => {

        const { onSaved } = renderForm(cashier);

        fill('First name', 'Updated');

        fill('Last name', 'Cashier');

        fill('Email', 'updated@example.com');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('heading', {
                name: 'ویرایش مشخصات کاربر',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'نام کاربری: cashier-test. نام کاربری قابل تغییر نیست.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('نام'),
        ).toHaveValue('Updated');

        expect(
            screen.getByLabelText('ایمیل'),
        ).toHaveValue('updated@example.com');

        expect(
            screen.queryByLabelText('نام کاربری'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByLabelText('نقش'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByLabelText('رمز عبور ابتدایی'),
        ).not.toBeInTheDocument();

        fireEvent.click(button('ذخیره مشخصات'));

        await waitFor(() => {

            expect(usersService.updateProfile)
                .toHaveBeenCalledWith(
                    cashier.id,
                    {
                        first_name: 'Updated',
                        last_name: 'Cashier',
                        email: 'updated@example.com',
                        phone_number: '',
                    },
                );

            expect(onSaved).toHaveBeenCalledWith(cashier);
        });

        expect(usersService.create)
            .not.toHaveBeenCalled();

        expect(usersService.changeRole)
            .not.toHaveBeenCalled();
    });


    it('translates existing password validation errors without losing form data', async () => {

        renderForm();

        fillRegistration('DifferentPassword!2026');

        fireEvent.click(button('Register user'));

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Passwords do not match.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'رمزهای عبور مطابقت ندارند.',
        );

        expect(
            screen.getByLabelText('نام کاربری'),
        ).toHaveValue('new-cashier');

        expect(
            screen.getByLabelText('رمز عبور ابتدایی'),
        ).toHaveValue(password);

        expect(
            screen.getByLabelText('تأیید رمز عبور'),
        ).toHaveValue('DifferentPassword!2026');

        expect(usersService.create)
            .not.toHaveBeenCalled();

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Passwords do not match.',
        );
    });


    it('preserves backend errors and clears registration credentials after failure', async () => {

        vi.mocked(usersService.create)
            .mockRejectedValueOnce(
                new Error('Username already exists.'),
            );

        const { onSaved } = renderForm();

        fillRegistration();

        fireEvent.click(button('Register user'));

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Username already exists.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Username already exists.',
        );

        expect(
            screen.getByLabelText('نام کاربری'),
        ).toHaveValue('new-cashier');

        expect(
            screen.getByLabelText('نقش'),
        ).toHaveValue('cashier');

        expect(
            screen.getByLabelText('رمز عبور ابتدایی'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('تأیید رمز عبور'),
        ).toHaveValue('');

        expect(onSaved).not.toHaveBeenCalled();

        expect(usersService.create)
            .toHaveBeenCalledTimes(1);
    });


    it('preserves protected-account restrictions in both languages', async () => {

        renderForm({
            ...cashier,
            is_protected: true,
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'This administrative account is protected.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'این حساب مدیریتی محافظت شده است.',
        );

        expect(
            screen.queryByRole('button', {
                name: 'ذخیره مشخصات',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('textbox'),
        ).not.toBeInTheDocument();

        expect(usersService.updateProfile)
            .not.toHaveBeenCalled();

        expect(usersService.create)
            .not.toHaveBeenCalled();
    });


    it('preserves pending request protection during language switching', async () => {

        let finish!: (user: ManagedUser) => void;

        vi.mocked(usersService.create)
            .mockReturnValueOnce(
                new Promise(resolve => {
                    finish = resolve;
                }),
            );

        const { onSaved, onCancel } = renderForm();

        fillRegistration();

        const form =
            button('Register user').closest('form')!;

        fireEvent.submit(form);

        expect(usersService.create)
            .toHaveBeenCalledTimes(1);

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            button('در حال ذخیره‌سازی...'),
        ).toBeDisabled();

        expect(
            button('لغو'),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('نام کاربری'),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('رمز عبور ابتدایی'),
        ).toHaveValue('');

        fireEvent.submit(form);

        expect(usersService.create)
            .toHaveBeenCalledTimes(1);

        expect(onCancel).not.toHaveBeenCalled();

        await act(async () => {
            finish(cashier);
        });

        expect(onSaved)
            .toHaveBeenCalledTimes(1);

        expect(onSaved)
            .toHaveBeenCalledWith(cashier);
    });

});

describe('Bilingual administrative access controls', () => {

    it('preserves role selection, warnings and explicit confirmation during language switching', async () => {

        const { onChanged } = renderActions();

        fireEvent.click(button('Change role'));

        fill('New role', 'owner');

        fireEvent.click(screen.getByRole('checkbox'));

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByLabelText('نقش جدید'),
        ).toHaveValue('owner');

        expect(
            screen.getByRole('checkbox'),
        ).toBeChecked();

        expect(
            screen.getByText(
                'نقش مدیر سیستم صلاحیت کامل مدیریت برنامه را فراهم می‌کند.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'حساب مورد نظر: cashier-test',
            ),
        ).toBeInTheDocument();

        expect(usersService.changeRole)
            .not.toHaveBeenCalled();

        fill('نقش جدید', 'accountant');

        expect(
            screen.getByRole('checkbox'),
        ).not.toBeChecked();

        expect(
            button('تأیید عملیات'),
        ).toBeDisabled();

        fireEvent.click(screen.getByRole('checkbox'));

        fireEvent.click(button('تأیید عملیات'));

        await waitFor(() => {

            expect(usersService.changeRole)
                .toHaveBeenCalledWith(
                    cashier.id,
                    'accountant',
                );

            expect(onChanged).toHaveBeenCalledWith(
                'Role changed to Accountant. The user must log in again.',
            );
        });

        expect(usersService.changeRole)
            .toHaveBeenCalledTimes(1);
    });


    it.each([
        {
            active: true,
            english: 'Deactivate account',
            dari: 'تأیید غیرفعال‌سازی حساب',
            warning: 'دسترسی این حساب به ExchangeWise قطع خواهد شد. سوابق مالی موجود حفظ خواهند شد.',
            result: 'Account deactivated successfully.',
        },
        {
            active: false,
            english: 'Activate account',
            dari: 'تأیید فعال‌سازی حساب',
            warning: 'این کاربر دوباره اجازه ورود خواهد داشت. نشست‌های قبلاً باطل‌شده همچنان نامعتبر خواهند ماند.',
            result: 'Account activated successfully.',
        },
    ])('preserves account status actions when active=$active', async ({
        active,
        english,
        dari,
        warning,
        result,
    }) => {

        const { onChanged } = renderActions({
            ...cashier,
            is_active: active,
        });

        fireEvent.click(button(english));

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('heading', {
                name: dari,
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText(warning),
        ).toBeInTheDocument();

        expect(
            button('تأیید عملیات'),
        ).toBeDisabled();

        expect(usersService.setActive)
            .not.toHaveBeenCalled();

        fireEvent.click(screen.getByRole('checkbox'));

        fireEvent.click(button('تأیید عملیات'));

        await waitFor(() => {

            expect(usersService.setActive)
                .toHaveBeenCalledWith(
                    cashier.id,
                    !active,
                );

            expect(onChanged)
                .toHaveBeenCalledWith(result);
        });

        expect(usersService.setActive)
            .toHaveBeenCalledTimes(1);
    });


    it('translates password-reset validation without modifying credentials', async () => {

        const { onChanged, onBusyChange } =
            renderActions();

        fireEvent.click(button('Reset password'));

        fill('New password', password);

        fill(
            'Confirm new password',
            'DifferentPassword!2026',
        );

        confirmOperation();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Passwords do not match.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'رمزهای عبور مطابقت ندارند.',
        );

        expect(
            screen.getByLabelText('رمز عبور جدید'),
        ).toHaveValue(password);

        expect(
            screen.getByLabelText('تأیید رمز عبور جدید'),
        ).toHaveValue(
            'DifferentPassword!2026',
        );

        expect(usersService.resetPassword)
            .not.toHaveBeenCalled();

        fill('تأیید رمز عبور جدید', password);

        fireEvent.click(button('تأیید عملیات'));

        await waitFor(() => {

            expect(usersService.resetPassword)
                .toHaveBeenCalledWith(
                    cashier.id,
                    { new_password: password },
                );

            expect(onChanged).toHaveBeenCalledWith(
                'Password reset successfully. The user must log in again.',
            );
        });

        expect(onBusyChange)
            .toHaveBeenLastCalledWith(false);

        expect(
            screen.queryByLabelText('رمز عبور جدید'),
        ).not.toBeInTheDocument();
    });


    it('preserves pending-operation protection and clears credentials after a failed reset', async () => {

        let reject!: (reason: Error) => void;

        vi.mocked(usersService.resetPassword)
            .mockReturnValueOnce(
                new Promise((_, rejectRequest) => {
                    reject = rejectRequest;
                }),
            );

        const { onChanged, onBusyChange } =
            renderActions();

        fireEvent.click(button('Reset password'));

        fill('New password', password);

        fill('Confirm new password', password);

        fireEvent.click(screen.getByRole('checkbox'));

        const form =
            button('Confirm operation').closest('form')!;

        fireEvent.submit(form);

        expect(usersService.resetPassword)
            .toHaveBeenCalledTimes(1);

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            button('در حال اجرا...'),
        ).toBeDisabled();

        expect(
            button('لغو'),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('رمز عبور جدید'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('تأیید رمز عبور جدید'),
        ).toHaveValue('');

        fireEvent.submit(form);

        expect(usersService.resetPassword)
            .toHaveBeenCalledTimes(1);

        await act(async () => {
            reject(new Error('Password rejected.'));
        });

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Password rejected.',
        );

        expect(
            screen.getByLabelText('رمز عبور جدید'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('تأیید رمز عبور جدید'),
        ).toHaveValue('');

        expect(onChanged)
            .not.toHaveBeenCalled();

        expect(onBusyChange)
            .toHaveBeenLastCalledWith(false);
    });


    it.each([
        {
            label: 'current',
            user: owner,
        },
        {
            label: 'protected',
            user: {
                ...cashier,
                is_protected: true,
            },
        },
    ])('preserves restrictions for $label accounts in both languages', async ({
        user,
    }) => {

        renderActions(user);

        expect(
            screen.queryByRole('button', {
                name: 'Change role',
            }),
        ).not.toBeInTheDocument();

        await act(async () => {
            await changeAppLanguage('fa');
        });

        for (const name of [
            'تغییر نقش',
            'فعال کردن حساب',
            'غیرفعال کردن حساب',
            'بازنشانی رمز عبور',
        ]) {

            expect(
                screen.queryByRole('button', { name }),
            ).not.toBeInTheDocument();
        }

        expect(usersService.changeRole)
            .not.toHaveBeenCalled();

        expect(usersService.setActive)
            .not.toHaveBeenCalled();

        expect(usersService.resetPassword)
            .not.toHaveBeenCalled();
    });


    it('localizes completed administrative notices without repeating API requests', async () => {

        renderPage();

        fireEvent.click(
            await screen.findByRole('button', {
                name: 'View cashier-test',
            }),
        );

        await screen.findByRole('heading', {
            name: 'User details',
        });

        await act(async () => {
            await changeAppLanguage('fa');
        });

        fireEvent.click(button('تغییر نقش'));

        fill('نقش جدید', 'accountant');

        fireEvent.click(screen.getByRole('checkbox'));

        fireEvent.click(button('تأیید عملیات'));

        expect(
            await screen.findByText(
                'نقش کاربر به محاسب تغییر یافت. کاربر باید دوباره وارد سیستم شود.',
            ),
        ).toBeInTheDocument();

        expect(usersService.changeRole)
            .toHaveBeenCalledWith(
                cashier.id,
                'accountant',
            );

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByText(
                'Role changed to Accountant. The user must log in again.',
            ),
        ).toBeInTheDocument();

        expect(usersService.changeRole)
            .toHaveBeenCalledTimes(1);
    });

});

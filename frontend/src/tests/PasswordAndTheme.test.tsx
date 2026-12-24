import {
    afterAll,
    afterEach,
    beforeAll,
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

import { AxiosError } from 'axios';

import Header from '../components/layout/Header';
import MainLayout from '../components/layout/MainLayout';

import ChangePasswordDialog from '../features/users/components/ChangePasswordDialog';

import { usersService } from '../services/users';

import type { User } from '../types/auth';


const mocks = vi.hoisted(() => ({
    auth: vi.fn(),
    logout: vi.fn(),
    refreshUser: vi.fn(),
    navigate: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.auth,
}));


vi.mock('../services/users', () => ({
    usersService: {
        changeOwnPassword: vi.fn(),
    },
}));


vi.mock('react-router-dom', () => ({
    useLocation: () => ({
        pathname: '/',
    }),

    useNavigate: () => mocks.navigate,

    Outlet: ({
        context,
    }: {
        context: {
            darkMode: boolean;
        };
    }) => (
        <div>
            Current theme: {context.darkMode ? 'dark' : 'light'}
        </div>
    ),
}));


vi.mock('../components/layout/Sidebar', () => ({
    default: () => <div>Sidebar</div>,
}));


const user: User = {

    id: 2,

    username: 'cashier-test',

    first_name: 'Test',

    last_name: 'Cashier',

    full_name: 'Test Cashier',

    email: '',

    phone_number: '',

    role: 'cashier',

    is_active: true,
};


const currentPassword = 'CurrentPassword!2026';

const newPassword = 'DifferentPassword!2026';

const themeKey = 'exchangewise-theme';

const accountLabel =
    '\u062d\u0633\u0627\u0628 \u06a9\u0627\u0631\u0628\u0631\u06cc';

const passwordLabel =
    '\u062a\u063a\u06cc\u06cc\u0631 \u0631\u0645\u0632 \u0639\u0628\u0648\u0631';

const enableDarkLabel =
    '\u0641\u0639\u0627\u0644 \u06a9\u0631\u062f\u0646 \u062d\u0627\u0644\u062a \u062a\u0627\u0631\u06cc\u06a9';

const enableLightLabel =
    '\u0641\u0639\u0627\u0644 \u06a9\u0631\u062f\u0646 \u062d\u0627\u0644\u062a \u0631\u0648\u0634\u0646';


const originalShowModal =
    Object.getOwnPropertyDescriptor(
        HTMLDialogElement.prototype,
        'showModal',
    );

const originalClose =
    Object.getOwnPropertyDescriptor(
        HTMLDialogElement.prototype,
        'close',
    );


beforeAll(() => {

    // Emulate dialog opening and closing in jsdom.

    Object.defineProperty(
        HTMLDialogElement.prototype,
        'showModal',
        {
            configurable: true,

            value(this: HTMLDialogElement) {
                this.setAttribute('open', '');
            },
        },
    );

    Object.defineProperty(
        HTMLDialogElement.prototype,
        'close',
        {
            configurable: true,

            value(this: HTMLDialogElement) {
                this.removeAttribute('open');
            },
        },
    );
});


afterAll(() => {

    if (originalShowModal) {

        Object.defineProperty(
            HTMLDialogElement.prototype,
            'showModal',
            originalShowModal,
        );

    } else {

        Reflect.deleteProperty(
            HTMLDialogElement.prototype,
            'showModal',
        );
    }

    if (originalClose) {

        Object.defineProperty(
            HTMLDialogElement.prototype,
            'close',
            originalClose,
        );

    } else {

        Reflect.deleteProperty(
            HTMLDialogElement.prototype,
            'close',
        );
    }
});


beforeEach(() => {

    vi.resetAllMocks();

    localStorage.clear();

    mocks.auth.mockReturnValue({
        user,
        logout: mocks.logout,
        refreshUser: mocks.refreshUser,
    });

    mocks.logout.mockResolvedValue(undefined);

    mocks.refreshUser.mockResolvedValue(undefined);

    vi.mocked(
        usersService.changeOwnPassword,
    ).mockResolvedValue({
        message: 'Password changed successfully.',
    });
});


afterEach(() => {

    vi.restoreAllMocks();

    localStorage.clear();
});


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


function fillPasswords(
    current = currentPassword,
    next = newPassword,
    confirmation = next,
) {

    fill('Current password', current);

    fill('New password', next);

    fill('Confirm new password', confirmation);
}


function renderDialog(darkMode = false) {

    const onClose = vi.fn();

    render(
        <ChangePasswordDialog
            darkMode={darkMode}
            onClose={onClose}
        />,
    );

    return {
        onClose,
    };
}


function renderHeader() {

    return render(
        <Header
            title="Dashboard"
            darkMode={false}
            onToggleTheme={vi.fn()}
        />,
    );
}


describe('Personal password management', () => {

    it('opens a password dialog', () => {

        renderDialog();

        expect(
            screen.getByRole('dialog', {
                name: 'Change Password',
            }),
        ).toBeInTheDocument();
    });


    it('rejects an empty current password', () => {

        renderDialog();

        fillPasswords('');

        fireEvent.submit(
            button('Change Password').closest('form')!,
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Enter a valid current password.',
        );

        expect(
            usersService.changeOwnPassword,
        ).not.toHaveBeenCalled();
    });


    it('rejects short passwords', () => {

        renderDialog();

        fillPasswords(
            currentPassword,
            'short',
        );

        fireEvent.submit(
            button('Change Password').closest('form')!,
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The new password must contain between 8 and 256 characters.',
        );

        expect(
            usersService.changeOwnPassword,
        ).not.toHaveBeenCalled();
    });


    it('rejects mismatched new passwords', () => {

        renderDialog();

        fillPasswords(
            currentPassword,
            newPassword,
            'Mismatch!2026',
        );

        fireEvent.click(
            button('Change Password'),
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The new passwords do not match.',
        );

        expect(
            usersService.changeOwnPassword,
        ).not.toHaveBeenCalled();
    });


    it('rejects reuse of the current password', () => {

        renderDialog();

        fillPasswords(
            currentPassword,
            currentPassword,
        );

        fireEvent.click(
            button('Change Password'),
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The new password must differ from the current password.',
        );

        expect(
            usersService.changeOwnPassword,
        ).not.toHaveBeenCalled();
    });


    it('changes the password and refreshes authentication', async () => {

        const { onClose } = renderDialog();

        fillPasswords();

        fireEvent.click(
            button('Change Password'),
        );

        await waitFor(() => {

            expect(
                usersService.changeOwnPassword,
            ).toHaveBeenCalledWith({
                current_password: currentPassword,
                new_password: newPassword,
            });

            expect(
                mocks.refreshUser,
            ).toHaveBeenCalledTimes(1);

            expect(onClose).toHaveBeenCalledTimes(1);
        });

        expect(
            mocks.logout,
        ).not.toHaveBeenCalled();

        expect(
            screen.getByLabelText('Current password'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('New password'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('Confirm new password'),
        ).toHaveValue('');
    });


    it('preserves password whitespace in the API request', async () => {

        renderDialog();

        fillPasswords(
            ' CurrentPassword!2026 ',
            ' DifferentPassword!2026 ',
        );

        fireEvent.click(
            button('Change Password'),
        );

        await waitFor(() => {

            expect(
                usersService.changeOwnPassword,
            ).toHaveBeenCalledWith({
                current_password: ' CurrentPassword!2026 ',
                new_password: ' DifferentPassword!2026 ',
            });
        });
    });


    it('handles an incorrect current password without retrying', async () => {

        const error = Object.assign(
            new AxiosError('Invalid password'),
            {
                response: {
                    status: 400,
                    data: {
                        current_password: [
                            'Incorrect current password.',
                        ],
                    },
                },
            },
        );

        vi.mocked(
            usersService.changeOwnPassword,
        ).mockRejectedValueOnce(error);

        const { onClose } = renderDialog();

        fillPasswords();

        fireEvent.click(
            button('Change Password'),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Incorrect current password.',
        );

        expect(
            screen.getByLabelText('Current password'),
        ).toHaveValue('');

        expect(
            button('Change Password'),
        ).toBeEnabled();

        expect(
            usersService.changeOwnPassword,
        ).toHaveBeenCalledTimes(1);

        expect(mocks.refreshUser).not.toHaveBeenCalled();

        expect(onClose).not.toHaveBeenCalled();
    });


    it('requires session verification after a network failure', async () => {

        vi.mocked(
            usersService.changeOwnPassword,
        ).mockRejectedValueOnce(
            new AxiosError(
                'Network Error',
                'ERR_NETWORK',
            ),
        );

        const { onClose } = renderDialog();

        fillPasswords();

        fireEvent.click(
            button('Change Password'),
        );

        await screen.findByRole('alert');

        expect(
            button('Change Password'),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('New password'),
        ).toBeDisabled();

        fireEvent.click(
            button('Verify Session'),
        );

        await waitFor(() => {

            expect(
                mocks.refreshUser,
            ).toHaveBeenCalledTimes(1);

            expect(onClose).toHaveBeenCalledTimes(1);
        });

        expect(
            usersService.changeOwnPassword,
        ).toHaveBeenCalledTimes(1);
    });


    it('requires verification after a server error', async () => {

        const error = Object.assign(
            new AxiosError('Server unavailable'),
            {
                response: {
                    status: 503,
                },
            },
        );

        vi.mocked(
            usersService.changeOwnPassword,
        ).mockRejectedValueOnce(error);

        renderDialog();

        fillPasswords();

        fireEvent.click(
            button('Change Password'),
        );

        expect(
            await screen.findByRole('button', {
                name: 'Verify Session',
            }),
        ).toBeInTheDocument();

        expect(
            button('Change Password'),
        ).toBeDisabled();
    });


    it('prevents duplicate submissions and closing during a request', async () => {

        let finish!: (
            response: { message: string },
        ) => void;

        vi.mocked(
            usersService.changeOwnPassword,
        ).mockReturnValueOnce(
            new Promise(resolve => {
                finish = resolve;
            }),
        );

        const { onClose } = renderDialog();

        fillPasswords();

        const form =
            button('Change Password').closest('form')!;

        fireEvent.submit(form);

        fireEvent.submit(form);

        expect(
            usersService.changeOwnPassword,
        ).toHaveBeenCalledTimes(1);

        expect(
            button('Cancel'),
        ).toBeDisabled();

        expect(
            button('Close password dialog'),
        ).toBeDisabled();

        await act(async () => {

            finish({
                message: 'Password changed successfully.',
            });
        });

        expect(mocks.refreshUser).toHaveBeenCalledTimes(1);

        expect(onClose).toHaveBeenCalledTimes(1);
    });


    it('supports cancel without a password request', () => {

        const { onClose } = renderDialog();

        fillPasswords();

        fireEvent.click(button('Cancel'));

        expect(onClose).toHaveBeenCalledTimes(1);

        expect(
            usersService.changeOwnPassword,
        ).not.toHaveBeenCalled();
    });


    it('supports dark mode', () => {

        renderDialog(true);

        expect(
            screen.getByRole('dialog'),
        ).toHaveClass('bg-slate-900');
    });
});


describe('Password change account menu', () => {

    it.each([
        'owner',
        'manager',
        'accountant',
        'cashier',
        'viewer',
    ])('allows password changes for the active %s role', role => {

        mocks.auth.mockReturnValue({
            user: {
                ...user,
                role,
            },
            logout: mocks.logout,
            refreshUser: mocks.refreshUser,
        });

        renderHeader();

        fireEvent.click(
            button(accountLabel),
        );

        fireEvent.click(
            button(passwordLabel),
        );

        expect(
            screen.getByRole('dialog', {
                name: 'Change Password',
            }),
        ).toBeInTheDocument();
    });


    it('does not offer password changes to inactive users', () => {

        mocks.auth.mockReturnValue({
            user: {
                ...user,
                is_active: false,
            },
            logout: mocks.logout,
            refreshUser: mocks.refreshUser,
        });

        renderHeader();

        fireEvent.click(
            button(accountLabel),
        );

        expect(
            screen.queryByRole('button', {
                name: passwordLabel,
            }),
        ).not.toBeInTheDocument();
    });


    it('clears password fields when the dialog is closed and reopened', () => {

        renderHeader();

        fireEvent.click(button(accountLabel));

        fireEvent.click(button(passwordLabel));

        fillPasswords();

        fireEvent.click(button('Cancel'));

        expect(
            screen.queryByRole('dialog'),
        ).not.toBeInTheDocument();

        fireEvent.click(button(accountLabel));

        fireEvent.click(button(passwordLabel));

        expect(
            screen.getByLabelText('Current password'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('New password'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('Confirm new password'),
        ).toHaveValue('');
    });
});


describe('Main layout theme persistence', () => {

    it('defaults to light mode without a saved theme', () => {

        render(<MainLayout />);

        expect(
            screen.getByText('Current theme: light'),
        ).toBeInTheDocument();
    });


    it('restores dark mode from storage', () => {

        localStorage.setItem(themeKey, 'dark');

        render(<MainLayout />);

        expect(
            screen.getByText('Current theme: dark'),
        ).toBeInTheDocument();
    });


    it('persists dark mode across layout remounts', () => {

        const { unmount } = render(<MainLayout />);

        fireEvent.click(
            button(enableDarkLabel),
        );

        expect(
            localStorage.getItem(themeKey),
        ).toBe('dark');

        unmount();

        render(<MainLayout />);

        expect(
            screen.getByText('Current theme: dark'),
        ).toBeInTheDocument();
    });


    it('persists switching back to light mode', () => {

        localStorage.setItem(themeKey, 'dark');

        const { unmount } = render(<MainLayout />);

        fireEvent.click(
            button(enableLightLabel),
        );

        expect(
            localStorage.getItem(themeKey),
        ).toBe('light');

        unmount();

        render(<MainLayout />);

        expect(
            screen.getByText('Current theme: light'),
        ).toBeInTheDocument();
    });


    it('continues to support theme switching when browser storage is unavailable', () => {

        vi.spyOn(
            Storage.prototype,
            'getItem',
        ).mockImplementation(() => {

            throw new Error('Storage unavailable.');
        });

        vi.spyOn(
            Storage.prototype,
            'setItem',
        ).mockImplementation(() => {

            throw new Error('Storage unavailable.');
        });

        render(<MainLayout />);

        expect(
            screen.getByText('Current theme: light'),
        ).toBeInTheDocument();

        fireEvent.click(
            button(enableDarkLabel),
        );

        expect(
            screen.getByText('Current theme: dark'),
        ).toBeInTheDocument();
    });
});

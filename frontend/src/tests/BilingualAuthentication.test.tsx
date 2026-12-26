import {
    afterEach,
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    cleanup,
    fireEvent,
    render,
    screen,
    waitFor,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import { AxiosError } from 'axios';

import {
    MemoryRouter,
    Route,
    Routes,
} from 'react-router-dom';

import LoginPage from '../features/auth/LoginPage';
import ProtectedRoute from '../features/auth/ProtectedRoute';

import { AuthContext } from '../features/auth/AuthContext';

import type {
    AuthContextType,
} from '../features/auth/AuthContext';

import type { User } from '../types/auth';

import {
    changeAppLanguage,
    getSavedLanguage,
} from '../i18n';


function createAuth(
    overrides: Partial<AuthContextType> = {},
): AuthContextType {

    return {
        user: null,
        isAuthenticated: false,
        isLoading: false,
        sessionError: null,
        login: vi.fn(async () => {}),
        logout: vi.fn(async () => {}),
        refreshUser: vi.fn(async () => {}),
        ...overrides,
    };
}


function renderLogin(auth = createAuth()) {

    return render(

        <AuthContext.Provider value={auth}>

            <MemoryRouter>

                <LoginPage />

            </MemoryRouter>

        </AuthContext.Provider>,
    );
}


function renderProtected(
    auth: AuthContextType,
) {

    return render(

        <AuthContext.Provider value={auth}>

            <MemoryRouter initialEntries={['/settings']}>

                <Routes>

                    <Route element={<ProtectedRoute />}>

                        <Route
                            path="/settings"
                            element={<div>Protected settings</div>}
                        />

                    </Route>

                </Routes>

            </MemoryRouter>

        </AuthContext.Provider>,
    );
}


beforeEach(async () => {

    await changeAppLanguage('fa');
});


afterEach(async () => {

    cleanup();

    await changeAppLanguage('fa');
});


describe('Bilingual authentication', () => {

    it('provides language switching before authentication', async () => {

        const user = userEvent.setup();

        renderLogin();

        expect(
            screen.getByRole('heading', {
                name: 'خوش آمدید',
            }),
        ).toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        expect(
            screen.getByRole('heading', {
                name: 'Welcome',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Username'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Password'),
        ).toBeInTheDocument();

        expect(getSavedLanguage()).toBe('en');
    });


    it('preserves entered credentials while changing language', async () => {

        const user = userEvent.setup();

        const auth = createAuth();

        renderLogin(auth);

        fireEvent.change(
            screen.getByLabelText('نام کاربری'),
            {
                target: {
                    value: 'test-admin',
                },
            },
        );

        fireEvent.change(
            screen.getByLabelText('رمز عبور'),
            {
                target: {
                    value: 'TestPassword!2026',
                },
            },
        );

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        expect(
            screen.getByLabelText('Username'),
        ).toHaveValue('test-admin');

        expect(
            screen.getByLabelText('Password'),
        ).toHaveValue('TestPassword!2026');

        await user.click(
            screen.getByRole('button', {
                name: 'Sign in',
            }),
        );

        await waitFor(() => {

            expect(auth.login).toHaveBeenCalledWith({
                username: 'test-admin',
                password: 'TestPassword!2026',
            });
        });
    });


    it('translates visible login errors without resubmitting', async () => {

        const user = userEvent.setup();

        const error = Object.assign(
            new AxiosError('Invalid credentials'),
            {
                response: {
                    status: 401,
                },
            },
        );

        const login = vi.fn().mockRejectedValue(error);

        renderLogin(
            createAuth({ login }),
        );

        fireEvent.change(
            screen.getByLabelText('نام کاربری'),
            {
                target: { value: 'test-admin' },
            },
        );

        fireEvent.change(
            screen.getByLabelText('رمز عبور'),
            {
                target: { value: 'InvalidTestPassword' },
            },
        );

        await user.click(
            screen.getByRole('button', {
                name: 'ورود به سیستم',
            }),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'نام کاربری یا رمز عبور اشتباه است.',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Incorrect username or password.',
        );

        expect(login).toHaveBeenCalledTimes(1);
    });


    it('translates session errors and preserves retry behavior', async () => {

        const user = userEvent.setup();

        const auth = createAuth({
            sessionError: 'auth.connectionError',
        });

        renderProtected(auth);

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        expect(
            screen.getByText('Server connection error'),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Unable to connect to the server.',
            ),
        ).toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'Retry',
            }),
        );

        expect(
            auth.refreshUser,
        ).toHaveBeenCalledTimes(1);
    });


    it('preserves access restrictions after switching languages', async () => {

        const user = userEvent.setup();

        const viewer: User = {
            id: 1,
            username: 'test-viewer',
            first_name: 'Test',
            last_name: 'Viewer',
            full_name: 'Test Viewer',
            email: '',
            phone_number: '',
            role: 'viewer',
            is_active: true,
        };

        renderProtected(
            createAuth({
                user: viewer,
                isAuthenticated: true,
            }),
        );

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        expect(
            screen.getByRole('heading', {
                name: 'Access denied',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('Protected settings'),
        ).not.toBeInTheDocument();
    });
});

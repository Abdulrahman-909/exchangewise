
import { describe, it, expect, vi } from 'vitest'

import {
  render,
  screen,
  fireEvent,
} from '@testing-library/react'

import {
  MemoryRouter,
  Routes,
  Route,
} from 'react-router-dom'

import ProtectedRoute from '../features/auth/ProtectedRoute'

import { AuthContext } from '../features/auth/AuthContext'

import type {
  AuthContextType,
} from '../features/auth/AuthContext'

import type {
  User,
  UserRole,
} from '../types/auth'


function createUser(role: UserRole): User {
  return {
    id: 1,
    username: `test_${role}`,
    first_name: 'Test',
    last_name: 'User',
    full_name: 'Test User',
    email: '',
    phone_number: '',
    role,
    is_active: true,
  }
}


function renderRoute(
  path: string,
  overrides: Partial<AuthContextType> = {},
) {

  const auth: AuthContextType = {
    user: createUser('owner'),
    isAuthenticated: true,
    isLoading: false,
    sessionError: null,
    login: vi.fn(async () => {}),
    logout: vi.fn(async () => {}),
    refreshUser: vi.fn(async () => {}),
    ...overrides,
  }

  render(
    <AuthContext.Provider value={auth}>

      <MemoryRouter initialEntries={[path]}>

        <Routes>

          <Route
            path="/login"
            element={<div>Login Page</div>}
          />

          <Route element={<ProtectedRoute />}>

            <Route
              path="/"
              element={<div>Dashboard Page</div>}
            />

            <Route
              path="/exchange"
              element={<div>Exchange Page</div>}
            />

            <Route
              path="/remittances"
              element={<div>Remittances Page</div>}
            />

            <Route
              path="/treasury"
              element={<div>Treasury Page</div>}
            />

            <Route
              path="/reports"
              element={<div>Reports Page</div>}
            />

            <Route
              path="/users"
              element={<div>Users Page</div>}
            />

            <Route
              path="/settings"
              element={<div>Settings Page</div>}
            />

            <Route
              path="*"
              element={<div>Unknown Page</div>}
            />

          </Route>

        </Routes>

      </MemoryRouter>

    </AuthContext.Provider>,
  )

  return auth
}


describe('ProtectedRoute authentication', () => {

  it('redirects unauthenticated users to login', async () => {

    renderRoute('/exchange', {
      user: null,
      isAuthenticated: false,
    })

    expect(
      await screen.findByText('Login Page'),
    ).toBeInTheDocument()

    expect(
      screen.queryByText('Exchange Page'),
    ).not.toBeInTheDocument()

  })


  it('redirects when the user is missing', async () => {

    renderRoute('/exchange', {
      user: null,
      isAuthenticated: true,
    })

    expect(
      await screen.findByText('Login Page'),
    ).toBeInTheDocument()

  })


  it('redirects inactive users to login', async () => {

    renderRoute('/exchange', {
      user: {
        ...createUser('cashier'),
        is_active: false,
      },
    })

    expect(
      await screen.findByText('Login Page'),
    ).toBeInTheDocument()

  })


  it('displays the authentication loading state', () => {

    renderRoute('/exchange', {
      isLoading: true,
    })

    expect(
      screen.getByText('در حال بررسی حساب کاربری...'),
    ).toBeInTheDocument()

    expect(
      screen.queryByText('Exchange Page'),
    ).not.toBeInTheDocument()

  })


  it('displays a server connection error', () => {

    renderRoute('/exchange', {
      sessionError: 'ارتباط با سرور برقرار نشد.',
    })

    expect(
      screen.getByText('خطا در اتصال به سرور'),
    ).toBeInTheDocument()

    expect(
      screen.queryByText('Exchange Page'),
    ).not.toBeInTheDocument()

  })


  it('calls refreshUser when retry is clicked', () => {

    const auth = renderRoute('/exchange', {
      sessionError: 'ارتباط با سرور برقرار نشد.',
    })

    fireEvent.click(
      screen.getByRole('button', {
        name: 'تلاش مجدد',
      }),
    )

    expect(auth.refreshUser).toHaveBeenCalledTimes(1)

  })

})


describe('ProtectedRoute authorized access', () => {

  const allowedCases: {
    role: UserRole
    path: string
    page: string
  }[] = [
    {
      role: 'owner',
      path: '/settings',
      page: 'Settings Page',
    },
    {
      role: 'manager',
      path: '/exchange',
      page: 'Exchange Page',
    },
    {
      role: 'accountant',
      path: '/treasury',
      page: 'Treasury Page',
    },
    {
      role: 'accountant',
      path: '/exchange',
      page: 'Exchange Page',
    },
    {
      role: 'cashier',
      path: '/remittances',
      page: 'Remittances Page',
    },
    {
      role: 'cashier',
      path: '/treasury',
      page: 'Treasury Page',
    },
    {
      role: 'viewer',
      path: '/',
      page: 'Dashboard Page',
    },
  ]


  it.each(allowedCases)(
    'allows $role to access $path',
    ({ role, path, page }) => {

      renderRoute(path, {
        user: createUser(role),
      })

      expect(
        screen.getByText(page),
      ).toBeInTheDocument()

      expect(
        screen.queryByText('403 — Access Denied'),
      ).not.toBeInTheDocument()

    },
  )

})


describe('ProtectedRoute unauthorized access', () => {

  const deniedCases: {
    role: UserRole
    path: string
    page: string
  }[] = [
    {
      role: 'manager',
      path: '/settings',
      page: 'Settings Page',
    },
    {
      role: 'manager',
      path: '/users',
      page: 'Users Page',
    },
    {
      role: 'viewer',
      path: '/treasury',
      page: 'Treasury Page',
    },
    {
      role: 'cashier',
      path: '/settings',
      page: 'Settings Page',
    },
    {
      role: 'viewer',
      path: '/reports',
      page: 'Reports Page',
    },
    {
      role: 'viewer',
      path: '/exchange',
      page: 'Exchange Page',
    },
  ]


  it.each(deniedCases)(
    'denies $role access to $path',
    ({ role, path, page }) => {

      renderRoute(path, {
        user: createUser(role),
      })

      expect(
        screen.getByText('403 — Access Denied'),
      ).toBeInTheDocument()

      expect(
        screen.queryByText(page),
      ).not.toBeInTheDocument()

    },
  )


  it('returns unauthorized users to the dashboard', async () => {

    renderRoute('/settings', {
      user: createUser('cashier'),
    })

    fireEvent.click(
      screen.getByRole('button', {
        name: 'بازگشت به داشبورد',
      }),
    )

    expect(
      await screen.findByText('Dashboard Page'),
    ).toBeInTheDocument()

  })


  it('redirects unknown modules to the dashboard', async () => {

    renderRoute('/unknown-module')

    expect(
      await screen.findByText('Dashboard Page'),
    ).toBeInTheDocument()

    expect(
      screen.queryByText('Unknown Page'),
    ).not.toBeInTheDocument()

  })

})

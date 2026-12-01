import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import ExchangeRateForm from '../features/exchange/components/ExchangeRateForm'

import type { User, UserRole } from '../types/auth'


const mocks = vi.hoisted(() => ({
  useAuth: vi.fn(),
  useCurrencies: vi.fn(),
  useCreateExchangeRate: vi.fn(),
}))


vi.mock('../hooks/useAuth', () => ({
  useAuth: mocks.useAuth,
}))


vi.mock('../hooks/useCurrencies', () => ({
  useCurrencies: mocks.useCurrencies,
  useCreateExchangeRate: mocks.useCreateExchangeRate,
}))


function makeUser(
  role: UserRole,
  isActive = true
): User {

  return {
    id: 1,
    username: 'testuser',
    first_name: 'Test',
    last_name: 'User',
    full_name: 'Test User',
    email: '',
    phone_number: '',
    role,
    is_active: isActive,
  }

}


describe('ExchangeRateForm permissions', () => {

  beforeEach(() => {

    vi.clearAllMocks()

    mocks.useCurrencies.mockReturnValue({
      data: {
        count: 2,
        next: null,
        previous: null,
        results: [
          {
            id: 1,
            code: 'USD',
            name_fa: 'دالر امریکایی',
          },
          {
            id: 2,
            code: 'AFN',
            name_fa: 'افغانی',
          },
        ],
      },
      isLoading: false,
      isError: false,
      refetch: vi.fn(),
    })

    mocks.useCreateExchangeRate.mockReturnValue({
      isPending: false,
      mutateAsync: vi.fn(),
    })

  })


  it.each<UserRole>([
    'owner',
    'manager',
  ])('shows registration form for %s', (role) => {

    mocks.useAuth.mockReturnValue({
      user: makeUser(role),
    })

    render(<ExchangeRateForm darkMode={false} />)

    expect(
      screen.getByRole('heading', {
        name: 'ثبت نرخ جدید اسعار',
      })
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', {
        name: 'ثبت نرخ',
      })
    ).toBeEnabled()

  })


  it.each<UserRole>([
    'accountant',
    'cashier',
    'viewer',
  ])('hides registration form for %s', (role) => {

    mocks.useAuth.mockReturnValue({
      user: makeUser(role),
    })

    const { container } = render(
      <ExchangeRateForm darkMode={false} />
    )

    expect(container).toBeEmptyDOMElement()

  })


  it('hides registration form for inactive owner', () => {

    mocks.useAuth.mockReturnValue({
      user: makeUser('owner', false),
    })

    const { container } = render(
      <ExchangeRateForm darkMode={false} />
    )

    expect(container).toBeEmptyDOMElement()

  })


  it('hides registration form for anonymous user', () => {

    mocks.useAuth.mockReturnValue({
      user: null,
    })

    const { container } = render(
      <ExchangeRateForm darkMode={false} />
    )

    expect(container).toBeEmptyDOMElement()

  })

})

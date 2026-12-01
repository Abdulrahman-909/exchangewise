import {
  render,
  screen,
  waitFor,
} from '@testing-library/react'

import userEvent from '@testing-library/user-event'

import {
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'

import ExchangeRateForm from '../features/exchange/components/ExchangeRateForm'


const mocks = vi.hoisted(() => ({
  useAuth: vi.fn(),
  useCurrencies: vi.fn(),
  useCreateExchangeRate: vi.fn(),
  mutateAsync: vi.fn(),
}))


vi.mock('../hooks/useAuth', () => ({
  useAuth: mocks.useAuth,
}))


vi.mock('../hooks/useCurrencies', () => ({
  useCurrencies: mocks.useCurrencies,
  useCreateExchangeRate: mocks.useCreateExchangeRate,
}))


describe('ExchangeRateForm submission', () => {

  beforeEach(() => {

    vi.resetAllMocks()

    mocks.useAuth.mockReturnValue({
      user: {
        id: 1,
        username: 'admin',
        role: 'owner',
        is_active: true,
      },
    })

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

    mocks.mutateAsync.mockResolvedValue({
      id: 1,
    })

    mocks.useCreateExchangeRate.mockReturnValue({
      isPending: false,
      mutateAsync: mocks.mutateAsync,
    })

  })


  async function fillForm(
    buyRate = '70.25',
    sellRate = '70.50'
  ) {

    const user = userEvent.setup()

    await user.selectOptions(
      screen.getByLabelText('اسعار اصلی'),
      '1'
    )

    await user.selectOptions(
      screen.getByLabelText('اسعار مقابل'),
      '2'
    )

    await user.type(
      screen.getByLabelText('نرخ خرید'),
      buyRate
    )

    await user.type(
      screen.getByLabelText('نرخ فروش'),
      sellRate
    )

    return user

  }


  it('submits valid decimal rates', async () => {

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm()

    await user.click(
      screen.getByRole('button', {
        name: 'ثبت نرخ',
      })
    )

    await waitFor(() => {

      expect(mocks.mutateAsync).toHaveBeenCalledTimes(1)

      expect(mocks.mutateAsync).toHaveBeenCalledWith({
        base_currency: 1,
        quote_currency: 2,
        unit_quantity: 1,
        buy_rate: '70.25',
        sell_rate: '70.50',
        notes: '',
      })

    })

  })


  it('shows success after registration', async () => {

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm()

    await user.click(
      screen.getByRole('button', {
        name: 'ثبت نرخ',
      })
    )

    expect(
      await screen.findByText(
        'نرخ جدید با موفقیت ثبت شد.'
      )
    ).toBeInTheDocument()

  })


  it('resets the form after successful registration', async () => {

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm()

    await user.click(
      screen.getByRole('button', {
        name: 'ثبت نرخ',
      })
    )

    await waitFor(() => {

      expect(
        screen.getByLabelText('نرخ خرید')
      ).toHaveValue('')

      expect(
        screen.getByLabelText('نرخ فروش')
      ).toHaveValue('')

      expect(
        screen.getByLabelText('اسعار اصلی')
      ).toHaveValue('0')

    })

  })


  it('rejects selling rate below buying rate', async () => {

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm('70.50', '70.25')

    await user.click(
      screen.getByRole('button', {
        name: 'ثبت نرخ',
      })
    )

    expect(
      await screen.findByText(
        'نرخ فروش نباید کمتر از نرخ خرید باشد.'
      )
    ).toBeInTheDocument()

    expect(mocks.mutateAsync).not.toHaveBeenCalled()

  })


  it('rejects identical currencies', async () => {

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm()

    await user.selectOptions(
      screen.getByLabelText('اسعار مقابل'),
      '1'
    )

    await user.click(
      screen.getByRole('button', {
        name: 'ثبت نرخ',
      })
    )

    expect(
      await screen.findByText(
        'اسعار اصلی و مقابل نباید یکسان باشند.'
      )
    ).toBeInTheDocument()

    expect(mocks.mutateAsync).not.toHaveBeenCalled()

  })


  it('shows an error when registration fails', async () => {

    mocks.mutateAsync.mockRejectedValue(
      new Error('Network error')
    )

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm()

    await user.click(
      screen.getByRole('button', {
        name: 'ثبت نرخ',
      })
    )

    expect(
      await screen.findByRole('alert')
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('نرخ خرید')
    ).toHaveValue('70.25')

  })


  it('disables submission while a request is pending', () => {

    mocks.useCreateExchangeRate.mockReturnValue({
      isPending: true,
      mutateAsync: mocks.mutateAsync,
    })

    render(<ExchangeRateForm darkMode={false} />)

    expect(
      screen.getByRole('button', {
        name: 'در حال ثبت...',
      })
    ).toBeDisabled()

  })


  it('clears the form manually', async () => {

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm()

    await user.click(
      screen.getByRole('button', {
        name: 'پاک کردن فورم',
      })
    )

    expect(
      screen.getByLabelText('نرخ خرید')
    ).toHaveValue('')

    expect(
      screen.getByLabelText('نرخ فروش')
    ).toHaveValue('')

    expect(mocks.mutateAsync).not.toHaveBeenCalled()

  })

})

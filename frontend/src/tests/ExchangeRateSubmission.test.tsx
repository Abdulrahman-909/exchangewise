import { changeAppLanguage } from '../i18n'

import {
  act,
  cleanup,
  render,
  screen,
  waitFor,
} from '@testing-library/react'

import userEvent from '@testing-library/user-event'

import {
  beforeEach,
  afterEach,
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

  beforeEach(async () => {

    await changeAppLanguage('fa')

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
            name_en: 'US Dollar',
            name_fa: 'دالر امریکایی',
          },
          {
            id: 2,
            code: 'AFN',
            name_en: 'Afghan Afghani',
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


  afterEach(async () => {

    cleanup()

    await changeAppLanguage('fa')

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



  it('preserves entered exchange rates during language switching', async () => {

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm(
      '70.12345678',
      '70.12345679'
    )

    await act(async () => {

      await changeAppLanguage('en')

    })

    expect(
      screen.getByLabelText('Base currency')
    ).toHaveValue('1')

    expect(
      screen.getByLabelText('Quote currency')
    ).toHaveValue('2')

    expect(
      screen.getByLabelText('Buying rate')
    ).toHaveValue('70.12345678')

    expect(
      screen.getByLabelText('Selling rate')
    ).toHaveValue('70.12345679')

    await user.click(
      screen.getByRole('button', {
        name: 'Register rate',
      })
    )

    await waitFor(() => {

      expect(mocks.mutateAsync).toHaveBeenCalledTimes(1)

      expect(mocks.mutateAsync).toHaveBeenCalledWith({
        base_currency: 1,
        quote_currency: 2,
        unit_quantity: 1,
        buy_rate: '70.12345678',
        sell_rate: '70.12345679',
        notes: '',
      })

    })

  })


  it('translates existing validation errors without resetting the form', async () => {

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm('71', '70')

    await user.click(
      screen.getByRole('button', {
        name: '\u062b\u0628\u062a \u0646\u0631\u062e',
      })
    )

    await act(async () => {

      await changeAppLanguage('en')

    })

    expect(
      await screen.findByText(
        'The selling rate must not be lower than the buying rate.'
      )
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('Buying rate')
    ).toHaveValue('71')

    expect(mocks.mutateAsync).not.toHaveBeenCalled()

  })


  it('preserves uncertain registration warnings during translation', async () => {

    mocks.mutateAsync.mockRejectedValue(
      new Error('Network error')
    )

    render(<ExchangeRateForm darkMode={false} />)

    const user = await fillForm()

    await user.click(
      screen.getByRole('button', {
        name: '\u062b\u0628\u062a \u0646\u0631\u062e',
      })
    )

    await screen.findByRole('alert')

    await act(async () => {

      await changeAppLanguage('en')

    })

    expect(
      screen.getByRole('alert')
    ).toHaveTextContent(
      'The registration outcome is uncertain. Check the current rates and rate history before trying again.'
    )

    expect(mocks.mutateAsync).toHaveBeenCalledTimes(1)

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

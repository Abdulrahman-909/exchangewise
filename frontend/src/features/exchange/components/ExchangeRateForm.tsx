import { useAppLanguage } from '../../../i18n'

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import axios from 'axios'

import {
  Save,
  LoaderCircle,
  AlertCircle,
  CheckCircle,
  PlusCircle,
} from 'lucide-react'

import { useAuth } from '../../../hooks/useAuth'

import {
  useCurrencies,
  useCreateExchangeRate,
} from '../../../hooks/useCurrencies'

import {
  exchangeRateSchema,
  type ExchangeRateFormValues,
} from '../schemas/exchangeRateSchema'


interface ExchangeRateFormProps {
  darkMode: boolean
}


const defaultValues: ExchangeRateFormValues = {
  base_currency: 0,
  quote_currency: 0,
  unit_quantity: 1,
  buy_rate: '',
  sell_rate: '',
  notes: '',
}


export default function ExchangeRateForm({
  darkMode,
}: ExchangeRateFormProps) {

  const { t, language } = useAppLanguage()

  const { user } = useAuth()

  const canCreate = Boolean(
    user?.is_active &&
    ['owner', 'manager'].includes(user.role)
  )

  const [success, setSuccess] = useState(false)

  const [submitError, setSubmitError] =
    useState<string | null>(null)

  const [currencyPage, setCurrencyPage] = useState(1)

  const currencyQuery = useCurrencies({
    is_active: true,
    ordering: 'code',
    page: currencyPage,
  })

  const createRate = useCreateExchangeRate()

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ExchangeRateFormValues>({
    resolver: zodResolver(exchangeRateSchema),
    defaultValues,
  })


  const currencies =
    currencyQuery.data?.results ?? []

  const busy =
    isSubmitting || createRate.isPending

  const inputClass = `
    w-full rounded-lg border px-4 py-3
    outline-none transition-colors
    focus:border-primary focus:ring-2
    focus:ring-primary/20
    ${
      darkMode
        ? 'border-slate-600 bg-slate-800 text-white'
        : 'border-slate-300 bg-white text-slate-900'
    }
  `

  const mutedClass = darkMode
    ? 'text-slate-400'
    : 'text-slate-500'

  const errorClass =
    'mt-1 text-sm text-red-500'


  async function onSubmit(
    values: ExchangeRateFormValues
  ) {

    if (!canCreate || createRate.isPending) return

    setSuccess(false)
    setSubmitError(null)

    try {

      await createRate.mutateAsync(values)

      reset(defaultValues)

      setSuccess(true)

    } catch (error) {

      const status = axios.isAxiosError(error)
        ? error.response?.status
        : undefined

      if (status === 401 || status === 403) {

        setSubmitError(
          'exchangeRate.permissionError'
        )

      } else if (status === 400) {

        setSubmitError(
          'exchangeRate.invalidData'
        )

      } else {

        setSubmitError(
          'exchangeRate.uncertainResult'
        )

      }

    }

  }


  if (!canCreate) return null


  return (

    <div className="space-y-5">

      <div className="flex items-center gap-3">

        <PlusCircle
          size={24}
          className="text-primary"
        />

        <h2 className="text-lg font-bold">
          {t('exchangeRate.registerNew')}
        </h2>

      </div>


      {success && (

        <div
          role="status"
          className="flex items-center gap-3 rounded-lg bg-emerald-500/10 p-4 text-emerald-600"
        >

          <CheckCircle size={20} />

          {t('exchangeRate.success')}

        </div>

      )}


      {submitError && (

        <div
          role="alert"
          className="flex items-center gap-3 rounded-lg bg-red-500/10 p-4 text-red-500"
        >

          <AlertCircle size={20} />

          {t(submitError)}

        </div>

      )}


      {currencyQuery.isLoading ? (

        <div role="status" className="flex items-center gap-3 py-8">

          <LoaderCircle
            className="animate-spin text-primary"
          />

          {t('exchangeRate.loadingCurrencies')}

        </div>

      ) : currencyQuery.isError ? (

        <div role="alert" className="space-y-3">

          <p className="text-red-500">
            {t('exchangeRate.currencyListError')}
          </p>

          <button
            type="button"
            onClick={() => void currencyQuery.refetch()}
            className="rounded-lg bg-primary px-4 py-2 text-white"
          >
            {t('exchangeRate.retry')}
          </button>

        </div>

      ) : (

        <form
          onSubmit={handleSubmit(onSubmit)}
          noValidate
          className="space-y-5"
        >

          <fieldset disabled={busy} className="space-y-5">

            <div className="grid grid-cols-1 gap-5 md:grid-cols-2">

              <div>

                <label
                  htmlFor="base_currency"
                  className="mb-2 block text-sm font-medium"
                >
                  {t('exchangeRate.baseCurrency')}
                </label>

                <select
                  id="base_currency"
                  className={inputClass}
                  {...register('base_currency', {
                    valueAsNumber: true,
                  })}
                >

                  <option value={0}>
                    {t('exchangeRate.selectBaseCurrency')}
                  </option>

                  {currencies.map((currency) => (

                    <option
                      key={currency.id}
                      value={currency.id}
                    >
                      {currency.code} - {language === 'fa' ? (currency.name_fa || currency.name_en) : (currency.name_en || currency.name_fa)}
                    </option>

                  ))}

                </select>

                {errors.base_currency && (
                  <p className={errorClass}>
                    {t(errors.base_currency.message ?? 'exchangeRate.validation.invalid', { defaultValue: t('exchangeRate.validation.invalid') })}
                  </p>
                )}

              </div>


              <div>

                <label
                  htmlFor="quote_currency"
                  className="mb-2 block text-sm font-medium"
                >
                  {t('exchangeRate.quoteCurrency')}
                </label>

                <select
                  id="quote_currency"
                  className={inputClass}
                  {...register('quote_currency', {
                    valueAsNumber: true,
                  })}
                >

                  <option value={0}>
                    {t('exchangeRate.selectQuoteCurrency')}
                  </option>

                  {currencies.map((currency) => (

                    <option
                      key={currency.id}
                      value={currency.id}
                    >
                      {currency.code} - {language === 'fa' ? (currency.name_fa || currency.name_en) : (currency.name_en || currency.name_fa)}
                    </option>

                  ))}

                </select>

                {errors.quote_currency && (
                  <p className={errorClass}>
                    {t(errors.quote_currency.message ?? 'exchangeRate.validation.invalid', { defaultValue: t('exchangeRate.validation.invalid') })}
                  </p>
                )}

              </div>

            </div>


            {(currencyQuery.data?.next ||
              currencyQuery.data?.previous) && (

              <div className="flex items-center gap-4">

                <button
                  type="button"
                  disabled={!currencyQuery.data?.previous}
                  onClick={() => {
                    reset(defaultValues)
                    setCurrencyPage((page) => page - 1)
                  }}
                  className="text-sm text-primary disabled:opacity-40"
                >
                  {t('exchangeRate.previousCurrencies')}
                </button>

                <span className={mutedClass}>
                  {t('exchangeRate.page', { page: currencyPage })}
                </span>

                <button
                  type="button"
                  disabled={!currencyQuery.data?.next}
                  onClick={() => {
                    reset(defaultValues)
                    setCurrencyPage((page) => page + 1)
                  }}
                  className="text-sm text-primary disabled:opacity-40"
                >
                  {t('exchangeRate.nextCurrencies')}
                </button>

              </div>

            )}


            <div>

              <label
                htmlFor="unit_quantity"
                className="mb-2 block text-sm font-medium"
              >
                {t('exchangeRate.unitQuantity')}
              </label>

              <input
                id="unit_quantity"
                type="number"
                min={1}
                step={1}
                dir="ltr"
                className={inputClass}
                {...register('unit_quantity', {
                  valueAsNumber: true,
                })}
              />

              {errors.unit_quantity && (
                <p className={errorClass}>
                  {t(errors.unit_quantity.message ?? 'exchangeRate.validation.invalid', { defaultValue: t('exchangeRate.validation.invalid') })}
                </p>
              )}

              <p className={`mt-2 text-xs ${mutedClass}`}>
                {t('exchangeRate.unitExplanation')}
              </p>

            </div>


            <div className="grid grid-cols-1 gap-5 md:grid-cols-2">

              <div>

                <label
                  htmlFor="buy_rate"
                  className="mb-2 block text-sm font-medium text-emerald-600"
                >
                  {t('exchangeRate.buyRate')}
                </label>

                <input
                  id="buy_rate"
                  type="text"
                  inputMode="decimal"
                  dir="ltr"
                  placeholder="0.00"
                  className={inputClass}
                  {...register('buy_rate')}
                />

                {errors.buy_rate && (
                  <p className={errorClass}>
                    {t(errors.buy_rate.message ?? 'exchangeRate.validation.invalid', { defaultValue: t('exchangeRate.validation.invalid') })}
                  </p>
                )}

              </div>


              <div>

                <label
                  htmlFor="sell_rate"
                  className="mb-2 block text-sm font-medium text-red-500"
                >
                  {t('exchangeRate.sellRate')}
                </label>

                <input
                  id="sell_rate"
                  type="text"
                  inputMode="decimal"
                  dir="ltr"
                  placeholder="0.00"
                  className={inputClass}
                  {...register('sell_rate')}
                />

                {errors.sell_rate && (
                  <p className={errorClass}>
                    {t(errors.sell_rate.message ?? 'exchangeRate.validation.invalid', { defaultValue: t('exchangeRate.validation.invalid') })}
                  </p>
                )}

              </div>

            </div>


            <div>

              <label
                htmlFor="notes"
                className="mb-2 block text-sm font-medium"
              >
                {t('exchangeRate.optionalNotes')}
              </label>

              <textarea
                id="notes"
                rows={3}
                maxLength={1000}
                className={inputClass}
                placeholder={t('exchangeRate.notesPlaceholder')}
                {...register('notes')}
              />

              {errors.notes && (
                <p className={errorClass}>
                  {t(errors.notes.message ?? 'exchangeRate.validation.invalid', { defaultValue: t('exchangeRate.validation.invalid') })}
                </p>
              )}

            </div>


            <div className="flex flex-wrap items-center gap-3">

              <button
                type="submit"
                disabled={busy || currencies.length < 2}
                className="flex items-center gap-2 rounded-lg bg-primary px-6 py-3 font-medium text-white hover:bg-primary-dark disabled:opacity-50"
              >

                {busy ? (

                  <LoaderCircle
                    size={18}
                    className="animate-spin"
                  />

                ) : (

                  <Save size={18} />

                )}

                {busy ? t('exchangeRate.submitting') : t('exchangeRate.submit')}

              </button>


              <button
                type="button"
                onClick={() => {
                  reset(defaultValues)
                  setSuccess(false)
                  setSubmitError(null)
                }}
                className="rounded-lg border border-slate-400 px-6 py-3"
              >
                {t('exchangeRate.clearForm')}
              </button>

            </div>

          </fieldset>

        </form>

      )}

    </div>

  )

}

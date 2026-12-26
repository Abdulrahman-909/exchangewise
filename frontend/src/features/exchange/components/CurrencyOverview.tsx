import { useAppLanguage } from '../../../i18n'

import { useState } from 'react'

import {
  LoaderCircle,
  AlertCircle,
  RefreshCw,
  Wallet,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'

import { useCurrencies } from '../../../hooks/useCurrencies'

import CurrencyCard from './CurrencyCard'


interface CurrencyOverviewProps {

  darkMode: boolean

}


export default function CurrencyOverview({
  darkMode,
}: CurrencyOverviewProps) {

  const { t, direction } = useAppLanguage()

  const [page, setPage] = useState(1)

  const {
    data,
    isLoading,
    isError,
    isFetching,
    refetch,
  } = useCurrencies({
    ordering: 'code',
    page,
  })


  const mutedClass = darkMode
    ? 'text-slate-400'
    : 'text-slate-500'

  const currencies = data?.results ?? []


  if (isLoading) {

    return (

      <div
        role="status"
        className="flex min-h-48 flex-col items-center justify-center gap-3"
      >

        <LoaderCircle
          size={32}
          className="animate-spin text-primary"
        />

        <p className={mutedClass}>
          {t('exchangeRate.loadingCurrencies')}
        </p>

      </div>

    )

  }


  if (isError) {

    return (

      <div
        role="alert"
        className="flex min-h-48 flex-col items-center justify-center gap-4"
      >

        <AlertCircle
          size={32}
          className="text-red-500"
        />

        <p className="font-medium text-red-500">
          {t('exchangeRate.currencyLoadError')}
        </p>

        <button
          type="button"
          onClick={() => void refetch()}
          disabled={isFetching}
          className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm text-white disabled:opacity-50"
        >

          <RefreshCw
            size={16}
            className={isFetching ? 'animate-spin' : ''}
          />

          {t('exchangeRate.retry')}

        </button>

      </div>

    )

  }


  if (currencies.length === 0) {

    return (

      <div className="flex min-h-48 flex-col items-center justify-center gap-3">

        <Wallet
          size={36}
          className={mutedClass}
        />

        <p className={mutedClass}>
          {t('exchangeRate.noCurrencies')}
        </p>

      </div>

    )

  }


  return (

    <div className="mt-5 space-y-5">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <p className={`text-sm ${mutedClass}`}>

          {t('exchangeRate.currencyCount', { count: data?.count ?? 0 })}

        </p>

        <button
          type="button"
          onClick={() => void refetch()}
          disabled={isFetching}
          className="flex items-center gap-2 rounded-lg border border-primary/30 px-3 py-2 text-sm text-primary hover:bg-primary/10 disabled:opacity-50"
        >

          <RefreshCw
            size={16}
            className={isFetching ? 'animate-spin' : ''}
          />

          {t('exchangeRate.refresh')}

        </button>

      </div>


      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {currencies.map((currency) => (

          <CurrencyCard
            key={currency.id}
            currency={currency}
            darkMode={darkMode}
          />

        ))}

      </div>


      {(data?.next || data?.previous) && (

        <div className="flex items-center justify-center gap-4">

          <button
            type="button"
            disabled={!data?.previous || isFetching}
            onClick={() => setPage((previous) => previous - 1)}
            className="flex items-center gap-1 rounded-lg border border-primary/30 px-3 py-2 text-sm text-primary disabled:opacity-40"
          >

            <ChevronRight size={16} className={direction === 'ltr' ? 'rotate-180' : undefined} />

            {t('exchangeRate.previous')}

          </button>

          <span className={`text-sm ${mutedClass}`}>

            {t('exchangeRate.page', { page: page })}

          </span>

          <button
            type="button"
            disabled={!data?.next || isFetching}
            onClick={() => setPage((previous) => previous + 1)}
            className="flex items-center gap-1 rounded-lg border border-primary/30 px-3 py-2 text-sm text-primary disabled:opacity-40"
          >

            {t('exchangeRate.next')}

            <ChevronLeft size={16} className={direction === 'ltr' ? 'rotate-180' : undefined} />

          </button>

        </div>

      )}

    </div>

  )

}

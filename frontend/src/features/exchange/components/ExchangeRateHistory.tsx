import { useLocalizedFormatting } from '../../../i18n/useLocalizedFormatting'

import { useState } from 'react'

import {
  History,
  LoaderCircle,
  AlertCircle,
  RefreshCw,
  Search,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'

import { useExchangeRates } from '../../../hooks/useCurrencies'


interface ExchangeRateHistoryProps {
  darkMode: boolean
}


function formatRate(value: string): string {

  return value.includes('.')
    ? value.replace(/0+$/, '').replace(/\.$/, '')
    : value

}




export default function ExchangeRateHistory({
  darkMode,
}: ExchangeRateHistoryProps) {

  const { t, direction, dateTime } = useLocalizedFormatting()

  const [page, setPage] = useState(1)

  const [search, setSearch] = useState('')

  const [searchQuery, setSearchQuery] = useState('')

  const {
    data,
    isLoading,
    isError,
    isFetching,
    refetch,
  } = useExchangeRates({
    page,
    search: searchQuery || undefined,
  })

  const rates = data?.results ?? []

  const mutedClass = darkMode
    ? 'text-slate-400'
    : 'text-slate-500'

  const borderClass = darkMode
    ? 'border-slate-700'
    : 'border-slate-200'

  const headerClass = darkMode
    ? 'bg-slate-800'
    : 'bg-slate-50'


  return (

    <div className="space-y-5">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <span className={`text-sm ${mutedClass}`}>

          {t('exchangeRate.historyCount', { count: data?.count ?? 0 })}

        </span>

        <button
          type="button"
          onClick={() => void refetch()}
          disabled={isFetching}
          className="flex items-center gap-2 rounded-lg border border-primary/30 px-3 py-2 text-primary disabled:opacity-50"
        >

          <RefreshCw
            size={16}
            className={isFetching ? 'animate-spin' : ''}
          />

          {t('exchangeRate.refresh')}

        </button>

      </div>


      <form
        className="flex flex-wrap items-center gap-3"
        onSubmit={(event) => {
          event.preventDefault()
          setPage(1)
          setSearchQuery(search.trim())
        }}
      >

        <div className="relative min-w-0 flex-1">

          <Search
            size={18}
            className={`absolute start-3 top-3 ${mutedClass}`}
          />

          <input
            type="search"
            aria-label={t('exchangeRate.searchHistory')}
            value={search}
            onChange={(event) => {
              setSearch(event.target.value)
            }}
            placeholder={t('exchangeRate.searchPlaceholder')}
            className={`w-full rounded-lg border py-3 ps-10 pe-4 outline-none focus:border-primary ${
              darkMode
                ? 'border-slate-700 bg-slate-800'
                : 'border-slate-200 bg-white'
            }`}
          />

        </div>

        <button
          type="submit"
          className="rounded-lg bg-primary px-5 py-3 text-white"
        >

          {t('exchangeRate.search')}

        </button>

        {searchQuery && (

          <button
            type="button"
            onClick={() => {
              setSearch('')
              setSearchQuery('')
              setPage(1)
            }}
            className="rounded-lg border border-slate-400 px-4 py-3"
          >

            {t('exchangeRate.clear')}

          </button>

        )}

      </form>


      {isLoading ? (

        <div
          role="status"
          className="flex items-center justify-center gap-3 py-12"
        >

          <LoaderCircle
            className="animate-spin text-primary"
          />

          {t('exchangeRate.loadingHistory')}

        </div>

      ) : isError ? (

        <div
          role="alert"
          className="space-y-3 py-10 text-center"
        >

          <AlertCircle
            size={32}
            className="mx-auto text-red-500"
          />

          <p className="text-red-500">

            {t('exchangeRate.historyError')}

          </p>

          <button
            type="button"
            onClick={() => void refetch()}
            className="rounded-lg bg-primary px-4 py-2 text-white"
          >

            {t('exchangeRate.retry')}

          </button>

        </div>

      ) : rates.length === 0 ? (

        <div className={`space-y-3 py-12 text-center ${mutedClass}`}>

          <History size={36} className="mx-auto" />

          <p>

            {t('exchangeRate.noHistory')}

          </p>

        </div>

      ) : (

        <div className={`overflow-x-auto rounded-xl border ${borderClass}`}>

          <table className="w-full whitespace-nowrap text-sm">

            <thead className={headerClass}>

              <tr>

                {[
                  t('exchangeRate.currencyPair'),
                  t('exchangeRate.unit'),
                  t('exchangeRate.buyRate'),
                  t('exchangeRate.sellRate'),
                  t('exchangeRate.effectiveAt'),
                  t('exchangeRate.createdBy'),
                  t('exchangeRate.notes'),
                ].map((heading) => (

                  <th
                    key={heading}
                    scope="col"
                    className="px-4 py-4 text-start font-semibold"
                  >

                    {heading}

                  </th>

                ))}

              </tr>

            </thead>


            <tbody>

              {rates.map((rate) => (

                <tr
                  key={rate.id}
                  className={`border-t ${borderClass} ${
                    darkMode
                      ? 'hover:bg-slate-800'
                      : 'hover:bg-slate-50'
                  }`}
                >

                  <td className="px-4 py-4 font-bold">

                    <span dir="ltr">

                      {rate.base_currency_code}
                      {' / '}
                      {rate.quote_currency_code}

                    </span>

                  </td>


                  <td className="px-4 py-4">

                    <span dir="ltr">

                      {rate.unit_quantity}
                      {' '}
                      {rate.base_currency_code}

                    </span>

                  </td>


                  <td className="px-4 py-4 font-semibold text-emerald-600">

                    <span dir="ltr">

                      {formatRate(rate.buy_rate)}
                      {' '}
                      {rate.quote_currency_code}

                    </span>

                  </td>


                  <td className="px-4 py-4 font-semibold text-red-500">

                    <span dir="ltr">

                      {formatRate(rate.sell_rate)}
                      {' '}
                      {rate.quote_currency_code}

                    </span>

                  </td>


                  <td className={`px-4 py-4 ${mutedClass}`}>

                    {dateTime(rate.effective_at)}

                  </td>


                  <td className="px-4 py-4">

                    {rate.created_by_username}

                  </td>


                  <td className="max-w-64 whitespace-normal break-words px-4 py-4">

                    {rate.notes || '-'}

                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      )}


      {!isError &&
        (data?.next || data?.previous) && (

        <div className="flex items-center justify-center gap-4">

          <button
            type="button"
            disabled={!data.previous || isFetching}
            onClick={() => setPage((previous) => previous - 1)}
            className="flex items-center gap-1 rounded-lg border border-primary/30 px-3 py-2 text-primary disabled:opacity-40"
          >

            <ChevronRight size={16} className={direction === 'ltr' ? 'rotate-180' : undefined} />

            {t('exchangeRate.previous')}

          </button>


          <span className={mutedClass}>

            {t('exchangeRate.page', { page: page })}

          </span>


          <button
            type="button"
            disabled={!data.next || isFetching}
            onClick={() => setPage((previous) => previous + 1)}
            className="flex items-center gap-1 rounded-lg border border-primary/30 px-3 py-2 text-primary disabled:opacity-40"
          >

            {t('exchangeRate.next')}

            <ChevronLeft size={16} className={direction === 'ltr' ? 'rotate-180' : undefined} />

          </button>

        </div>

      )}

    </div>

  )

}

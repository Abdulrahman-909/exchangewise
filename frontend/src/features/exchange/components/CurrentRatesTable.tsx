import { useState } from 'react'

import {
  LoaderCircle,
  AlertCircle,
  RefreshCw,
  ChartNoAxesCombined,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'

import { useCurrentRates } from '../../../hooks/useCurrencies'


interface CurrentRatesTableProps {
  darkMode: boolean
}


function formatRate(value: string): string {

  return value.includes('.')
    ? value.replace(/0+$/, '').replace(/\.$/, '')
    : value

}


function formatDate(value: string): string {

  return new Intl.DateTimeFormat('fa-AF-u-ca-persian', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Asia/Kabul',
  }).format(new Date(value))

}


export default function CurrentRatesTable({
  darkMode,
}: CurrentRatesTableProps) {

  const [page, setPage] = useState(1)

  const {
    data,
    isLoading,
    isError,
    isFetching,
    refetch,
  } = useCurrentRates({ page })


  const rates = data?.results ?? []

  const mutedClass = darkMode
    ? 'text-slate-400'
    : 'text-slate-500'

  const borderClass = darkMode
    ? 'border-slate-700'
    : 'border-slate-200'

  const headerClass = darkMode
    ? 'bg-slate-800 text-slate-300'
    : 'bg-slate-50 text-slate-600'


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
          در حال دریافت نرخ‌های اسعار...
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

        <p className="text-red-500">
          دریافت نرخ‌های اسعار موفق نشد.
        </p>

        <button
          type="button"
          onClick={() => void refetch()}
          disabled={isFetching}
          className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-white disabled:opacity-50"
        >
          <RefreshCw size={16} />

          تلاش دوباره
        </button>
      </div>
    )

  }


  return (

    <div className="mt-5 space-y-5">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <p className={`text-sm ${mutedClass}`}>
          تعداد نرخ‌های فعلی: {data?.count ?? 0}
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

          تازه‌سازی
        </button>

      </div>


      {rates.length === 0 ? (

        <div className="flex min-h-48 flex-col items-center justify-center gap-3">

          <ChartNoAxesCombined
            size={40}
            className={mutedClass}
          />

          <h3 className="font-bold">
            هنوز هیچ نرخی ثبت نشده است.
          </h3>

          <p className={`text-sm ${mutedClass}`}>
            پس از ثبت نرخ جدید، معلومات در این بخش نمایش داده می‌شود.
          </p>

        </div>

      ) : (

        <div
          className={`overflow-x-auto rounded-xl border ${borderClass}`}
        >

          <table className="w-full whitespace-nowrap text-right text-sm">

            <thead className={headerClass}>

              <tr>
                <th scope="col" className="p-4">جفت اسعار</th>
                <th scope="col" className="p-4">واحد</th>
                <th scope="col" className="p-4">نرخ خرید</th>
                <th scope="col" className="p-4">نرخ فروش</th>
                <th scope="col" className="p-4">زمان نرخ</th>
                <th scope="col" className="p-4">ثبت کننده</th>
              </tr>

            </thead>

            <tbody>

              {rates.map((rate) => (

                <tr
                  key={rate.id}
                  className={`border-t ${borderClass}`}
                >

                  <td className="p-4 font-bold">
                    <span dir="ltr" className="inline-block">
                      {rate.base_currency_code} / {rate.quote_currency_code}
                    </span>
                  </td>

                  <td className="p-4">
                    <span dir="ltr" className="inline-block">
                      {rate.unit_quantity} {rate.base_currency_code}
                    </span>
                  </td>

                  <td className="p-4 font-bold text-emerald-600">
                    <span dir="ltr" className="inline-block">
                      {formatRate(rate.buy_rate)} {rate.quote_currency_code}
                    </span>
                  </td>

                  <td className="p-4 font-bold text-red-500">
                    <span dir="ltr" className="inline-block">
                      {formatRate(rate.sell_rate)} {rate.quote_currency_code}
                    </span>
                  </td>

                  <td className={`p-4 ${mutedClass}`}>
                    {formatDate(rate.effective_at)}
                  </td>

                  <td className={`p-4 ${mutedClass}`}>
                    {rate.created_by_username}
                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      )}


      {(data?.next || data?.previous) && (

        <div className="flex items-center justify-center gap-4">

          <button
            type="button"
            disabled={!data?.previous || isFetching}
            onClick={() => setPage((previous) => previous - 1)}
            className="flex items-center gap-1 rounded-lg border border-primary/30 px-3 py-2 text-primary disabled:opacity-40"
          >
            <ChevronRight size={16} />
            قبلی
          </button>

          <span className={mutedClass}>
            صفحه {page}
          </span>

          <button
            type="button"
            disabled={!data?.next || isFetching}
            onClick={() => setPage((previous) => previous + 1)}
            className="flex items-center gap-1 rounded-lg border border-primary/30 px-3 py-2 text-primary disabled:opacity-40"
          >
            بعدی
            <ChevronLeft size={16} />
          </button>

        </div>

      )}

    </div>

  )

}

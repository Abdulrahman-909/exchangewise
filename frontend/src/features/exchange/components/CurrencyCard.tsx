import { useAppLanguage } from '../../../i18n'

import type { Currency } from '../../../types/currency'

import {
  CheckCircle,
  CircleMinus,
} from 'lucide-react'


interface CurrencyCardProps {

  currency: Currency

  darkMode: boolean

}


export default function CurrencyCard({
  currency,
  darkMode,
}: CurrencyCardProps) {

  const { t, language } = useAppLanguage()

  const panelClass = darkMode
    ? 'border-slate-700 bg-slate-800'
    : 'border-slate-200 bg-white'

  const mutedClass = darkMode
    ? 'text-slate-400'
    : 'text-slate-500'


  return (

    <article
      className={`
        rounded-xl border p-5
        transition-shadow hover:shadow-md
        ${panelClass}
      `}
    >

      <div className="flex items-center justify-between">

        <div
          dir="ltr"
          className="flex h-12 min-w-12 items-center justify-center rounded-xl bg-primary/10 px-2 text-xl font-bold text-primary"
        >

          {currency.symbol || currency.code}

        </div>

        <span
          dir="ltr"
          className="text-lg font-bold"
        >

          {currency.code}

        </span>

      </div>


      <div className="mt-5">

        <h3 className="text-lg font-bold">

          {language === 'fa' ? (currency.name_fa || currency.name_en) : (currency.name_en || currency.name_fa)}

        </h3>

      </div>


      <div
        className={`
          mt-5 flex flex-wrap items-center
          justify-between gap-2 border-t pt-4
          ${
            darkMode
              ? 'border-slate-700'
              : 'border-slate-200'
          }
        `}
      >

        <div
          className={`
            flex items-center gap-2 text-sm font-medium
            ${
              currency.is_active
                ? 'text-emerald-600'
                : mutedClass
            }
          `}
        >

          {currency.is_active ? (

            <CheckCircle size={16} />

          ) : (

            <CircleMinus size={16} />

          )}

          {currency.is_active ? t('exchangeRate.active') : t('exchangeRate.inactive')}

        </div>


        <span className={`text-xs ${mutedClass}`}>

          {t('exchangeRate.decimals', { count: currency.decimal_places })}

        </span>

      </div>

    </article>

  )

}

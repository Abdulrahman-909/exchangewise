import { useAppLanguage } from '../../i18n'

import ExchangeTransactionForm from './components/ExchangeTransactionForm'
import ExchangeTransactionHistory from './components/ExchangeTransactionHistory'
import ExchangeRateHistory from './components/ExchangeRateHistory'
import ExchangeRateForm from './components/ExchangeRateForm'
import { useAuth } from '../../hooks/useAuth'
import CurrentRatesTable from './components/CurrentRatesTable'
import CurrencyOverview from './components/CurrencyOverview'

import { useOutletContext } from 'react-router-dom'

import {
  ArrowLeftRight,
  Wallet,
  ChartNoAxesCombined,
  History,
} from 'lucide-react'


interface LayoutContext {
  darkMode: boolean
  pageTitle: string
}


export default function ExchangePage() {

  const { t } = useAppLanguage()

  const { darkMode } =
    useOutletContext<LayoutContext>()

  const { user } = useAuth()

  const canCreateRate = Boolean(
    user?.is_active &&
    ['owner', 'manager'].includes(user.role)
  )

  const panelClass = darkMode
    ? 'border-slate-700 bg-slate-900'
    : 'border-slate-200 bg-white'

  const mutedClass = darkMode
    ? 'text-slate-400'
    : 'text-slate-500'


  return (

    <div className="space-y-6">

      <section
        className={`rounded-2xl border p-6 ${panelClass}`}
      >

        <div className="flex items-center gap-4">

          <div className="rounded-xl bg-primary/10 p-4 text-primary">

            <ArrowLeftRight size={28} />

          </div>

          <div>

            <h1 className="text-2xl font-bold">
              {t('exchangeRate.title')}
            </h1>

            <p className={`mt-2 ${mutedClass}`}>
              {t('exchangeRate.description')}
            </p>

          </div>

        </div>

      </section>


      <section
        className={`rounded-2xl border p-6 ${panelClass}`}
      >

        <div className="flex items-center gap-3">

          <Wallet size={24} className="text-primary" />

          <h2 className="text-lg font-bold">
            {t('exchangeRate.registeredCurrencies')}
          </h2>

        </div>

        <CurrencyOverview darkMode={darkMode} />

      </section>

      {canCreateRate && (
        <section
          className={`rounded-2xl border p-6 ${panelClass}`}
        >
          <ExchangeTransactionForm darkMode={darkMode} />
        </section>
      )}

      <section
        className={`rounded-2xl border p-6 ${panelClass}`}
      >
        <ExchangeTransactionHistory darkMode={darkMode} />
      </section>





      {canCreateRate && (
        <section
          className={`rounded-2xl border p-6 ${panelClass}`}
        >
          <ExchangeRateForm darkMode={darkMode} />
        </section>
      )}

<section
        className={`rounded-2xl border p-6 ${panelClass}`}
      >

        <div className="flex items-center gap-3">

          <ChartNoAxesCombined
            size={24}
            className="text-primary"
          />

          <h2 className="text-lg font-bold">
            {t('exchangeRate.currentRates')}
          </h2>

        </div>

        <CurrentRatesTable darkMode={darkMode} />

      </section>


      <section
        className={`rounded-2xl border p-6 ${panelClass}`}
      >

        <div className="flex items-center gap-3">

          <History size={24} className="text-primary" />

          <h2 className="text-lg font-bold">
            {t('exchangeRate.rateHistory')}
          </h2>

        </div>

        <ExchangeRateHistory darkMode={darkMode} />

      </section>

    </div>

  )

}


import { useNavigate } from 'react-router-dom'

import {
  ShieldAlert,
  LayoutDashboard,
  ArrowRight,
} from 'lucide-react'


export default function AccessDeniedPage() {

  const navigate = useNavigate()

  return (

    <div
      dir="rtl"
      className="flex min-h-screen items-center justify-center bg-slate-100 p-6"
    >

      <div className="w-full max-w-lg rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">

        <div className="mx-auto mb-6 flex h-24 w-24 items-center justify-center rounded-full bg-red-50 text-red-500">

          <ShieldAlert size={48} />

        </div>


        <p className="mb-3 text-sm font-bold text-red-500">

          403 — Access Denied

        </p>


        <h1 className="mb-4 text-3xl font-bold text-slate-900">

          دسترسی غیرمجاز

        </h1>


        <p className="mb-8 leading-8 text-slate-500">

          شما اجازه دسترسی به این بخش از سیستم را ندارید.
          در صورت نیاز، با مدیر سیستم تماس بگیرید.

        </p>


        <button
          type="button"
          onClick={() => navigate('/', { replace: true })}
          className="flex w-full items-center justify-center gap-3 rounded-xl bg-primary px-6 py-4 font-medium text-white transition hover:bg-primary-dark"
        >

          <LayoutDashboard size={20} />

          بازگشت به داشبورد

          <ArrowRight size={18} />

        </button>


        <p className="mt-8 text-xs text-slate-400">

          ExchangeWise — سیستم مدیریت صرافی

        </p>

      </div>

    </div>

  )

}


import { useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import axios from 'axios'

import {
  ArrowLeftRight,
  ShieldCheck,
  Wallet,
  Network,
  UserRound,
  LockKeyhole,
  Eye,
  EyeOff,
  LoaderCircle,
  AlertCircle,
} from 'lucide-react'

import { useAuth } from '../../hooks/useAuth'


export default function LoginPage() {

  const { login, isAuthenticated, isLoading } = useAuth()

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')


  const handleSubmit = async (
    event: FormEvent<HTMLFormElement>
  ) => {

    event.preventDefault()

    if (isSubmitting) return

    setError('')
    setIsSubmitting(true)

    try {

      await login({
        username: username.trim(),
        password,
      })

    } catch (error: unknown) {

      if (axios.isAxiosError(error)) {

        const status = error.response?.status

        if (status === 429) {
          setError(
            'تعداد تلاش‌ها زیاد است. لطفاً کمی بعد دوباره تلاش کنید.'
          )
        } else if (status === 400 || status === 401) {
          setError('نام کاربری یا رمز عبور اشتباه است.')
        } else if (status === 403) {
          setError(
            'درخواست ورود تایید نشد. لطفاً دوباره تلاش کنید.'
          )
        } else {
          setError('ارتباط با سرور برقرار نشد.')
        }

      } else {

        setError('خطایی رخ داده است. دوباره تلاش کنید.')

      }

    } finally {

      setIsSubmitting(false)

    }

  }


  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <LoaderCircle
          className="animate-spin text-teal-600"
          size={36}
          aria-label="در حال بررسی حساب کاربری"
        />
      </div>
    )
  }


  if (isAuthenticated) {
    return <Navigate to="/" replace />
  }


  return (

    <div
      dir="rtl"
      className="min-h-screen grid lg:grid-cols-2 bg-slate-50"
    >

      {/* Branding section */}

      <section className="hidden lg:flex flex-col justify-center bg-slate-900 text-white p-16">

        <div className="max-w-lg mx-auto w-full">

          <div className="w-20 h-20 rounded-2xl bg-teal-600 flex items-center justify-center mb-8">
            <ArrowLeftRight size={42} />
          </div>

          <h1
            dir="ltr"
            className="text-5xl font-bold text-right mb-4"
          >
            ExchangeWise
          </h1>

          <p className="text-xl text-slate-300 mb-12">
            سیستم جامع مدیریت صرافی
          </p>

          <div className="space-y-7">

            <div className="flex items-center gap-4">
              <ShieldCheck className="text-teal-400" size={28} />
              <span>مدیریت مصون معاملات مالی</span>
            </div>

            <div className="flex items-center gap-4">
              <Wallet className="text-teal-400" size={28} />
              <span>مدیریت خزانه و تبادله اسعار</span>
            </div>

            <div className="flex items-center gap-4">
              <Network className="text-teal-400" size={28} />
              <span>فعالیت در شبکه محلی بدون انترنت</span>
            </div>

          </div>

          <div className="mt-16 border-t border-slate-700 pt-6 text-sm text-slate-400">
            ExchangeWise — نسخه آزمایشی
          </div>

        </div>

      </section>


      {/* Login section */}

      <main className="flex items-center justify-center p-6 sm:p-12">

        <div className="w-full max-w-md">

          <div className="text-center mb-10">

            <div className="mx-auto w-16 h-16 rounded-2xl bg-teal-100 text-teal-700 flex items-center justify-center mb-5">
              <LockKeyhole size={30} />
            </div>

            <h2 className="text-3xl font-bold text-slate-900">
              خوش آمدید
            </h2>

            <p className="mt-3 text-slate-500">
              برای ادامه وارد حساب کاربری خود شوید.
            </p>

          </div>


          <form
            onSubmit={handleSubmit}
            className="space-y-6"
          >

            {error && (
              <div
                role="alert"
                className="flex items-center gap-3 rounded-xl bg-red-50 border border-red-200 p-4 text-sm text-red-700"
              >
                <AlertCircle size={20} className="shrink-0" />
                <span>{error}</span>
              </div>
            )}


            <div>

              <label
                htmlFor="username"
                className="block text-sm font-medium text-slate-700 mb-2"
              >
                نام کاربری
              </label>

              <div className="relative">

                <UserRound
                  size={20}
                  className="absolute right-4 top-4 text-slate-400"
                />

                <input
                  id="username"
                  type="text"
                  value={username}
                  onChange={(event) =>
                    setUsername(event.target.value)
                  }
                  autoComplete="username"
                  placeholder="نام کاربری"
                  required
                  disabled={isSubmitting}
                  className="w-full rounded-xl border border-slate-300 bg-white py-4 pr-12 pl-4 outline-none focus:border-teal-500 focus:ring-2 focus:ring-teal-100"
                />

              </div>

            </div>


            <div>

              <label
                htmlFor="password"
                className="block text-sm font-medium text-slate-700 mb-2"
              >
                رمز عبور
              </label>

              <div className="relative">

                <LockKeyhole
                  size={20}
                  className="absolute right-4 top-4 text-slate-400"
                />

                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(event) =>
                    setPassword(event.target.value)
                  }
                  autoComplete="current-password"
                  placeholder="رمز عبور"
                  required
                  disabled={isSubmitting}
                  className="w-full rounded-xl border border-slate-300 bg-white py-4 pr-12 pl-12 outline-none focus:border-teal-500 focus:ring-2 focus:ring-teal-100"
                />

                <button
                  type="button"
                  onClick={() =>
                    setShowPassword(!showPassword)
                  }
                  aria-label={
                    showPassword
                      ? 'پنهان کردن رمز عبور'
                      : 'نمایش رمز عبور'
                  }
                  className="absolute left-4 top-4 text-slate-400 hover:text-slate-700"
                >
                  {showPassword
                    ? <EyeOff size={20} />
                    : <Eye size={20} />
                  }
                </button>

              </div>

            </div>


            <button
              type="submit"
              disabled={
                isSubmitting ||
                !username.trim() ||
                !password
              }
              className="w-full rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-4 flex items-center justify-center gap-3 transition-colors"
            >

              {isSubmitting && (
                <LoaderCircle
                  size={20}
                  className="animate-spin"
                />
              )}

              {isSubmitting
                ? 'در حال ورود...'
                : 'ورود به سیستم'
              }

            </button>

          </form>


          <p className="text-center text-sm text-slate-400 mt-10">
            ExchangeWise — سیستم مدیریت صرافی
          </p>

        </div>

      </main>

    </div>

  )

}

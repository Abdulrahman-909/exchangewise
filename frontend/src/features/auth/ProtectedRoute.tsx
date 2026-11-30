
import {
  Navigate,
  Outlet,
  useLocation,
} from 'react-router-dom'

import {
  LoaderCircle,
  AlertCircle,
  RefreshCw,
} from 'lucide-react'

import { useAuth } from '../../hooks/useAuth'

import {
  canAccessModule,
  modulePermissions,
} from '../../lib/permissions'

import type { ModuleId } from '../../lib/permissions'

import AccessDeniedPage from './AccessDeniedPage'


export default function ProtectedRoute() {

  const {
    user,
    isAuthenticated,
    isLoading,
    sessionError,
    refreshUser,
  } = useAuth()

  const location = useLocation()


  if (isLoading) {

    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50 gap-4">

        <LoaderCircle
          size={40}
          className="animate-spin text-teal-600"
        />

        <p className="text-slate-500">
          در حال بررسی حساب کاربری...
        </p>

      </div>
    )

  }


  if (sessionError) {

    return (
      <div
        dir="rtl"
        className="min-h-screen flex items-center justify-center bg-slate-50 p-6"
      >

        <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl p-8 text-center shadow-sm">

          <AlertCircle
            size={48}
            className="mx-auto text-red-500 mb-5"
          />

          <h2 className="text-xl font-bold text-slate-900 mb-3">
            خطا در اتصال به سرور
          </h2>

          <p className="text-slate-500 mb-6">
            {sessionError}
          </p>

          <button
            type="button"
            onClick={() => void refreshUser()}
            className="w-full flex items-center justify-center gap-3 bg-teal-600 hover:bg-teal-700 text-white rounded-xl py-3"
          >

            <RefreshCw size={18} />

            تلاش مجدد

          </button>

        </div>

      </div>
    )

  }


  if (!isAuthenticated || !user || !user.is_active) {

    return <Navigate to="/login" replace />

  }


  const requestedModule =
    location.pathname.split('/').filter(Boolean)[0]
    || 'dashboard'


  if (
    !Object.prototype.hasOwnProperty.call(
      modulePermissions,
      requestedModule,
    )
  ) {

    return <Navigate to="/" replace />

  }


  const hasPermission = canAccessModule(
    user.role,
    requestedModule as ModuleId,
  )


  if (!hasPermission) {

    return <AccessDeniedPage />

  }


  return <Outlet />

}

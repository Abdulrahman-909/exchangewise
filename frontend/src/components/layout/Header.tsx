import { formatKabulCalendarDate } from '../../lib/localization'
import { useAppLanguage } from '../../i18n'
import LanguageSwitch from './LanguageSwitch'
import { useState } from 'react'

import {
  Bell,
  Sun,
  Moon,
  CalendarDays,
  UserRound,
  ChevronDown,
  ShieldCheck,
  KeyRound,
  LogOut,
  LoaderCircle,
  AlertCircle,
} from 'lucide-react'

import { useAuth } from '../../hooks/useAuth'
import ChangePasswordDialog from '../../features/users/components/ChangePasswordDialog'


interface HeaderProps {
  title: string
  darkMode: boolean
  onToggleTheme: () => void
}



export default function Header({
  title,
  darkMode,
  onToggleTheme,
}: HeaderProps) {

  const { user, logout } = useAuth()
  const { t, language } = useAppLanguage()

  const [menuOpen, setMenuOpen] = useState(false)

  const [passwordDialogOpen, setPasswordDialogOpen] =
    useState(false)
  const [isLoggingOut, setIsLoggingOut] = useState(false)
  const [logoutError, setLogoutError] = useState(false)


  const today = language === 'fa'
    ? formatKabulCalendarDate()
    : new Intl.DateTimeFormat('en-GB', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        weekday: 'long',
        timeZone: 'Asia/Kabul',
      }).format(new Date())


  const displayName =
    user?.full_name?.trim() ||
    user?.username ||
    t('common.user')


  const displayRole = user
    ? t(`roles.${user.role}`, {
        defaultValue: t('common.user'),
      }) || t('common.user')
    : t('common.user')


  const handleLogout = async () => {

    if (isLoggingOut) return

    setIsLoggingOut(true)
    setLogoutError(false)

    try {

      await logout()

      setMenuOpen(false)

    } catch {

      setLogoutError(true)

    } finally {

      setIsLoggingOut(false)

    }

  }


  return (

    <header
      className={`
        sticky top-0 z-20 flex min-h-20
        flex-wrap items-center justify-between
        gap-4 border-b px-6 py-3
        ${
          darkMode
            ? 'border-slate-700 bg-slate-900 text-white'
            : 'border-slate-200 bg-white text-slate-900'
        }
      `}
    >

      {/* Page title */}

      <div>

        <h2 className="text-xl font-bold">
          {title}
        </h2>

        <p className="mt-1 text-xs text-slate-500">
          {t('header.subtitle')}
        </p>

      </div>


      {/* Header actions */}

      <div className="flex flex-wrap items-center gap-4">


        {/* Current date */}

        <div className="hidden items-center gap-2 text-sm text-slate-500 lg:flex">

          <CalendarDays size={18} />

          <span>{today}</span>

        </div>


        <LanguageSwitch darkMode={darkMode} />

        {/* Theme switch */}

        <button
          type="button"
          onClick={onToggleTheme}
          aria-label={
            darkMode
              ? t('header.lightMode')
              : t('header.darkMode')
          }
          className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-500/10"
        >

          {darkMode
            ? <Sun size={21} />
            : <Moon size={21} />
          }

        </button>


        {/* Notifications */}

        <button
          type="button"
          disabled
          title={t('header.notificationsUnavailable')}
          aria-label={t('header.notifications')}
          className="rounded-lg p-2 text-slate-400"
        >

          <Bell size={21} />

        </button>


        {/* Divider */}

        <div className="h-9 w-px bg-slate-500/20" />


        {/* User profile */}

        <div
          className="relative"
          onKeyDown={(event) => {
            if (event.key === 'Escape') {
              setMenuOpen(false)
            }
          }}
        >

          <button
            type="button"
            aria-label={t('header.account')}
            aria-expanded={menuOpen}
            aria-controls="user-profile-panel"
            onClick={() => setMenuOpen(!menuOpen)}
            className="flex items-center gap-3 rounded-xl p-2 transition hover:bg-slate-500/10"
          >

            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10 text-primary">

              <UserRound size={22} />

            </div>


            <div className="hidden text-start sm:block">

              <p className="text-sm font-bold">
                {displayName}
              </p>

              <p className="mt-1 text-xs text-teal-600">
                {displayRole}
              </p>

            </div>


            <ChevronDown
              size={17}
              className={`
                text-slate-500 transition-transform
                ${menuOpen ? 'rotate-180' : ''}
              `}
            />

          </button>


          {/* Profile dropdown */}

          {menuOpen && (

            <>

              {/* Outside click overlay */}

              <div
                aria-hidden="true"
                className="fixed inset-0 z-30"
                onClick={() => setMenuOpen(false)}
              />


              <div
                id="user-profile-panel"
                className={`
                  absolute end-0 top-full z-40
                  mt-3 w-72 max-w-[calc(100vw-2rem)]
                  rounded-2xl border shadow-xl
                  ${
                    darkMode
                      ? 'border-slate-700 bg-slate-800'
                      : 'border-slate-200 bg-white'
                  }
                `}
              >


                {/* Profile information */}

                <div className="flex items-center gap-3 p-5">

                  <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-teal-500/10 text-teal-600">

                    <UserRound size={26} />

                  </div>

                  <div className="min-w-0">

                    <p className="truncate font-bold">
                      {displayName}
                    </p>

                    <p className="mt-1 truncate text-xs text-slate-500">
                      @{user?.username}
                    </p>

                    <p className="mt-2 text-xs font-medium text-teal-600">
                      {displayRole}
                    </p>

                  </div>

                </div>


                <div className="border-t border-slate-500/20" />


                {/* Account status */}

                <div className="p-3">

                  <div className="flex items-center gap-3 rounded-lg px-3 py-3">

                    <ShieldCheck
                      size={19}
                      className="text-teal-600"
                    />

                    <span className="text-sm">
                      {user?.is_active
                        ? t('header.activeAccount')
                        : t('header.account')
                      }
                    </span>

                  </div>

                </div>


                <div className="border-t border-slate-500/20" />


                {user?.is_active && (

                  <div className="border-b border-slate-500/20 p-3">

                    <button
                      type="button"
                      disabled={isLoggingOut}
                      onClick={() => {

                        setMenuOpen(false)
                        setPasswordDialogOpen(true)

                      }}
                      className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition hover:bg-slate-500/10 disabled:opacity-50"
                    >

                      <KeyRound
                        size={19}
                        className="text-blue-500"
                      />

                      <span>{t('header.changePassword')}</span>

                    </button>

                  </div>

                )}


                {/* Logout */}

                <div className="p-3">

                  {logoutError && (

                    <div
                      role="alert"
                      className="mb-3 flex items-center gap-2 rounded-lg bg-red-500/10 p-3 text-xs text-red-500"
                    >

                      <AlertCircle
                        size={18}
                        className="shrink-0"
                      />

                      <span>{t('header.logoutError')}</span>

                    </div>

                  )}


                  <button
                    type="button"
                    onClick={() => void handleLogout()}
                    disabled={isLoggingOut}
                    className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium text-red-500 transition hover:bg-red-500/10 disabled:opacity-50"
                  >

                    {isLoggingOut
                      ? (
                        <LoaderCircle
                          size={19}
                          className="animate-spin"
                        />
                      )
                      : <LogOut size={19} />
                    }

                    <span>

                      {isLoggingOut
                        ? t('header.loggingOut')
                        : t('header.logout')
                      }

                    </span>

                  </button>

                </div>

              </div>

            </>

          )}

        </div>

      </div>

      {passwordDialogOpen && user?.is_active && (

        <ChangePasswordDialog
          key={user.id}
          darkMode={darkMode}
          onClose={() => setPasswordDialogOpen(false)}
        />

      )}

    </header>

  )

}

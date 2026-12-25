import { useAppLanguage } from '../../i18n'
import { useEffect, useState } from 'react'

import {
  Outlet,
  useLocation,
  useNavigate,
} from 'react-router-dom'

import Sidebar from './Sidebar'
import Header from './Header'

import { useAuth } from '../../hooks/useAuth'



export default function MainLayout() {

  const { user } = useAuth()
  const { t, direction } = useAppLanguage()

  const [collapsed, setCollapsed] = useState(false)

  const [darkMode, setDarkMode] = useState(() => {

    try {

      return localStorage.getItem('exchangewise-theme') === 'dark'

    } catch {

      return false

    }

  })

  useEffect(() => {

    try {

      localStorage.setItem(
        'exchangewise-theme',
        darkMode ? 'dark' : 'light',
      )

    } catch {

      // Theme switching remains available if storage is unavailable.

    }

  }, [darkMode])

  const location = useLocation()

  const navigate = useNavigate()


  const activePage =
    location.pathname.split('/')[1] || 'dashboard'


  const pageTitle =
    t(`modules.${activePage}`, {
      defaultValue: t('modules.dashboard'),
    })


  function handleNavigate(page: string) {

    navigate(page === 'dashboard' ? '/' : `/${page}`)

  }


  return (

    <div
      dir={direction}
      className={`
        flex min-h-screen
        transition-colors duration-200
        ${
          darkMode
            ? 'bg-slate-950 text-slate-100'
            : 'bg-background text-slate-900'
        }
      `}
    >

      <Sidebar
        collapsed={collapsed}
        activePage={activePage}
        role={user?.role ?? null}
        onToggle={() =>
          setCollapsed((previous) => !previous)
        }
        onNavigate={handleNavigate}
      />


      <div className="flex min-w-0 flex-1 flex-col">

        <Header
          title={pageTitle}
          darkMode={darkMode}
          onToggleTheme={() =>
            setDarkMode((previous) => !previous)
          }
        />


        <main className="flex-1 p-6">

          <Outlet
            context={{
              darkMode,
              pageTitle,
            }}
          />

        </main>

      </div>

    </div>

  )

}

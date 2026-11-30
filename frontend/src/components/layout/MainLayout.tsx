
import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { LayoutDashboard } from 'lucide-react'

import Sidebar from './Sidebar'
import Header from './Header'

import { useAuth } from '../../hooks/useAuth'


const pageTitles: Record<string, string> = {
  dashboard: 'داشبورد',
  exchange: 'تبادله اسعار',
  remittances: 'حواله‌ها',
  treasury: 'خزانه',
  partners: 'صرافان همکار',
  customers: 'مشتریان',
  expenses: 'مصارف',
  journal: 'دفتر روزنامه',
  reports: 'گزارشات',
  users: 'کاربران',
  settings: 'تنظیمات',
}


export default function MainLayout() {

  const { user } = useAuth()

  const [collapsed, setCollapsed] = useState(false)
  const [darkMode, setDarkMode] = useState(false)

  const location = useLocation()
  const navigate = useNavigate()


  const activePage =
    location.pathname.split('/')[1] || 'dashboard'


  const pageTitle =
    pageTitles[activePage] ?? 'داشبورد'


  function handleNavigate(page: string) {

    navigate(page === 'dashboard' ? '/' : `/${page}`)

  }


  return (

    <div
      dir="rtl"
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
        onToggle={() => setCollapsed((previous) => !previous)}
        onNavigate={handleNavigate}
      />


      <div className="flex min-w-0 flex-1 flex-col">

        <Header
          title={pageTitle}
          darkMode={darkMode}
          onToggleTheme={() => setDarkMode((previous) => !previous)}
        />


        <main className="flex-1 p-6">

          <div
            className={`
              rounded-2xl border p-8
              ${
                darkMode
                  ? 'border-slate-700 bg-slate-900'
                  : 'border-slate-200 bg-white'
              }
            `}
          >

            <div className="flex min-h-80 flex-col items-center justify-center gap-4">

              <LayoutDashboard
                size={48}
                className="text-primary"
              />

              <h2 className="text-2xl font-bold">
                {pageTitle}
              </h2>

              <p className="text-slate-500">
                این بخش در حال توسعه است.
              </p>

            </div>

          </div>

        </main>

      </div>

    </div>

  )

}

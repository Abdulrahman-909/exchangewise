import { useAppLanguage } from '../../i18n'
import {
  LayoutDashboard,
  ArrowLeftRight,
  Send,
  Wallet,
  Handshake,
  Users,
  Receipt,
  BookOpen,
  ChartColumn,
  UserRoundCog,
  Settings,
  PanelRightClose,
  PanelRightOpen,
} from 'lucide-react'

import type { LucideIcon } from 'lucide-react'

import { canAccessModule } from '../../lib/permissions'
import type { ModuleId } from '../../lib/permissions'
import type { UserRole } from '../../types/auth'


interface MenuItem {
  id: ModuleId
  icon: LucideIcon
}


const menuItems: MenuItem[] = [
  { id: 'dashboard', icon: LayoutDashboard },
  { id: 'exchange', icon: ArrowLeftRight },
  { id: 'remittances', icon: Send },
  { id: 'treasury', icon: Wallet },
  { id: 'partners', icon: Handshake },
  { id: 'customers', icon: Users },
  { id: 'expenses', icon: Receipt },
  { id: 'journal', icon: BookOpen },
  { id: 'reports', icon: ChartColumn },
  { id: 'users', icon: UserRoundCog },
  { id: 'settings', icon: Settings },
]


interface SidebarProps {
  collapsed: boolean
  activePage: string
  onToggle: () => void
  onNavigate: (page: string) => void
  role?: UserRole | null
}


export default function Sidebar({
  collapsed,
  activePage,
  onToggle,
  onNavigate,
  role,
}: SidebarProps) {

  const { t, language } = useAppLanguage()

  const visibleMenuItems = menuItems.filter((item) =>
    canAccessModule(role, item.id)
  )


  return (
    <aside
      className={`
        sticky top-0 flex h-screen shrink-0 flex-col
        bg-sidebar text-white
        transition-[width] duration-300
        ${collapsed ? 'w-20' : 'w-64'}
      `}
    >

      {/* Brand */}

      <div className="flex min-h-20 items-center gap-3 border-b border-slate-700 p-4">

        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-primary font-bold text-white">
          EW
        </div>

        {!collapsed && (
          <div>
            <h1 className="text-lg font-bold" dir="ltr">
              ExchangeWise
            </h1>

            <p className="mt-1 text-xs text-slate-400">
              {t('sidebar.brand')}
            </p>
          </div>
        )}

      </div>


      {/* Collapse button */}

      <div className="p-3">

        <button
          type="button"
          onClick={onToggle}
          aria-label={
            collapsed
              ? t('sidebar.expand')
              : t('sidebar.collapse')
          }
          aria-expanded={!collapsed}
          className="flex w-full items-center justify-center gap-2 rounded-lg p-3 text-slate-400 hover:bg-slate-800 hover:text-white"
        >

          {collapsed ? (
            <PanelRightOpen size={20} className={language === 'en' ? 'rotate-180' : undefined} />
          ) : (
            <>
              <PanelRightClose size={20} className={language === 'en' ? 'rotate-180' : undefined} />

              <span className="text-sm">
                {t('sidebar.collapse')}
              </span>
            </>
          )}

        </button>

      </div>


      {/* Role-based navigation */}

      <nav
        aria-label={t('sidebar.navigation')}
        className="flex-1 space-y-1 overflow-y-auto px-3"
      >

        {visibleMenuItems.map((item) => {

          const Icon = item.icon
          const label = t(`modules.${item.id}`)
          const isActive = activePage === item.id

          return (

            <button
              type="button"
              key={item.id}
              onClick={() => onNavigate(item.id)}
              title={collapsed ? label : undefined}
              aria-label={label}
              aria-current={isActive ? 'page' : undefined}
              className={`
                flex w-full items-center gap-3
                rounded-lg px-3 py-3 text-sm
                transition-colors
                ${collapsed ? 'justify-center' : ''}
                ${
                  isActive
                    ? 'bg-primary text-white'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }
              `}
            >

              <Icon size={20} className="shrink-0" />

              {!collapsed && (
                <span>{label}</span>
              )}

            </button>

          )

        })}

      </nav>


      {/* Footer */}

      <div className="border-t border-slate-700 p-4 text-center">

        <p className="text-xs text-slate-400">
          {collapsed ? 'v0.1' : 'ExchangeWise v0.1.0'}
        </p>

      </div>

    </aside>
  )

}

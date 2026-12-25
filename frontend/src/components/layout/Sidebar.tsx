import { moduleLabels } from '../../lib/localization'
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
  label: string
  icon: LucideIcon
}


const menuItems: MenuItem[] = [
  { id: 'dashboard', label: moduleLabels.dashboard, icon: LayoutDashboard },
  { id: 'exchange', label: moduleLabels.exchange, icon: ArrowLeftRight },
  { id: 'remittances', label: moduleLabels.remittances, icon: Send },
  { id: 'treasury', label: moduleLabels.treasury, icon: Wallet },
  { id: 'partners', label: moduleLabels.partners, icon: Handshake },
  { id: 'customers', label: moduleLabels.customers, icon: Users },
  { id: 'expenses', label: moduleLabels.expenses, icon: Receipt },
  { id: 'journal', label: moduleLabels.journal, icon: BookOpen },
  { id: 'reports', label: moduleLabels.reports, icon: ChartColumn },
  { id: 'users', label: moduleLabels.users, icon: UserRoundCog },
  { id: 'settings', label: moduleLabels.settings, icon: Settings },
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
              سیستم مدیریت صرافی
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
              ? 'باز کردن منو'
              : 'جمع کردن منو'
          }
          aria-expanded={!collapsed}
          className="flex w-full items-center justify-center gap-2 rounded-lg p-3 text-slate-400 hover:bg-slate-800 hover:text-white"
        >

          {collapsed ? (
            <PanelRightOpen size={20} />
          ) : (
            <>
              <PanelRightClose size={20} />

              <span className="text-sm">
                جمع کردن منو
              </span>
            </>
          )}

        </button>

      </div>


      {/* Role-based navigation */}

      <nav
        aria-label="منوی اصلی"
        className="flex-1 space-y-1 overflow-y-auto px-3"
      >

        {visibleMenuItems.map((item) => {

          const Icon = item.icon
          const isActive = activePage === item.id

          return (

            <button
              type="button"
              key={item.id}
              onClick={() => onNavigate(item.id)}
              title={collapsed ? item.label : undefined}
              aria-label={item.label}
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
                <span>{item.label}</span>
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

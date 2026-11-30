
import {
  Bell,
  Sun,
  Moon,
  CalendarDays,
  UserRound,
} from 'lucide-react'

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
  const today = new Intl.DateTimeFormat(
    'fa-AF-u-ca-persian',
    {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      weekday: 'long',
      timeZone: 'Asia/Kabul',
    },
  ).format(new Date())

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
          سیستم مدیریت صرافی ExchangeWise
        </p>
      </div>

      {/* Header actions */}
      <div className="flex flex-wrap items-center gap-4">

        {/* Current date */}
        <div className="hidden items-center gap-2 text-sm text-slate-500 lg:flex">
          <CalendarDays size={18} />
          <span>{today}</span>
        </div>

        {/* Theme switch */}
        <button
          type="button"
          onClick={onToggleTheme}
          aria-label={
            darkMode
              ? 'فعال کردن حالت روشن'
              : 'فعال کردن حالت تاریک'
          }
          className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-500/10"
        >
          {darkMode ? (
            <Sun size={21} />
          ) : (
            <Moon size={21} />
          )}
        </button>

        {/* Notifications */}
        <button
          type="button"
          disabled
          title="اطلاعیه‌ها هنوز فعال نشده‌اند"
          aria-label="اطلاعیه‌ها"
          className="rounded-lg p-2 text-slate-400"
        >
          <Bell size={21} />
        </button>

        {/* Divider */}
        <div className="h-9 w-px bg-slate-500/20" />

        {/* User profile */}
        <div className="flex items-center gap-3">

          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10 text-primary">
            <UserRound size={22} />
          </div>

          <div className="hidden sm:block">
            <p className="text-sm font-bold">
              کاربر آزمایشی
            </p>

            <p className="mt-1 text-xs text-slate-500">
              محیط توسعه
            </p>
          </div>

        </div>
      </div>
    </header>
  )
}


import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, within } from '@testing-library/react'

import Sidebar from '../components/layout/Sidebar'
import type { UserRole } from '../types/auth'

describe('Sidebar', () => {
  it('renders the ExchangeWise brand', () => {
    render(
      <Sidebar
        role="owner"
        collapsed={false}
        activePage="dashboard"
        onToggle={vi.fn()}
        onNavigate={vi.fn()}
      />,
    )

    expect(
      screen.getByText('ExchangeWise'),
    ).toBeInTheDocument()
  })

  it('renders the navigation menu', () => {
    render(
      <Sidebar
        role="owner"
        collapsed={false}
        activePage="dashboard"
        onToggle={vi.fn()}
        onNavigate={vi.fn()}
      />,
    )

    expect(
      screen.getByRole('button', { name: 'داشبورد' }),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: 'حواله‌ها' }),
    ).toBeInTheDocument()
  })

  it('identifies the active page', () => {
    render(
      <Sidebar
        role="owner"
        collapsed={false}
        activePage="dashboard"
        onToggle={vi.fn()}
        onNavigate={vi.fn()}
      />,
    )

    expect(
      screen.getByRole('button', { name: 'داشبورد' }),
    ).toHaveAttribute('aria-current', 'page')
  })

  it('calls the navigation function', () => {
    const onNavigate = vi.fn()

    render(
      <Sidebar
        role="owner"
        collapsed={false}
        activePage="dashboard"
        onToggle={vi.fn()}
        onNavigate={onNavigate}
      />,
    )

    fireEvent.click(
      screen.getByRole('button', { name: 'حواله‌ها' }),
    )

    expect(onNavigate).toHaveBeenCalledWith('remittances')
  })

  it('calls the sidebar toggle function', () => {
    const onToggle = vi.fn()

    render(
      <Sidebar
        role="owner"
        collapsed={false}
        activePage="dashboard"
        onToggle={onToggle}
        onNavigate={vi.fn()}
      />,
    )

    fireEvent.click(
      screen.getByRole('button', { name: 'جمع کردن منو' }),
    )

    expect(onToggle).toHaveBeenCalledTimes(1)
  })

  it('hides the brand name when collapsed', () => {
    render(
      <Sidebar
        role="owner"
        collapsed={true}
        activePage="dashboard"
        onToggle={vi.fn()}
        onNavigate={vi.fn()}
      />,
    )

    expect(
      screen.queryByText('ExchangeWise'),
    ).not.toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: 'باز کردن منو' }),
    ).toBeInTheDocument()
  })
})

describe('Sidebar role-based permissions', () => {
  const allModules = [
    'داشبورد',
    'تبادله اسعار',
    'حواله‌ها',
    'خزانه',
    'صرافان همکار',
    'مشتریان',
    'مصارف',
    'دفتر روزنامه',
    'گزارشات',
    'کاربران',
    'تنظیمات',
  ]

  const roleCases: {
    role: UserRole
    allowed: string[]
  }[] = [
    {
      role: 'owner',
      allowed: allModules,
    },
    {
      role: 'manager',
      allowed: [
        'داشبورد',
        'تبادله اسعار',
        'حواله‌ها',
        'خزانه',
        'صرافان همکار',
        'مشتریان',
        'مصارف',
        'دفتر روزنامه',
        'گزارشات',
      ],
    },
    {
      role: 'accountant',
      allowed: [
        'حواله‌ها',
        'تبادله اسعار',
        'داشبورد',
        'خزانه',
        'صرافان همکار',
        'مشتریان',
        'مصارف',
        'دفتر روزنامه',
        'گزارشات',
      ],
    },
    {
      role: 'cashier',
      allowed: [
        'داشبورد',
        'تبادله اسعار',
        'حواله‌ها',
        'خزانه',
      ],
    },
    {
      role: 'viewer',
      allowed: ['داشبورد'],
    },
  ]

  it.each(roleCases)(
    'renders only permitted modules for $role',
    ({ role, allowed }) => {
      render(
        <Sidebar
          role={role}
          collapsed={false}
          activePage="dashboard"
          onToggle={vi.fn()}
          onNavigate={vi.fn()}
        />,
      )

      const navigation = within(
        screen.getByRole('navigation', {
          name: 'منوی اصلی',
        }),
      )

      expect(
        navigation.getAllByRole('button'),
      ).toHaveLength(allowed.length)

      for (const module of allModules) {
        const button = navigation.queryByRole('button', {
          name: module,
        })

        if (allowed.includes(module)) {
          expect(button).toBeInTheDocument()
        } else {
          expect(button).not.toBeInTheDocument()
        }
      }
    },
  )

  it('hides all modules when no role is provided', () => {
    render(
      <Sidebar
        collapsed={false}
        activePage="dashboard"
        onToggle={vi.fn()}
        onNavigate={vi.fn()}
      />,
    )

    const navigation = within(
      screen.getByRole('navigation', {
        name: 'منوی اصلی',
      }),
    )

    expect(
      navigation.queryAllByRole('button'),
    ).toHaveLength(0)
  })
})

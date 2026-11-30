
import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'

import Sidebar from '../components/layout/Sidebar'

describe('Sidebar', () => {
  it('renders the ExchangeWise brand', () => {
    render(
      <Sidebar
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

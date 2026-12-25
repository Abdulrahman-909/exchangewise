import SettingsPage from '../features/settings/SettingsPage'
import UsersPage from '../features/users/UsersPage'
import ReportsPage from '../features/reports/ReportsPage'
import AccountingPage from '../features/accounting/AccountingPage'
import ExpensesPage from '../features/expenses/ExpensesPage'
import CustomersPage from '../features/customers/CustomersPage'
import RemittancesPage from '../features/remittances/RemittancesPage'
import PartnersPage from '../features/partners/PartnersPage'
import TreasuryPage from '../features/treasury/TreasuryPage'
import ExchangePage from '../features/exchange/ExchangePage'
import {
  createBrowserRouter,
  Navigate,
} from 'react-router-dom'

import MainLayout from '../components/layout/MainLayout'
import PlaceholderPage from '../components/layout/PlaceholderPage'
import LoginPage from '../features/auth/LoginPage'
import ProtectedRoute from '../features/auth/ProtectedRoute'

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    element: <ProtectedRoute />,
    children: [
      {
        path: '/',
        element: <MainLayout />,
        children: [
          {
            index: true,
            element: <PlaceholderPage />,
          },
          {
            path: 'exchange',
            element: <ExchangePage />,
          },
          {
            path: 'remittances',
            element: <RemittancesPage />,
          },
          {
            path: 'treasury',
            element: <TreasuryPage />,
          },
          {
            path: 'partners',
            element: <PartnersPage />,
          },
          {
            path: 'customers',
            element: <CustomersPage />,
          },
          {
            path: 'expenses',
            element: <ExpensesPage />,
          },
          {
            path: 'journal',
            element: <AccountingPage />,
          },
          {
            path: 'reports',
            element: <ReportsPage />,
          },
          {
            path: 'users',
            element: <UsersPage />,
          },
          {
            path: 'settings',
            element: <SettingsPage />,
          },
          {
            path: '*',
            element: <Navigate to="/" replace />,
          },
        ],
      },
    ],
  },
])

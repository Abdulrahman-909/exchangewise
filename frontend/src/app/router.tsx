import { createBrowserRouter, Navigate } from 'react-router-dom'
import MainLayout from '../components/layout/MainLayout'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <MainLayout />,
    children: [
      { index: true },
      { path: 'exchange' },
      { path: 'remittances' },
      { path: 'treasury' },
      { path: 'partners' },
      { path: 'customers' },
      { path: 'expenses' },
      { path: 'journal' },
      { path: 'reports' },
      { path: 'users' },
      { path: 'settings' },
      {
        path: '*',
        element: <Navigate to="/" replace />,
      },
    ],
  },
])
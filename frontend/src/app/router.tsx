
import {
  createBrowserRouter,
  Navigate,
} from 'react-router-dom'

import MainLayout from '../components/layout/MainLayout'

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
      },

      {
        path: '/exchange',
        element: <MainLayout />,
      },

      {
        path: '/remittances',
        element: <MainLayout />,
      },

      {
        path: '/treasury',
        element: <MainLayout />,
      },

      {
        path: '/partners',
        element: <MainLayout />,
      },

      {
        path: '/customers',
        element: <MainLayout />,
      },

      {
        path: '/expenses',
        element: <MainLayout />,
      },

      {
        path: '/journal',
        element: <MainLayout />,
      },

      {
        path: '/reports',
        element: <MainLayout />,
      },

      {
        path: '/users',
        element: <MainLayout />,
      },

      {
        path: '/settings',
        element: <MainLayout />,
      },

      {
        path: '*',
        element: <Navigate to="/" replace />,
      },

    ],
  },

])

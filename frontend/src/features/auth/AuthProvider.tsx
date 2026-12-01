
import {
  useState,
  useEffect,
  useCallback,
} from 'react'

import type { ReactNode } from 'react'

import axios from 'axios'

import { useQueryClient } from '@tanstack/react-query'

import { AuthContext } from './AuthContext'
import { authService } from '../../services/auth'

import type {
  User,
  LoginCredentials,
} from '../../types/auth'


interface AuthProviderProps {
  children: ReactNode
}


export default function AuthProvider({
  children,
}: AuthProviderProps) {

  const queryClient = useQueryClient()

  const [user, setUser] = useState<User | null>(null)

  const [isLoading, setIsLoading] = useState(true)

  const [sessionError, setSessionError] =
    useState<string | null>(null)


  const clearSessionCache = useCallback(async () => {

    await queryClient.cancelQueries()

    queryClient.clear()

  }, [queryClient])


  const refreshUser = useCallback(async () => {

    setIsLoading(true)
    setSessionError(null)

    try {

      const currentUser =
        await authService.getCurrentUser()

      await clearSessionCache()

      setUser(currentUser)

    } catch (error) {

      await clearSessionCache()

      setUser(null)

      const status = axios.isAxiosError(error)
        ? error.response?.status
        : undefined

      if (status !== 401 && status !== 403) {
        setSessionError(
          'ارتباط با سرور برقرار نشد.'
        )
      }

    } finally {

      setIsLoading(false)

    }

  }, [clearSessionCache])


  useEffect(() => {

    let cancelled = false

    authService.getCurrentUser()
      .then(async (currentUser) => {

        if (cancelled) return

        await clearSessionCache()

        if (!cancelled) {

          setUser(currentUser)
          setSessionError(null)

        }

      })
      .catch(async (error: unknown) => {

        if (cancelled) return

        await clearSessionCache()

        if (cancelled) return

        setUser(null)

        const status = axios.isAxiosError(error)
          ? error.response?.status
          : undefined

        if (status !== 401 && status !== 403) {

          setSessionError(
            'ارتباط با سرور برقرار نشد.'
          )

        }

      })
      .finally(() => {

        if (!cancelled) {
          setIsLoading(false)
        }

      })

    return () => {
      cancelled = true
    }

  }, [clearSessionCache])


  const login = async (
    credentials: LoginCredentials
  ) => {

    const response =
      await authService.login(credentials)

    await clearSessionCache()

    setUser(response.user)
    setSessionError(null)

  }


  const logout = async () => {

    await authService.logout()

    await clearSessionCache()

    setUser(null)
    setSessionError(null)

  }


  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: user !== null,
        isLoading,
        sessionError,
        login,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )

}

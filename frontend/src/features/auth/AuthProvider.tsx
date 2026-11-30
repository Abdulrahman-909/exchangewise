
import {
  useState,
  useEffect,
  useCallback,
} from 'react'

import type { ReactNode } from 'react'

import axios from 'axios'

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

  const [user, setUser] = useState<User | null>(null)

  const [isLoading, setIsLoading] = useState(true)

  const [sessionError, setSessionError] =
    useState<string | null>(null)


  const refreshUser = useCallback(async () => {

    setIsLoading(true)
    setSessionError(null)

    try {

      const currentUser =
        await authService.getCurrentUser()

      setUser(currentUser)

    } catch (error) {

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

  }, [])


  useEffect(() => {

    let cancelled = false

    authService.getCurrentUser()
      .then((currentUser) => {

        if (!cancelled) {
          setUser(currentUser)
          setSessionError(null)
        }

      })
      .catch((error: unknown) => {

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

  }, [])


  const login = async (
    credentials: LoginCredentials
  ) => {

    const response =
      await authService.login(credentials)

    setUser(response.user)
    setSessionError(null)

  }


  const logout = async () => {

    await authService.logout()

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

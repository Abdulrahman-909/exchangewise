
import { createContext } from 'react'

import type {
  User,
  LoginCredentials,
} from '../../types/auth'

export interface AuthContextType {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  sessionError: string | null

  login: (credentials: LoginCredentials) => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
}

export const AuthContext =
  createContext<AuthContextType | undefined>(undefined)

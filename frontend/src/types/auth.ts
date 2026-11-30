
export type UserRole =
  | 'owner'
  | 'manager'
  | 'accountant'
  | 'cashier'
  | 'viewer'

export interface User {
  id: number
  username: string
  first_name: string
  last_name: string
  full_name: string
  email: string
  phone_number: string
  role: UserRole
  is_active: boolean
}

export interface LoginCredentials {
  username: string
  password: string
}

export interface LoginResponse {
  message: string
  user: User
  csrfToken: string
}

export interface CSRFResponse {
  csrfToken: string
}

export interface LogoutResponse {
  message: string
}


import api from './api'

import type {
  User,
  LoginCredentials,
  LoginResponse,
  CSRFResponse,
  LogoutResponse,
} from '../types/auth'

export const authService = {

  async getCSRFToken(): Promise<CSRFResponse> {
    const response = await api.get<CSRFResponse>(
      'auth/csrf/'
    )

    return response.data
  },

  async login(
    credentials: LoginCredentials
  ): Promise<LoginResponse> {

    const { csrfToken } = await this.getCSRFToken()

    const response = await api.post<LoginResponse>(
      'auth/login/',
      credentials,
      {
        headers: {
          'X-CSRFToken': csrfToken,
        },
      }
    )

    return response.data
  },

  async logout(): Promise<LogoutResponse> {

    const { csrfToken } = await this.getCSRFToken()

    const response = await api.post<LogoutResponse>(
      'auth/logout/',
      {},
      {
        headers: {
          'X-CSRFToken': csrfToken,
        },
      }
    )

    return response.data
  },

  async getCurrentUser(): Promise<User> {
    const response = await api.get<User>(
      'auth/me/'
    )

    return response.data
  },

}

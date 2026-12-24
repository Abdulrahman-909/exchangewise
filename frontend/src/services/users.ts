import api from './api';

import { authService } from './auth';

import type { UserRole } from '../types/auth';

import type {
    ManagedUser,
    ManagedUserFilters,
    ManagedUserListResponse,
    CreateManagedUserRequest,
    UserProfileFields,
    ResetManagedPasswordRequest,
    ChangeOwnPasswordRequest,
    PasswordOperationResponse,
} from '../types/users';


async function csrfConfig() {

    const { csrfToken } =
        await authService.getCSRFToken();

    return {
        headers: {
            'X-CSRFToken': csrfToken,
        },
    };
}


export const usersService = {

    async list(
        filters: ManagedUserFilters = {},
        signal?: AbortSignal,
    ): Promise<ManagedUserListResponse> {

        const response =
            await api.get<ManagedUserListResponse>(
                'auth/users/',
                {
                    params: filters,
                    signal,
                },
            );

        return response.data;
    },


    async detail(
        userId: number,
        signal?: AbortSignal,
    ): Promise<ManagedUser> {

        const response =
            await api.get<ManagedUser>(
                `auth/users/${userId}/`,
                { signal },
            );

        return response.data;
    },


    async create(
        payload: CreateManagedUserRequest,
    ): Promise<ManagedUser> {

        const response =
            await api.post<ManagedUser>(
                'auth/users/',
                payload,
                await csrfConfig(),
            );

        return response.data;
    },


    async updateProfile(
        userId: number,
        payload: UserProfileFields,
    ): Promise<ManagedUser> {

        const response =
            await api.patch<ManagedUser>(
                `auth/users/${userId}/`,
                payload,
                await csrfConfig(),
            );

        return response.data;
    },


    async changeRole(
        userId: number,
        role: UserRole,
    ): Promise<ManagedUser> {

        const response =
            await api.post<ManagedUser>(
                `auth/users/${userId}/role/`,
                { role },
                await csrfConfig(),
            );

        return response.data;
    },


    async setActive(
        userId: number,
        isActive: boolean,
    ): Promise<ManagedUser> {

        const response =
            await api.post<ManagedUser>(
                `auth/users/${userId}/status/`,
                { is_active: isActive },
                await csrfConfig(),
            );

        return response.data;
    },


    async resetPassword(
        userId: number,
        payload: ResetManagedPasswordRequest,
    ): Promise<PasswordOperationResponse> {

        const response =
            await api.post<PasswordOperationResponse>(
                `auth/users/${userId}/reset-password/`,
                payload,
                await csrfConfig(),
            );

        return response.data;
    },


    async changeOwnPassword(
        payload: ChangeOwnPasswordRequest,
    ): Promise<PasswordOperationResponse> {

        const response =
            await api.post<PasswordOperationResponse>(
                'auth/change-password/',
                payload,
                await csrfConfig(),
            );

        return response.data;
    },
};

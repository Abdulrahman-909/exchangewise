import { useCallback } from 'react';

import {
    useQuery,
    useQueryClient,
} from '@tanstack/react-query';

import { useAuth } from './useAuth';

import { usersService } from '../services/users';

import type {
    ManagedUserFilters,
} from '../types/users';


export const managedUserKeys = {

    all: (actorId: number | null) => [

        actorId,
        'managed-users',

    ] as const,


    list: (
        actorId: number | null,
        filters: ManagedUserFilters,
    ) => [

        ...managedUserKeys.all(actorId),
        'list',
        filters,

    ] as const,


    detail: (
        actorId: number | null,
        userId: number | null,
    ) => [

        ...managedUserKeys.all(actorId),
        'detail',
        userId,

    ] as const,
};


export function useUserManagementPermissions() {

    const { user } = useAuth();

    const isActive = Boolean(
        user?.is_active,
    );

    return {

        canManage: Boolean(
            isActive && user?.role === 'owner',
        ),

        canChangeOwnPassword: isActive,
    };
}


export function useManagedUsers(
    filters: ManagedUserFilters = {},
    enabled = true,
) {

    const { user } = useAuth();

    const { canManage } =
        useUserManagementPermissions();

    return useQuery({

        queryKey: managedUserKeys.list(
            user?.id ?? null,
            filters,
        ),

        queryFn: ({ signal }) => {

            if (!canManage || !user) {

                throw new Error(
                    'User management access is unavailable.',
                );
            }

            return usersService.list(
                filters,
                signal,
            );
        },

        enabled: Boolean(
            enabled && canManage && user,
        ),

        staleTime: 0,

        gcTime: 0,

        retry: false,

        refetchOnWindowFocus: true,

        refetchOnReconnect: true,
    });
}


export function useManagedUser(
    userId: number | null,
    enabled = true,
) {

    const { user } = useAuth();

    const { canManage } =
        useUserManagementPermissions();

    return useQuery({

        queryKey: managedUserKeys.detail(
            user?.id ?? null,
            userId,
        ),

        queryFn: ({ signal }) => {

            if (
                !canManage
                || !user
                || userId === null
            ) {

                throw new Error(
                    'User details are unavailable.',
                );
            }

            return usersService.detail(
                userId,
                signal,
            );
        },

        enabled: Boolean(
            enabled
            && canManage
            && user
            && userId !== null,
        ),

        staleTime: 0,

        gcTime: 0,

        retry: false,

        refetchOnWindowFocus: true,

        refetchOnReconnect: true,
    });
}


export function useRefreshManagedUsers() {

    const { user } = useAuth();

    const queryClient = useQueryClient();

    const actorId = user?.id ?? null;

    return useCallback(

        async () => {

            if (actorId === null) {

                return;
            }

            await queryClient.invalidateQueries({

                queryKey: managedUserKeys.all(
                    actorId,
                ),
            });
        },

        [actorId, queryClient],
    );
}

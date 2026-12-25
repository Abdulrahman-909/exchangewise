import { useQuery } from '@tanstack/react-query';

import { useAuth } from './useAuth';

import { dashboardService } from '../services/dashboard';

import type { UserRole } from '../types/auth';


export const dashboardKeys = {

    summary: (
        actorId: number | null,
        role: UserRole | null,
        isActive: boolean,
    ) => [

        actorId,

        'dashboard',

        role,

        isActive,

    ] as const,
};


export function useDashboard() {

    const { user } = useAuth();

    const canView = Boolean(
        user?.is_active,
    );

    return useQuery({

        queryKey: dashboardKeys.summary(

            user?.id ?? null,

            user?.role ?? null,

            canView,
        ),

        queryFn: ({ signal }) => {

            if (!user || !canView) {

                throw new Error(
                    'Dashboard access is unavailable.',
                );
            }

            return dashboardService.getSummary(
                signal,
            );
        },

        enabled: Boolean(
            user && canView,
        ),

        staleTime: 0,

        gcTime: 0,

        retry: false,

        refetchOnMount: true,

        refetchOnWindowFocus: true,

        refetchOnReconnect: true,

        refetchInterval: false,
    });
}

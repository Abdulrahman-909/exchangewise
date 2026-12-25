import { useQuery } from '@tanstack/react-query';

import { useAuth } from './useAuth';

import { settingsService } from '../services/settings';


export const settingsKeys = {

    configuration: (
        actorId: number | null,
    ) => [

        actorId,

        'system-settings',

        'configuration',

    ] as const,
};


export function useSettingsPermissions() {

    const { user } = useAuth();

    return {

        canManage: Boolean(
            user?.is_active &&
            user.role === 'owner'
        ),
    };
}


export function useSystemSettings(
    enabled = true,
) {

    const { user } = useAuth();

    const { canManage } =
        useSettingsPermissions();

    return useQuery({

        queryKey: settingsKeys.configuration(
            user?.id ?? null,
        ),

        queryFn: ({ signal }) => {

            if (!user || !canManage) {

                throw new Error(
                    'You do not have permission to view system settings.',
                );
            }

            return settingsService.get(signal);
        },

        enabled: Boolean(
            enabled &&
            user &&
            canManage
        ),

        staleTime: 0,

        gcTime: 0,

        retry: false,

        refetchOnWindowFocus: false,

        refetchOnReconnect: false,

        refetchInterval: false,
    });
}

import {
    useQuery,
    useMutation,
    useQueryClient,
} from '@tanstack/react-query';

import { useAuth } from './useAuth';
import { treasuryKeys } from './useTreasury';
import { exchangeService } from '../services/exchange';

import type {
    ExchangePreviewRequest,
    ExchangeCreate,
    ExchangeTransactionFilters,
} from '../types/exchange';

const VIEW_ROLES = [
    'owner',
    'manager',
    'accountant',
    'cashier',
];

const MANAGEMENT_ROLES = [
    'owner',
    'manager',
];

export const exchangeKeys = {

    all: ['exchange'] as const,

    transactions: (
        filters: ExchangeTransactionFilters,
    ) => [
        'exchange',
        'transactions',
        filters,
    ] as const,

    detail: (id: number) => [
        'exchange',
        'transaction',
        id,
    ] as const,
};

export function useExchangePermissions() {

    const { user } = useAuth();

    const active = Boolean(user?.is_active);
    const role = user?.role ?? '';

    return {
        canView:
            active && VIEW_ROLES.includes(role),

        canExecute:
            active && MANAGEMENT_ROLES.includes(role),
    };
}

export function useExchangeTransactions(
    filters: ExchangeTransactionFilters = {},
) {

    const { user } = useAuth();
    const { canView } = useExchangePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...exchangeKeys.transactions(filters),
        ],

        queryFn: () =>
            exchangeService.getTransactions(filters),

        enabled: canView,

        staleTime: 10000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}

export function useExchangeTransaction(id: number) {

    const { user } = useAuth();
    const { canView } = useExchangePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...exchangeKeys.detail(id),
        ],

        queryFn: () =>
            exchangeService.getTransaction(id),

        enabled:
            canView &&
            Number.isSafeInteger(id) &&
            id > 0,

        staleTime: 30000,
    });
}

export function useExchangePreview() {

    const { canExecute } = useExchangePermissions();

    return useMutation({

        mutationFn: (data: ExchangePreviewRequest) => {

            if (!canExecute) {
                throw new Error(
                    'Exchange permission denied.',
                );
            }

            return exchangeService.preview(data);
        },

        retry: false,
    });
}

export function useCreateExchangeTransaction() {

    const { user } = useAuth();

    const { canExecute } = useExchangePermissions();

    const queryClient = useQueryClient();

    return useMutation({

        mutationFn: (data: ExchangeCreate) => {

            if (!canExecute) {
                throw new Error(
                    'Exchange permission denied.',
                );
            }

            return exchangeService.createTransaction(data);
        },

        retry: false,

        onSettled: async () => {

            await Promise.all([

                queryClient.invalidateQueries({
                    queryKey: [
                        user?.id,
                        ...exchangeKeys.all,
                    ],
                }),

                queryClient.invalidateQueries({
                    queryKey: [
                        user?.id,
                        ...treasuryKeys.all,
                    ],
                }),

                queryClient.invalidateQueries({
                    queryKey: [
                        user?.id,
                        'accounting',
                    ],
                }),
            ]);
        },
    });
}

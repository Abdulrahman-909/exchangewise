import {
    useQuery,
    useMutation,
    useQueryClient,
} from '@tanstack/react-query';

import { useAuth } from './useAuth';
import { treasuryKeys } from './useTreasury';
import { partnerKeys } from './usePartners';

import { remittanceService } from '../services/remittances';

import type {
    RemittanceFilters,
    RemittanceCreate,
    RemittancePayout,
    RemittanceConfirm,
    RemittanceCancel,
    CommissionPreviewRequest,
    CommissionRuleFilters,
    CommissionRuleCreate,
} from '../types/remittances';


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


function validId(id: number): boolean {

    return Number.isSafeInteger(id) && id > 0;
}


export const remittanceKeys = {

    all: ['remittances'] as const,

    list: (filters: RemittanceFilters) =>
        ['remittances', 'list', filters] as const,

    detail: (id: number) =>
        ['remittances', 'detail', id] as const,

    rules: (filters: CommissionRuleFilters) =>
        ['remittances', 'rules', filters] as const,
};


export function useRemittancePermissions() {

    const { user } = useAuth();

    const active = Boolean(user?.is_active);

    const role = user?.role ?? '';

    return {

        canView:
            active && VIEW_ROLES.includes(role),

        canManage:
            active && MANAGEMENT_ROLES.includes(role),
    };
}


export function useRemittances(
    filters: RemittanceFilters = {},
) {

    const { user } = useAuth();

    const { canView } = useRemittancePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...remittanceKeys.list(filters),
        ],

        queryFn: () =>
            remittanceService.getRemittances(filters),

        enabled: canView,

        staleTime: 10000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function useRemittance(
    id: number,
    enabled = true,
) {

    const { user } = useAuth();

    const { canView } = useRemittancePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...remittanceKeys.detail(id),
        ],

        queryFn: () =>
            remittanceService.getRemittance(id),

        enabled:
            canView &&
            enabled &&
            validId(id),

        staleTime: 10000,
    });
}


export function useCommissionRules(
    filters: CommissionRuleFilters = {},
) {

    const { user } = useAuth();

    const { canView } = useRemittancePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...remittanceKeys.rules(filters),
        ],

        queryFn: () =>
            remittanceService.getCommissionRules(filters),

        enabled: canView,

        staleTime: 15000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function useCommissionPreview() {

    const { canManage } = useRemittancePermissions();

    return useMutation({

        mutationFn: (
            data: CommissionPreviewRequest,
        ) => {

            if (!canManage) {

                throw new Error(
                    'Remittance management permission denied.',
                );
            }

            return remittanceService.preview(data);
        },

        retry: false,

        networkMode: 'always',
    });
}


function useRemittanceMutation<TData, TResult>(
    action: (data: TData) => Promise<TResult>,
    invalidateFinancial = true,
) {

    const { user } = useAuth();

    const { canManage } = useRemittancePermissions();

    const queryClient = useQueryClient();

    return useMutation({

        mutationFn: (data: TData) => {

            if (!canManage) {

                throw new Error(
                    'Remittance management permission denied.',
                );
            }

            return action(data);
        },

        retry: false,

        networkMode: 'always',

        onMutate: () => ({
            userId: user?.id,
        }),

        onSettled: async (
            _data,
            _error,
            _variables,
            context,
        ) => {

            const userId = context?.userId;

            const invalidations = [

                queryClient.invalidateQueries({

                    queryKey: [
                        userId,
                        ...remittanceKeys.all,
                    ],
                }),
            ];

            if (invalidateFinancial) {

                invalidations.push(

                    queryClient.invalidateQueries({

                        queryKey: [
                            userId,
                            ...treasuryKeys.all,
                        ],
                    }),

                    queryClient.invalidateQueries({

                        queryKey: [
                            userId,
                            ...partnerKeys.all,
                        ],
                    }),

                    queryClient.invalidateQueries({

                        queryKey: [
                            userId,
                            'accounting',
                        ],
                    }),
                );
            }

            await Promise.all(invalidations);
        },
    });
}


export function useCreateRemittance() {

    return useRemittanceMutation(

        (data: RemittanceCreate) =>
            remittanceService.register(data),
    );
}


export function usePayoutRemittance() {

    return useRemittanceMutation(

        (request: {
            id: number;
            data: RemittancePayout;
        }) =>

            remittanceService.payout(
                request.id,
                request.data,
            ),
    );
}


export function useConfirmRemittance() {

    return useRemittanceMutation(

        (request: {
            id: number;
            data: RemittanceConfirm;
        }) =>

            remittanceService.confirm(
                request.id,
                request.data,
            ),
    );
}


export function useCancelRemittance() {

    return useRemittanceMutation(

        (request: {
            id: number;
            data: RemittanceCancel;
        }) =>

            remittanceService.cancel(
                request.id,
                request.data,
            ),
    );
}


export function useCreateCommissionRule() {

    return useRemittanceMutation(

        (data: CommissionRuleCreate) =>
            remittanceService.createCommissionRule(data),

        false,
    );
}


export function useDeactivateCommissionRule() {

    return useRemittanceMutation(

        (id: number) =>
            remittanceService.deactivateCommissionRule(id),

        false,
    );
}

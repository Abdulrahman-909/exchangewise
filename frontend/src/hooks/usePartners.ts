import {
    useQuery,
    useMutation,
    useQueryClient,
} from '@tanstack/react-query';

import { useAuth } from './useAuth';
import { partnerService } from '../services/partners';

import type {
    PartnerCreate,
    PartnerUpdate,
    PartnerFilters,
    PartnerAccountCreate,
    PartnerAccountFilters,
    PartnerStatementFilters,
} from '../types/partners';


const VIEW_ROLES = [
    'owner',
    'manager',
    'accountant',
];

const MANAGEMENT_ROLES = [
    'owner',
    'manager',
];


function validId(id: number): boolean {

    return Number.isSafeInteger(id) && id > 0;
}


export const partnerKeys = {

    all: ['partners'] as const,

    list: (filters: PartnerFilters) =>
        ['partners', 'list', filters] as const,

    detail: (id: number) =>
        ['partners', 'detail', id] as const,

    accounts: (filters: PartnerAccountFilters) =>
        ['partners', 'accounts', filters] as const,

    account: (id: number) =>
        ['partners', 'account', id] as const,

    balance: (id: number, asOf?: string) =>
        ['partners', 'balance', id, asOf] as const,

    statement: (
        id: number,
        filters: PartnerStatementFilters,
    ) =>
        ['partners', 'statement', id, filters] as const,
};


export function usePartnerPermissions() {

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


export function usePartners(
    filters: PartnerFilters = {},
) {

    const { user } = useAuth();
    const { canView } = usePartnerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...partnerKeys.list(filters),
        ],

        queryFn: () =>
            partnerService.getPartners(filters),

        enabled: canView,

        staleTime: 15000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function usePartner(id: number) {

    const { user } = useAuth();
    const { canView } = usePartnerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...partnerKeys.detail(id),
        ],

        queryFn: () =>
            partnerService.getPartner(id),

        enabled: canView && validId(id),

        staleTime: 15000,
    });
}


export function usePartnerAccounts(
    filters: PartnerAccountFilters = {},
    enabled = true,
) {

    const { user } = useAuth();
    const { canView } = usePartnerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...partnerKeys.accounts(filters),
        ],

        queryFn: () =>
            partnerService.getAccounts(filters),

        enabled: canView && enabled,

        staleTime: 15000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function usePartnerAccount(id: number) {

    const { user } = useAuth();
    const { canView } = usePartnerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...partnerKeys.account(id),
        ],

        queryFn: () =>
            partnerService.getAccount(id),

        enabled: canView && validId(id),

        staleTime: 15000,
    });
}


export function usePartnerBalance(
    id: number,
    asOf?: string,
) {

    const { user } = useAuth();
    const { canView } = usePartnerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...partnerKeys.balance(id, asOf),
        ],

        queryFn: () =>
            partnerService.getBalance(id, asOf),

        enabled: canView && validId(id),

        staleTime: 10000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function usePartnerStatement(
    id: number,
    filters: PartnerStatementFilters = {},
) {

    const { user } = useAuth();
    const { canView } = usePartnerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...partnerKeys.statement(id, filters),
        ],

        queryFn: () =>
            partnerService.getStatement(id, filters),

        enabled: canView && validId(id),

        staleTime: 10000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


function usePartnerMutation<TData, TResult>(
    action: (data: TData) => Promise<TResult>,
    invalidateAccounting = false,
) {

    const { user } = useAuth();
    const { canManage } = usePartnerPermissions();
    const queryClient = useQueryClient();

    return useMutation({

        mutationFn: (data: TData) => {

            if (!canManage) {

                throw new Error(
                    'Partner management permission denied.',
                );
            }

            return action(data);
        },

        retry: false,

        onSettled: async () => {

            await queryClient.invalidateQueries({

                queryKey: [
                    user?.id,
                    ...partnerKeys.all,
                ],
            });

            if (invalidateAccounting) {

                await queryClient.invalidateQueries({

                    queryKey: [
                        user?.id,
                        'accounting',
                    ],
                });
            }
        },
    });
}


export function useCreatePartner() {

    return usePartnerMutation(
        (data: PartnerCreate) =>
            partnerService.createPartner(data),
    );
}


export function useUpdatePartner() {

    return usePartnerMutation(
        (request: {
            id: number;
            data: PartnerUpdate;
        }) =>
            partnerService.updatePartner(
                request.id,
                request.data,
            ),
    );
}


export function useCreatePartnerAccount() {

    return usePartnerMutation(
        (data: PartnerAccountCreate) =>
            partnerService.createAccount(data),
        true,
    );
}

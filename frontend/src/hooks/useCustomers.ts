import {
    useQuery,
    useMutation,
    useQueryClient,
} from '@tanstack/react-query';

import { useAuth } from './useAuth';
import { treasuryKeys } from './useTreasury';
import { customerService } from '../services/customers';

import type {
    CustomerCreate,
    CustomerUpdate,
    CustomerFilters,
    CustomerAccountCreate,
    CustomerAccountFilters,
    CustomerStatementFilters,
    CustomerTransactionFilters,
    CustomerTransactionCreate,
    CustomerTransactionReverse,
} from '../types/customers';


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


export const customerKeys = {

    all: ['customers'] as const,

    transactions: (filters: CustomerTransactionFilters) =>
        ['customers', 'transactions', filters] as const,

    transaction: (id: number) =>
        ['customers', 'transaction', id] as const,

    list: (filters: CustomerFilters) =>
        ['customers', 'list', filters] as const,

    detail: (id: number) =>
        ['customers', 'detail', id] as const,

    accounts: (filters: CustomerAccountFilters) =>
        ['customers', 'accounts', filters] as const,

    account: (id: number) =>
        ['customers', 'account', id] as const,

    balance: (id: number, asOf?: string) =>
        ['customers', 'balance', id, asOf] as const,

    statement: (
        id: number,
        filters: CustomerStatementFilters,
    ) =>
        ['customers', 'statement', id, filters] as const,
};


export function useCustomerPermissions() {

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


export function useCustomers(
    filters: CustomerFilters = {},
) {

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...customerKeys.list(filters),
        ],

        queryFn: () =>
            customerService.getCustomers(filters),

        enabled: canView,

        staleTime: 15000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function useCustomer(id: number) {

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...customerKeys.detail(id),
        ],

        queryFn: () =>
            customerService.getCustomer(id),

        enabled: canView && validId(id),

        staleTime: 15000,
    });
}


export function useCustomerAccounts(
    filters: CustomerAccountFilters = {},
    enabled = true,
) {

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...customerKeys.accounts(filters),
        ],

        queryFn: () =>
            customerService.getAccounts(filters),

        enabled: canView && enabled,

        staleTime: 15000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function useCustomerAccount(id: number) {

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...customerKeys.account(id),
        ],

        queryFn: () =>
            customerService.getAccount(id),

        enabled: canView && validId(id),

        staleTime: 15000,
    });
}


export function useCustomerBalance(
    id: number,
    asOf?: string,
) {

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...customerKeys.balance(id, asOf),
        ],

        queryFn: () =>
            customerService.getBalance(id, asOf),

        enabled: canView && validId(id),

        staleTime: 10000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function useCustomerStatement(
    id: number,
    filters: CustomerStatementFilters = {},
) {

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...customerKeys.statement(id, filters),
        ],

        queryFn: () =>
            customerService.getStatement(id, filters),

        enabled: canView && validId(id),

        staleTime: 10000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


function useCustomerMutation<TData, TResult>(
    action: (data: TData) => Promise<TResult>,
    invalidateAccounting = false,
    invalidateTreasury = false,
) {

    const { user } = useAuth();
    const { canManage } = useCustomerPermissions();
    const queryClient = useQueryClient();

    return useMutation({

        mutationFn: (data: TData) => {

            if (!canManage) {

                throw new Error(
                    'Customer management permission denied.',
                );
            }

            return action(data);
        },

        retry: false,

        networkMode: 'always',

        onSettled: async () => {

            await queryClient.invalidateQueries({

                queryKey: [
                    user?.id,
                    ...customerKeys.all,
                ],
            });

            if (invalidateTreasury) {

                await queryClient.invalidateQueries({
                    queryKey: [
                        user?.id,
                        ...treasuryKeys.all,
                    ],
                });
            }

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


export function useCreateCustomer() {

    return useCustomerMutation(
        (data: CustomerCreate) =>
            customerService.createCustomer(data),
    );
}


export function useUpdateCustomer() {

    return useCustomerMutation(
        (request: {
            id: number;
            data: CustomerUpdate;
        }) =>
            customerService.updateCustomer(
                request.id,
                request.data,
            ),
    );
}


export function useCreateCustomerAccount() {

    return useCustomerMutation(
        (data: CustomerAccountCreate) =>
            customerService.createAccount(data),
        true,
    );
}



export function useCustomerTransactions(
    filters: CustomerTransactionFilters = {},
    enabled = true,
) {

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...customerKeys.transactions(filters),
        ],

        queryFn: () =>
            customerService.getTransactions(filters),

        enabled: canView && enabled,

        staleTime: 10000,
        refetchInterval: 30000,
        refetchIntervalInBackground: false,
    });
}


export function useCustomerTransaction(id: number) {

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...customerKeys.transaction(id),
        ],

        queryFn: () =>
            customerService.getTransaction(id),

        enabled: canView && validId(id),

        staleTime: 10000,
    });
}


export function useRecordCustomerTransaction() {

    return useCustomerMutation(
        (data: CustomerTransactionCreate) =>
            customerService.recordTransaction(data),
        true,
        true,
    );
}


export function useReverseCustomerTransaction() {

    return useCustomerMutation(
        (request: {
            id: number;
            data: CustomerTransactionReverse;
        }) =>
            customerService.reverseTransaction(
                request.id,
                request.data,
            ),
        true,
        true,
    );
}

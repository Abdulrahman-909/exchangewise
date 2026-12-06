import { useQuery } from '@tanstack/react-query';

import { useAuth } from './useAuth';

import { accountingService } from '../services/accounting';

import type {
    AccountFilters,
} from '../types/accounting';


const ACCOUNTING_ROLES = [
    'owner',
    'manager',
    'accountant',
];


export const accountingKeys = {

    all: ['accounting'] as const,

    accounts: (filters: AccountFilters) =>
        ['accounting', 'accounts', filters] as const,

    allAccounts: (
        filters: Omit<AccountFilters, 'page'>,
    ) =>
        ['accounting', 'all-accounts', filters] as const,

    account: (id: number) =>
        ['accounting', 'account', id] as const,
};


export function useLedgerAccounts(
    filters: AccountFilters = {},
    enabled = true,
) {

    const { user } = useAuth();

    return useQuery({

        queryKey: [
            user?.id,
            ...accountingKeys.accounts(filters),
        ],

        queryFn: () =>
            accountingService.getAccounts(filters),

        enabled: Boolean(
            enabled &&
            user?.is_active &&
            ACCOUNTING_ROLES.includes(user.role)
        ),

        staleTime: 30 * 1000,
    });
}


export function useAllLedgerAccounts(
    filters: Omit<AccountFilters, 'page'> = {},
    enabled = true,
) {

    const { user } = useAuth();

    return useQuery({

        queryKey: [
            user?.id,
            ...accountingKeys.allAccounts(filters),
        ],

        queryFn: () =>
            accountingService.getAllAccounts(filters),

        enabled: Boolean(
            enabled &&
            user?.is_active &&
            ACCOUNTING_ROLES.includes(user.role)
        ),

        staleTime: 30 * 1000,
    });
}


export function useLedgerAccount(id: number) {

    const { user } = useAuth();

    return useQuery({

        queryKey: [
            user?.id,
            ...accountingKeys.account(id),
        ],

        queryFn: () =>
            accountingService.getAccount(id),

        enabled: Boolean(
            user?.is_active &&
            ACCOUNTING_ROLES.includes(user.role) &&
            Number.isSafeInteger(id) &&
            id > 0
        ),

        staleTime: 30 * 1000,
    });
}

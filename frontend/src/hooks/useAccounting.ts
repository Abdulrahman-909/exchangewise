import { useQuery } from '@tanstack/react-query';

import { useAuth } from './useAuth';

import { accountingService } from '../services/accounting';

import type {
    AccountFilters,
    JournalFilters,
    AccountBalanceFilters,
    LedgerStatementFilters,
} from '../types/accounting';


const ACCOUNTING_ROLES = [
    'owner',
    'manager',
    'accountant',
];


export const accountingKeys = {

    all: ['accounting'] as const,


    journals: (filters: JournalFilters) =>
        ['accounting', 'journals', filters] as const,

    journal: (id: number) =>
        ['accounting', 'journal', id] as const,

    balance: (id: number, asOf?: string) =>
        ['accounting', 'balance', id, asOf] as const,

    balances: (filters: AccountBalanceFilters) =>
        ['accounting', 'balances', filters] as const,

    statement: (
        id: number,
        filters: LedgerStatementFilters,
    ) =>
        ['accounting', 'statement', id, filters] as const,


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


export function useAccountingPermissions() {

    const { user } = useAuth();

    return {

        canView: Boolean(

            user?.is_active &&

            ACCOUNTING_ROLES.includes(user.role)
        ),
    };
}


function validAccountingId(id: number): boolean {

    return Number.isSafeInteger(id) && id > 0;
}


function useAccountingRead<T>(
    key: readonly unknown[],
    action: () => Promise<T>,
    enabled = true,
) {

    const { user } = useAuth();

    const canView = Boolean(

        user?.is_active &&

        ACCOUNTING_ROLES.includes(user.role)
    );

    return useQuery({

        queryKey: [

            user?.id,

            ...key,
        ],

        queryFn: action,

        enabled: canView && enabled,

        staleTime: 10000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function useJournalEntries(
    filters: JournalFilters = {},
    enabled = true,
) {

    return useAccountingRead(

        accountingKeys.journals(filters),

        () => accountingService.getJournals(filters),

        enabled,
    );
}


export function useJournalEntry(
    id: number,
) {

    return useAccountingRead(

        accountingKeys.journal(id),

        () => accountingService.getJournal(id),

        validAccountingId(id),
    );
}


export function useLedgerAccountBalance(
    id: number,
    asOf?: string,
) {

    return useAccountingRead(

        accountingKeys.balance(id, asOf),

        () => accountingService.getAccountBalance(
            id,
            asOf,
        ),

        validAccountingId(id),
    );
}


export function useAccountingBalances(
    filters: AccountBalanceFilters = {},
    enabled = true,
) {

    return useAccountingRead(

        accountingKeys.balances(filters),

        () => accountingService.getBalances(filters),

        enabled,
    );
}


export function useAccountStatement(
    id: number,
    filters: LedgerStatementFilters = {},
    enabled = true,
) {

    return useAccountingRead(

        accountingKeys.statement(id, filters),

        () => accountingService.getAccountStatement(
            id,
            filters,
        ),

        enabled && validAccountingId(id),
    );
}

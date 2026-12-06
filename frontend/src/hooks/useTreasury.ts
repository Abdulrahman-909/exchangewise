import {
    useQuery,
    useMutation,
    useQueryClient,
} from '@tanstack/react-query';

import { useAuth } from './useAuth';

import { treasuryService } from '../services/treasury';

import type {
    CashRegisterFilters,
    CashRegisterCreate,
    CashRegisterUpdate,
    RegisterAccountFilters,
    RegisterAccountCreate,
    CashSessionFilters,
    CashSessionOpen,
    CashSessionClose,
    CashCountFilters,
    CashCountCreate,
    CashMovementCreate,
    CashTransferCreate,
    CashTransactionFilters,
    AllRegisterBalanceFilters,
    RegisterBalanceFilters,
} from '../types/treasury';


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

const OPERATION_ROLES = [
    'owner',
    'manager',
    'cashier',
];


export const treasuryKeys = {

    all: ['treasury'] as const,

    registers: (filters: CashRegisterFilters) =>
        ['treasury', 'registers', filters] as const,

    accounts: (filters: RegisterAccountFilters) =>
        ['treasury', 'accounts', filters] as const,

    sessions: (filters: CashSessionFilters) =>
        ['treasury', 'sessions', filters] as const,

    counts: (filters: CashCountFilters) =>
        ['treasury', 'counts', filters] as const,

    transactions: (filters: CashTransactionFilters) =>
        ['treasury', 'transactions', filters] as const,

    balances: (filters: AllRegisterBalanceFilters) =>
        ['treasury', 'balances', filters] as const,

    registerBalances: (
        id: number,
        filters: RegisterBalanceFilters,
    ) =>
        ['treasury', 'register-balances', id, filters] as const,

    sessionBalance: (
        sessionId: number,
        accountId: number,
    ) =>
        [
            'treasury',
            'session-balance',
            sessionId,
            accountId,
        ] as const,
};


function validId(id: number): boolean {

    return Number.isSafeInteger(id) && id > 0;
}


export function useTreasuryPermissions() {

    const { user } = useAuth();

    const active = Boolean(user?.is_active);

    const role = user?.role ?? '';

    return {

        canView:
            active && VIEW_ROLES.includes(role),

        canManage:
            active && MANAGEMENT_ROLES.includes(role),

        canOperate:
            active && OPERATION_ROLES.includes(role),

        canMoveCash:
            active && MANAGEMENT_ROLES.includes(role),

        canApproveDiscrepancy:
            active && MANAGEMENT_ROLES.includes(role),
    };
}


function useTreasuryQuery<T>(
    key: readonly unknown[],
    queryFn: () => Promise<T>,
    enabled = true,
    refresh = false,
) {

    const { user } = useAuth();

    const canView = Boolean(
        user?.is_active &&
        VIEW_ROLES.includes(user.role)
    );

    return useQuery({

        queryKey: [user?.id, ...key],

        queryFn,

        enabled: canView && enabled,

        staleTime: refresh
            ? 10 * 1000
            : 30 * 1000,

        refetchInterval: refresh
            ? 30 * 1000
            : false,

        refetchIntervalInBackground: false,
    });
}


// Register queries

export function useCashRegisters(
    filters: CashRegisterFilters = {},
) {

    return useTreasuryQuery(
        treasuryKeys.registers(filters),
        () => treasuryService.getRegisters(filters),
    );
}


export function useRegisterAccounts(
    filters: RegisterAccountFilters = {},
) {

    return useTreasuryQuery(
        treasuryKeys.accounts(filters),
        () => treasuryService.getRegisterAccounts(filters),
    );
}


// Session queries

export function useCashSessions(
    filters: CashSessionFilters = {},
) {

    return useTreasuryQuery(
        treasuryKeys.sessions(filters),
        () => treasuryService.getSessions(filters),
        true,
        true,
    );
}


export function useCashSession(id: number) {

    return useTreasuryQuery(
        ['treasury', 'session', id],
        () => treasuryService.getSession(id),
        validId(id),
        true,
    );
}


// Cash count queries

export function useCashCounts(
    filters: CashCountFilters = {},
    enabled = true,
) {

    return useTreasuryQuery(
        treasuryKeys.counts(filters),
        () => treasuryService.getCounts(filters),
        enabled,
        true,
    );
}


// Transaction queries

export function useCashTransactions(
    filters: CashTransactionFilters = {},
) {

    return useTreasuryQuery(
        treasuryKeys.transactions(filters),
        () => treasuryService.getTransactions(filters),
        true,
        true,
    );
}


export function useCashTransaction(id: number) {

    return useTreasuryQuery(
        ['treasury', 'transaction', id],
        () => treasuryService.getTransaction(id),
        validId(id),
    );
}


// Balance queries

export function useTreasuryBalances(
    filters: AllRegisterBalanceFilters = {},
) {

    return useTreasuryQuery(
        treasuryKeys.balances(filters),
        () => treasuryService.getAllBalances(filters),
        true,
        true,
    );
}


export function useRegisterBalances(
    registerId: number,
    filters: RegisterBalanceFilters = {},
) {

    return useTreasuryQuery(
        treasuryKeys.registerBalances(
            registerId,
            filters,
        ),
        () => treasuryService.getRegisterBalances(
            registerId,
            filters,
        ),
        validId(registerId),
        true,
    );
}


export function useRegisterAccountBalance(
    accountId: number,
    asOf?: string,
) {

    return useTreasuryQuery(
        ['treasury', 'account-balance', accountId, asOf],
        () => treasuryService.getRegisterAccountBalance(
            accountId,
            asOf,
        ),
        validId(accountId),
        true,
    );
}


export function useSessionBalance(
    sessionId: number,
    registerAccountId: number,
) {

    return useTreasuryQuery(
        treasuryKeys.sessionBalance(
            sessionId,
            registerAccountId,
        ),
        () => treasuryService.getSessionBalance(
            sessionId,
            registerAccountId,
        ),
        validId(sessionId) &&
        validId(registerAccountId),
        true,
    );
}


// Shared mutation infrastructure

function useTreasuryMutation<TData, TVariables>(
    operation: (data: TVariables) => Promise<TData>,
    allowedRoles: readonly string[],
) {

    const { user } = useAuth();

    const queryClient = useQueryClient();

    return useMutation({

        mutationFn: (data: TVariables) => {

            if (
                !user?.is_active ||
                !allowedRoles.includes(user.role)
            ) {

                throw new Error(
                    'You do not have permission to perform this operation.'
                );
            }

            return operation(data);
        },

        retry: false,

        onSettled: async () => {

            await queryClient.invalidateQueries({

                queryKey: [
                    user?.id,
                    ...treasuryKeys.all,
                ],
            });
        },
    });
}


// Register mutations

export function useCreateCashRegister() {

    return useTreasuryMutation(
        (data: CashRegisterCreate) =>
            treasuryService.createRegister(data),
        MANAGEMENT_ROLES,
    );
}


export function useUpdateCashRegister() {

    return useTreasuryMutation(
        (input: {
            id: number;
            data: CashRegisterUpdate;
        }) =>
            treasuryService.updateRegister(
                input.id,
                input.data,
            ),
        MANAGEMENT_ROLES,
    );
}


export function useCreateRegisterAccount() {

    return useTreasuryMutation(
        (data: RegisterAccountCreate) =>
            treasuryService.createRegisterAccount(data),
        MANAGEMENT_ROLES,
    );
}


// Session mutations

export function useOpenCashSession() {

    return useTreasuryMutation(
        (data: CashSessionOpen) =>
            treasuryService.openSession(data),
        OPERATION_ROLES,
    );
}


export function useCloseCashSession() {

    return useTreasuryMutation(
        (input: {
            id: number;
            data: CashSessionClose;
        }) =>
            treasuryService.closeSession(
                input.id,
                input.data,
            ),
        OPERATION_ROLES,
    );
}


// Cash count mutations

export function useRecordOpeningCount() {

    return useTreasuryMutation(
        (data: CashCountCreate) =>
            treasuryService.recordOpeningCount(data),
        OPERATION_ROLES,
    );
}


export function useRecordClosingCount() {

    return useTreasuryMutation(
        (data: CashCountCreate) =>
            treasuryService.recordClosingCount(data),
        OPERATION_ROLES,
    );
}


// Financial movement mutations

export function useCashIn() {

    return useTreasuryMutation(
        (data: CashMovementCreate) =>
            treasuryService.cashIn(data),
        MANAGEMENT_ROLES,
    );
}


export function useCashOut() {

    return useTreasuryMutation(
        (data: CashMovementCreate) =>
            treasuryService.cashOut(data),
        MANAGEMENT_ROLES,
    );
}


export function useCashTransfer() {

    return useTreasuryMutation(
        (data: CashTransferCreate) =>
            treasuryService.cashTransfer(data),
        MANAGEMENT_ROLES,
    );
}

import {
    useQuery,
    useMutation,
    useQueryClient,
} from '@tanstack/react-query';

import { useAuth } from './useAuth';
import { treasuryKeys } from './useTreasury';
import { expenseService } from '../services/expenses';

import type {
    ExpenseCategoryCreate,
    ExpenseCategoryUpdate,
    ExpenseCategoryFilters,
    ExpenseTransactionFilters,
    ExpenseTransactionCreate,
    ExpenseTransactionReverse,
} from '../types/expenses';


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


export const expenseKeys = {

    all: ['expenses'] as const,

    categories: (filters: ExpenseCategoryFilters) =>
        ['expenses', 'categories', filters] as const,

    category: (id: number) =>
        ['expenses', 'category', id] as const,

    transactions: (filters: ExpenseTransactionFilters) =>
        ['expenses', 'transactions', filters] as const,

    transaction: (id: number) =>
        ['expenses', 'transaction', id] as const,
};


export function useExpensePermissions() {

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


export function useExpenseCategories(
    filters: ExpenseCategoryFilters = {},
    enabled = true,
) {

    const { user } = useAuth();
    const { canView } = useExpensePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...expenseKeys.categories(filters),
        ],

        queryFn: () =>
            expenseService.getCategories(filters),

        enabled: canView && enabled,

        staleTime: 15000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function useExpenseCategory(id: number) {

    const { user } = useAuth();
    const { canView } = useExpensePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...expenseKeys.category(id),
        ],

        queryFn: () =>
            expenseService.getCategory(id),

        enabled: canView && validId(id),

        staleTime: 15000,
    });
}


export function useExpenseTransactions(
    filters: ExpenseTransactionFilters = {},
    enabled = true,
) {

    const { user } = useAuth();
    const { canView } = useExpensePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...expenseKeys.transactions(filters),
        ],

        queryFn: () =>
            expenseService.getTransactions(filters),

        enabled: canView && enabled,

        staleTime: 10000,

        refetchInterval: 30000,

        refetchIntervalInBackground: false,
    });
}


export function useExpenseTransaction(id: number) {

    const { user } = useAuth();
    const { canView } = useExpensePermissions();

    return useQuery({

        queryKey: [
            user?.id,
            ...expenseKeys.transaction(id),
        ],

        queryFn: () =>
            expenseService.getTransaction(id),

        enabled: canView && validId(id),

        staleTime: 10000,
    });
}


function useExpenseMutation<TData, TResult>(
    action: (data: TData) => Promise<TResult>,
    financial = false,
) {

    const { user } = useAuth();
    const { canManage } = useExpensePermissions();
    const queryClient = useQueryClient();

    return useMutation({

        mutationFn: (data: TData) => {

            if (!canManage) {

                throw new Error(
                    'Expense management permission denied.',
                );
            }

            return action(data);
        },

        retry: false,

        networkMode: 'always',

        onSettled: async () => {

            const updates = [

                queryClient.invalidateQueries({

                    queryKey: [
                        user?.id,
                        ...expenseKeys.all,
                    ],
                }),
            ];

            if (financial) {

                updates.push(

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
                );
            }

            await Promise.all(updates);
        },
    });
}


export function useCreateExpenseCategory() {

    return useExpenseMutation(

        (data: ExpenseCategoryCreate) =>
            expenseService.createCategory(data),
    );
}


export function useUpdateExpenseCategory() {

    return useExpenseMutation(

        (request: {
            id: number;
            data: ExpenseCategoryUpdate;
        }) =>
            expenseService.updateCategory(
                request.id,
                request.data,
            ),
    );
}


export function useRecordExpenseTransaction() {

    return useExpenseMutation(

        (data: ExpenseTransactionCreate) =>
            expenseService.recordTransaction(data),

        true,
    );
}


export function useReverseExpenseTransaction() {

    return useExpenseMutation(

        (request: {
            id: number;
            data: ExpenseTransactionReverse;
        }) =>
            expenseService.reverseTransaction(
                request.id,
                request.data,
            ),

        true,
    );
}

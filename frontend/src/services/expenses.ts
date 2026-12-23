import api from './api';
import { authService } from './auth';

import type {
    ExpenseCategory,
    ExpenseCategoryCreate,
    ExpenseCategoryUpdate,
    ExpenseCategoryFilters,
    ExpenseCategoryListResponse,
    ExpenseTransaction,
    ExpenseTransactionCreate,
    ExpenseTransactionReverse,
    ExpenseTransactionFilters,
    ExpenseTransactionListResponse,
} from '../types/expenses';


async function get<T>(
    path: string,
    params?: object,
): Promise<T> {

    const response = await api.get<T>(
        `expenses/${path}`,
        { params },
    );

    return response.data;
}


async function write<T>(
    method: 'post' | 'patch',
    path: string,
    data: object,
): Promise<T> {

    const { csrfToken } =
        await authService.getCSRFToken();

    const response = await api.request<T>({

        method,
        url: `expenses/${path}`,
        data,

        headers: {
            'X-CSRFToken': csrfToken,
        },
    });

    return response.data;
}


export const expenseService = {

    getCategories(
        filters: ExpenseCategoryFilters = {},
    ) {

        return get<ExpenseCategoryListResponse>(
            'categories/',
            filters,
        );
    },

    getCategory(id: number) {

        return get<ExpenseCategory>(
            `categories/${id}/`,
        );
    },

    createCategory(
        data: ExpenseCategoryCreate,
    ) {

        return write<ExpenseCategory>(
            'post',
            'categories/',
            data,
        );
    },

    updateCategory(
        id: number,
        data: ExpenseCategoryUpdate,
    ) {

        return write<ExpenseCategory>(
            'patch',
            `categories/${id}/`,
            data,
        );
    },

    getTransactions(
        filters: ExpenseTransactionFilters = {},
    ) {

        return get<ExpenseTransactionListResponse>(
            'transactions/',
            filters,
        );
    },

    getTransaction(id: number) {

        return get<ExpenseTransaction>(
            `transactions/${id}/`,
        );
    },

    recordTransaction(
        data: ExpenseTransactionCreate,
    ) {

        return write<ExpenseTransaction>(
            'post',
            'transactions/',
            data,
        );
    },

    reverseTransaction(
        id: number,
        data: ExpenseTransactionReverse,
    ) {

        return write<ExpenseTransaction>(
            'post',
            `transactions/${id}/reverse/`,
            data,
        );
    },
};

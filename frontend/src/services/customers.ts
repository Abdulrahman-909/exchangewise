import api from './api';
import { authService } from './auth';

import type {
    Customer,
    CustomerCreate,
    CustomerUpdate,
    CustomerFilters,
    CustomerListResponse,
    CustomerAccount,
    CustomerAccountCreate,
    CustomerAccountFilters,
    CustomerAccountListResponse,
    CustomerBalance,
    CustomerStatementFilters,
    CustomerStatementResponse,
    CustomerTransaction,
    CustomerTransactionCreate,
    CustomerTransactionReverse,
    CustomerTransactionFilters,
    CustomerTransactionListResponse,
} from '../types/customers';


async function get<T>(
    path: string,
    params?: object,
): Promise<T> {

    const response = await api.get<T>(
        `customers/${path}`,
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
        url: `customers/${path}`,
        data,
        headers: {
            'X-CSRFToken': csrfToken,
        },
    });

    return response.data;
}


export const customerService = {

    getCustomers(filters: CustomerFilters = {}) {

        return get<CustomerListResponse>(
            '',
            filters,
        );
    },

    getCustomer(id: number) {

        return get<Customer>(
            `${id}/`,
        );
    },

    createCustomer(data: CustomerCreate) {

        return write<Customer>(
            'post',
            '',
            data,
        );
    },

    updateCustomer(
        id: number,
        data: CustomerUpdate,
    ) {

        return write<Customer>(
            'patch',
            `${id}/`,
            data,
        );
    },

    getAccounts(
        filters: CustomerAccountFilters = {},
    ) {

        return get<CustomerAccountListResponse>(
            'accounts/',
            filters,
        );
    },

    getAccount(id: number) {

        return get<CustomerAccount>(
            `accounts/${id}/`,
        );
    },

    createAccount(data: CustomerAccountCreate) {

        return write<CustomerAccount>(
            'post',
            'accounts/',
            data,
        );
    },

    getBalance(
        id: number,
        asOf?: string,
    ) {

        return get<CustomerBalance>(
            `accounts/${id}/balance/`,
            asOf ? { as_of: asOf } : {},
        );
    },

    getStatement(
        id: number,
        filters: CustomerStatementFilters = {},
    ) {

        return get<CustomerStatementResponse>(
            `accounts/${id}/statement/`,
            filters,
        );
    },


    getTransactions(
        filters: CustomerTransactionFilters = {},
    ) {

        return get<CustomerTransactionListResponse>(
            'transactions/',
            filters,
        );
    },

    getTransaction(id: number) {

        return get<CustomerTransaction>(
            `transactions/${id}/`,
        );
    },

    recordTransaction(
        data: CustomerTransactionCreate,
    ) {

        return write<CustomerTransaction>(
            'post',
            'transactions/',
            data,
        );
    },

    reverseTransaction(
        id: number,
        data: CustomerTransactionReverse,
    ) {

        return write<CustomerTransaction>(
            'post',
            `transactions/${id}/reverse/`,
            data,
        );
    },
};

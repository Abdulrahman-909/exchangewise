import api from './api';
import { authService } from './auth';

import type {
    ExchangePreviewRequest,
    ExchangePreview,
    ExchangeCreate,
    ExchangeTransaction,
    ExchangeTransactionFilters,
    ExchangeTransactionListResponse,
} from '../types/exchange';

async function get<T>(
    path: string,
    params?: object,
): Promise<T> {

    const response = await api.get<T>(
        `exchange/${path}`,
        { params },
    );

    return response.data;
}

async function post<T>(
    path: string,
    data: object,
): Promise<T> {

    const { csrfToken } =
        await authService.getCSRFToken();

    const response = await api.post<T>(
        `exchange/${path}`,
        data,
        {
            headers: {
                'X-CSRFToken': csrfToken,
            },
        },
    );

    return response.data;
}

export const exchangeService = {

    preview(data: ExchangePreviewRequest) {

        return post<ExchangePreview>(
            'preview/',
            data,
        );
    },

    createTransaction(data: ExchangeCreate) {

        return post<ExchangeTransaction>(
            'transactions/',
            data,
        );
    },

    getTransactions(
        filters: ExchangeTransactionFilters = {},
    ) {

        return get<ExchangeTransactionListResponse>(
            'transactions/',
            filters,
        );
    },

    getTransaction(id: number) {

        return get<ExchangeTransaction>(
            `transactions/${id}/`,
        );
    },
};

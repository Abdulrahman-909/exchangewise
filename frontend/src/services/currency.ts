
import api from './api';

import { authService } from './auth';

import type {
    CurrencyFilters,
    CurrencyListResponse,
    ExchangeRate,
    ExchangeRateCreate,
    ExchangeRateFilters,
    ExchangeRateListResponse,
    CurrentExchangeRateFilters,
} from '../types/currency';


export const currencyService = {

    async getCurrencies(
        filters: CurrencyFilters = {},
    ): Promise<CurrencyListResponse> {

        const response = await api.get<CurrencyListResponse>(
            'currencies/',
            {
                params: filters,
            },
        );

        return response.data;
    },


    async getExchangeRates(
        filters: ExchangeRateFilters = {},
    ): Promise<ExchangeRateListResponse> {

        const response = await api.get<ExchangeRateListResponse>(
            'currencies/rates/',
            {
                params: filters,
            },
        );

        return response.data;
    },


    async getCurrentRates(
        filters: CurrentExchangeRateFilters = {},
    ): Promise<ExchangeRateListResponse> {

        const response = await api.get<ExchangeRateListResponse>(
            'currencies/rates/current/',
            {
                params: filters,
            },
        );

        return response.data;
    },


    async getExchangeRate(
        id: number,
    ): Promise<ExchangeRate> {

        const response = await api.get<ExchangeRate>(
            `currencies/rates/${id}/`,
        );

        return response.data;
    },


    async createExchangeRate(
        data: ExchangeRateCreate,
    ): Promise<ExchangeRate> {

        const { csrfToken } =
            await authService.getCSRFToken();

        const response = await api.post<ExchangeRate>(
            'currencies/rates/',
            data,
            {
                headers: {
                    'X-CSRFToken': csrfToken,
                },
            },
        );

        return response.data;
    },

};

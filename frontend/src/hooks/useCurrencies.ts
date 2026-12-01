
import {
    useQuery,
    useMutation,
    useQueryClient,
} from '@tanstack/react-query';

import { currencyService } from '../services/currency';

import { useAuth } from './useAuth';

import type {
    CurrencyFilters,
    ExchangeRateFilters,
    CurrentExchangeRateFilters,
    ExchangeRateCreate,
} from '../types/currency';


export const currencyKeys = {

    all: ['currencies'] as const,

    lists: () =>
        [...currencyKeys.all, 'list'] as const,

    list: (filters: CurrencyFilters) =>
        [...currencyKeys.lists(), filters] as const,

    rates: () =>
        [...currencyKeys.all, 'rates'] as const,

    histories: () =>
        [...currencyKeys.rates(), 'history'] as const,

    history: (filters: ExchangeRateFilters) =>
        [...currencyKeys.histories(), filters] as const,

    currentRates: () =>
        [...currencyKeys.rates(), 'current'] as const,

    current: (filters: CurrentExchangeRateFilters) =>
        [...currencyKeys.currentRates(), filters] as const,

    detail: (id: number) =>
        [...currencyKeys.rates(), 'detail', id] as const,

};


export function useCurrencies(
    filters: CurrencyFilters = {},
) {

    const { user } = useAuth();

    return useQuery({

        queryKey: [
            user?.id,
            ...currencyKeys.list(filters),
        ],

        queryFn: () =>
            currencyService.getCurrencies(filters),

        enabled: Boolean(
            user?.is_active &&
            user.role !== 'viewer'
        ),

        staleTime: 5 * 60 * 1000,

    });

}


export function useCurrentRates(
    filters: CurrentExchangeRateFilters = {},
) {

    const { user } = useAuth();

    return useQuery({

        queryKey: [
            user?.id,
            ...currencyKeys.current(filters),
        ],

        queryFn: () =>
            currencyService.getCurrentRates(filters),

        enabled: Boolean(
            user?.is_active &&
            user.role !== 'viewer'
        ),

        staleTime: 15 * 1000,

        refetchInterval: 30 * 1000,

        refetchIntervalInBackground: false,

    });

}


export function useExchangeRates(
    filters: ExchangeRateFilters = {},
) {

    const { user } = useAuth();

    return useQuery({

        queryKey: [
            user?.id,
            ...currencyKeys.history(filters),
        ],

        queryFn: () =>
            currencyService.getExchangeRates(filters),

        enabled: Boolean(
            user?.is_active &&
            user.role !== 'viewer'
        ),

    });

}


export function useExchangeRate(id: number) {

    const { user } = useAuth();

    return useQuery({

        queryKey: [
            user?.id,
            ...currencyKeys.detail(id),
        ],

        queryFn: () =>
            currencyService.getExchangeRate(id),

        enabled: Boolean(
            user?.is_active &&
            user.role !== 'viewer' &&
            Number.isInteger(id) &&
            id > 0
        ),

    });

}


export function useCreateExchangeRate() {

    const queryClient = useQueryClient();

    const { user } = useAuth();

    return useMutation({

        mutationFn: (data: ExchangeRateCreate) => {

            if (
                !user?.is_active ||
                !['owner', 'manager'].includes(user.role)
            ) {
                throw new Error(
                    'You do not have permission to register exchange rates.'
                );
            }

            return currencyService.createExchangeRate(data);

        },

        onSuccess: async () => {

            await queryClient.invalidateQueries({

                queryKey: [
                    user?.id,
                    ...currencyKeys.rates(),
                ],

            });

        },

    });

}

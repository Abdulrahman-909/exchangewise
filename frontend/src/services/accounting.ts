import api from './api';

import type {
    LedgerAccount,
    AccountFilters,
    AccountListResponse,
} from '../types/accounting';


export const accountingService = {

    async getAccounts(
        filters: AccountFilters = {},
    ): Promise<AccountListResponse> {

        const response =
            await api.get<AccountListResponse>(
                'accounting/accounts/',
                { params: filters },
            );

        return response.data;
    },


    async getAccount(
        id: number,
    ): Promise<LedgerAccount> {

        const response =
            await api.get<LedgerAccount>(
                `accounting/accounts/${id}/`,
            );

        return response.data;
    },


    async getAllAccounts(
        filters: Omit<AccountFilters, 'page'> = {},
    ): Promise<LedgerAccount[]> {

        const accounts = new Map<number, LedgerAccount>();

        let page = 1;

        while (true) {

            const response =
                await accountingService.getAccounts({
                    ...filters,
                    page,
                });

            if (!Array.isArray(response.results)) {
                throw new Error(
                    'Invalid account list response.'
                );
            }

            for (const account of response.results) {
                accounts.set(account.id, account);
            }

            if (!response.next) {
                break;
            }

            if (
                response.results.length === 0 ||
                page >= 1000
            ) {
                throw new Error(
                    'Account pagination could not be completed.'
                );
            }

            page += 1;
        }

        return Array.from(accounts.values());
    },
};

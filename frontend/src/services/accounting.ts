import api from './api';

import type {
    LedgerAccount,
    AccountFilters,
    AccountListResponse,
    JournalFilters,
    JournalListResponse,
    JournalEntryDetail,
    AccountBalance,
    AccountBalanceFilters,
    LedgerStatement,
    LedgerStatementFilters,
} from '../types/accounting';


export const accountingService = {

    async getJournals(
        filters: JournalFilters = {},
    ): Promise<JournalListResponse> {

        const response =
            await api.get<JournalListResponse>(

                'accounting/journals/',

                { params: filters },
            );

        return response.data;
    },


    async getJournal(
        id: number,
    ): Promise<JournalEntryDetail> {

        const response =
            await api.get<JournalEntryDetail>(

                `accounting/journals/${id}/`,
            );

        return response.data;
    },


    async getAccountBalance(
        id: number,
        asOf?: string,
    ): Promise<AccountBalance> {

        const response =
            await api.get<AccountBalance>(

                `accounting/accounts/${id}/balance/`,

                {
                    params: asOf
                        ? { as_of: asOf }
                        : {},
                },
            );

        return response.data;
    },


    async getBalances(
        filters: AccountBalanceFilters = {},
    ): Promise<AccountBalance[]> {

        const response =
            await api.get<AccountBalance[]>(

                'accounting/balances/',

                { params: filters },
            );

        return response.data;
    },


    async getAccountStatement(
        id: number,
        filters: LedgerStatementFilters = {},
    ): Promise<LedgerStatement> {

        const response =
            await api.get<LedgerStatement>(

                `accounting/accounts/${id}/statement/`,

                { params: filters },
            );

        return response.data;
    },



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

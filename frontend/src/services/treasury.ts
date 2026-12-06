import api from './api';

import { authService } from './auth';

import type {
    CashRegister,
    CashRegisterCreate,
    CashRegisterUpdate,
    CashRegisterFilters,
    CashRegisterAccount,
    RegisterAccountCreate,
    RegisterAccountFilters,
    CashSession,
    CashSessionOpen,
    CashSessionClose,
    CashSessionFilters,
    CashTransaction,
    CashMovementCreate,
    CashTransferCreate,
    CashTransactionFilters,
    CashTransactionListResponse,
    CashCount,
    CashCountCreate,
    CashCountFilters,
    RegisterBalance,
    RegisterBalanceFilters,
    AllRegisterBalanceFilters,
    SessionBalance,
} from '../types/treasury';


async function get<T>(
    path: string,
    params?: object,
): Promise<T> {

    const response = await api.get<T>(
        `treasury/${path}`,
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
        url: `treasury/${path}`,
        data,
        headers: {
            'X-CSRFToken': csrfToken,
        },
    });

    return response.data;
}


export const treasuryService = {

    // Cash registers

    getRegisters(
        filters: CashRegisterFilters = {},
    ) {
        return get<CashRegister[]>(
            'registers/',
            filters,
        );
    },

    getRegister(id: number) {
        return get<CashRegister>(
            `registers/${id}/`,
        );
    },

    createRegister(data: CashRegisterCreate) {
        return write<CashRegister>(
            'post',
            'registers/',
            data,
        );
    },

    updateRegister(
        id: number,
        data: CashRegisterUpdate,
    ) {
        return write<CashRegister>(
            'patch',
            `registers/${id}/`,
            data,
        );
    },


    // Register currency accounts

    getRegisterAccounts(
        filters: RegisterAccountFilters = {},
    ) {
        return get<CashRegisterAccount[]>(
            'register-accounts/',
            filters,
        );
    },

    getRegisterAccount(id: number) {
        return get<CashRegisterAccount>(
            `register-accounts/${id}/`,
        );
    },

    createRegisterAccount(
        data: RegisterAccountCreate,
    ) {
        return write<CashRegisterAccount>(
            'post',
            'register-accounts/',
            data,
        );
    },


    // Cash sessions

    getSessions(
        filters: CashSessionFilters = {},
    ) {
        return get<CashSession[]>(
            'sessions/',
            filters,
        );
    },

    getSession(id: number) {
        return get<CashSession>(
            `sessions/${id}/`,
        );
    },

    openSession(data: CashSessionOpen) {
        return write<CashSession>(
            'post',
            'sessions/open/',
            data,
        );
    },

    closeSession(
        id: number,
        data: CashSessionClose = {},
    ) {
        return write<CashSession>(
            'post',
            `sessions/${id}/close/`,
            data,
        );
    },


    // Cash counts

    getCounts(
        filters: CashCountFilters = {},
    ) {
        return get<CashCount[]>(
            'counts/',
            filters,
        );
    },

    getCount(id: number) {
        return get<CashCount>(
            `counts/${id}/`,
        );
    },

    recordOpeningCount(
        data: CashCountCreate,
    ) {
        return write<CashCount>(
            'post',
            'counts/opening/',
            data,
        );
    },

    recordClosingCount(
        data: CashCountCreate,
    ) {
        return write<CashCount>(
            'post',
            'counts/closing/',
            data,
        );
    },


    // Cash movements

    cashIn(data: CashMovementCreate) {
        return write<CashTransaction>(
            'post',
            'transactions/cash-in/',
            data,
        );
    },

    cashOut(data: CashMovementCreate) {
        return write<CashTransaction>(
            'post',
            'transactions/cash-out/',
            data,
        );
    },

    cashTransfer(data: CashTransferCreate) {
        return write<CashTransaction>(
            'post',
            'transactions/transfer/',
            data,
        );
    },


    // Transaction history

    getTransactions(
        filters: CashTransactionFilters = {},
    ) {
        return get<CashTransactionListResponse>(
            'transactions/',
            filters,
        );
    },

    getTransaction(id: number) {
        return get<CashTransaction>(
            `transactions/${id}/`,
        );
    },


    // Financial balances

    getAllBalances(
        filters: AllRegisterBalanceFilters = {},
    ) {
        return get<RegisterBalance[]>(
            'balances/',
            filters,
        );
    },

    getRegisterBalances(
        id: number,
        filters: RegisterBalanceFilters = {},
    ) {
        return get<RegisterBalance[]>(
            `registers/${id}/balances/`,
            filters,
        );
    },

    getRegisterAccountBalance(
        id: number,
        asOf?: string,
    ) {
        return get<RegisterBalance>(
            `register-accounts/${id}/balance/`,
            asOf ? { as_of: asOf } : undefined,
        );
    },

    getSessionBalance(
        sessionId: number,
        registerAccountId: number,
    ) {
        return get<SessionBalance>(
            `sessions/${sessionId}/balance/`,
            {
                register_account_id:
                    registerAccountId,
            },
        );
    },
};

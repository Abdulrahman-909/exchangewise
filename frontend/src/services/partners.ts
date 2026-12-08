import api from './api';
import { authService } from './auth';

import type {
    Partner,
    PartnerCreate,
    PartnerUpdate,
    PartnerFilters,
    PartnerListResponse,
    PartnerAccount,
    PartnerAccountCreate,
    PartnerAccountFilters,
    PartnerAccountListResponse,
    PartnerBalance,
    PartnerStatementFilters,
    PartnerStatementResponse,
} from '../types/partners';


async function get<T>(
    path: string,
    params?: object,
): Promise<T> {

    const response = await api.get<T>(
        `partners/${path}`,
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
        url: `partners/${path}`,
        data,
        headers: {
            'X-CSRFToken': csrfToken,
        },
    });

    return response.data;
}


export const partnerService = {

    getPartners(filters: PartnerFilters = {}) {

        return get<PartnerListResponse>(
            '',
            filters,
        );
    },

    getPartner(id: number) {

        return get<Partner>(
            `${id}/`,
        );
    },

    createPartner(data: PartnerCreate) {

        return write<Partner>(
            'post',
            '',
            data,
        );
    },

    updatePartner(
        id: number,
        data: PartnerUpdate,
    ) {

        return write<Partner>(
            'patch',
            `${id}/`,
            data,
        );
    },

    getAccounts(
        filters: PartnerAccountFilters = {},
    ) {

        return get<PartnerAccountListResponse>(
            'accounts/',
            filters,
        );
    },

    getAccount(id: number) {

        return get<PartnerAccount>(
            `accounts/${id}/`,
        );
    },

    createAccount(data: PartnerAccountCreate) {

        return write<PartnerAccount>(
            'post',
            'accounts/',
            data,
        );
    },

    getBalance(
        id: number,
        asOf?: string,
    ) {

        return get<PartnerBalance>(
            `accounts/${id}/balance/`,
            asOf ? { as_of: asOf } : {},
        );
    },

    getStatement(
        id: number,
        filters: PartnerStatementFilters = {},
    ) {

        return get<PartnerStatementResponse>(
            `accounts/${id}/statement/`,
            filters,
        );
    },
};

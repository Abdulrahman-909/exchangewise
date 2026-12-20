import api from './api';
import { authService } from './auth';

import type {
    CommissionPreviewRequest,
    CommissionPreview,
    RemittanceCreate,
    RemittanceDetail,
    RemittancePayout,
    RemittanceConfirm,
    RemittanceCancel,
    RemittanceFilters,
    RemittanceListResponse,
    CommissionRule,
    CommissionRuleCreate,
    CommissionRuleFilters,
    CommissionRuleListResponse,
} from '../types/remittances';


async function get<T>(
    path: string,
    params?: object,
): Promise<T> {

    const response = await api.get<T>(
        `remittances/${path}`,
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
        `remittances/${path}`,
        data,
        {
            headers: {
                'X-CSRFToken': csrfToken,
            },
        },
    );

    return response.data;
}


export const remittanceService = {

    preview(data: CommissionPreviewRequest) {

        return post<CommissionPreview>(
            'preview/',
            data,
        );
    },

    getRemittances(
        filters: RemittanceFilters = {},
    ) {

        return get<RemittanceListResponse>(
            'transactions/',
            filters,
        );
    },

    getRemittance(id: number) {

        return get<RemittanceDetail>(
            `transactions/${id}/`,
        );
    },

    register(data: RemittanceCreate) {

        return post<RemittanceDetail>(
            'transactions/',
            data,
        );
    },

    payout(
        id: number,
        data: RemittancePayout,
    ) {

        return post<RemittanceDetail>(
            `transactions/${id}/payout/`,
            data,
        );
    },

    confirm(
        id: number,
        data: RemittanceConfirm,
    ) {

        return post<RemittanceDetail>(
            `transactions/${id}/confirm/`,
            data,
        );
    },

    cancel(
        id: number,
        data: RemittanceCancel,
    ) {

        return post<RemittanceDetail>(
            `transactions/${id}/cancel/`,
            data,
        );
    },

    getCommissionRules(
        filters: CommissionRuleFilters = {},
    ) {

        return get<CommissionRuleListResponse>(
            'commission-rules/',
            filters,
        );
    },

    createCommissionRule(
        data: CommissionRuleCreate,
    ) {

        return post<CommissionRule>(
            'commission-rules/',
            data,
        );
    },

    deactivateCommissionRule(id: number) {

        return post<CommissionRule>(
            `commission-rules/${id}/deactivate/`,
            {},
        );
    },
};

import api from './api';

import type {
    DashboardResponse,
} from '../types/dashboard';


export const dashboardService = {

    async getSummary(
        signal?: AbortSignal,
    ): Promise<DashboardResponse> {

        const response =
            await api.get<DashboardResponse>(

                'dashboard/',

                { signal },
            );

        return response.data;
    },
};

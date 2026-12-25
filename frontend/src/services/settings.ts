import api from './api';

import { authService } from './auth';

import type {
    SystemSettings,
    UpdateSystemSettingsRequest,
} from '../types/settings';


export const settingsService = {

    async get(
        signal?: AbortSignal,
    ): Promise<SystemSettings> {

        const response =
            await api.get<SystemSettings>(
                'settings/',
                {
                    signal,
                },
            );

        return response.data;
    },


    async update(
        payload: UpdateSystemSettingsRequest,
    ): Promise<SystemSettings> {

        const { csrfToken } =
            await authService.getCSRFToken();

        const response =
            await api.patch<SystemSettings>(
                'settings/',
                payload,
                {
                    headers: {
                        'X-CSRFToken': csrfToken,
                    },
                },
            );

        return response.data;
    },
};

import { useQuery } from '@tanstack/react-query';

import { useAuth } from './useAuth';

import {
    useAccountingPermissions,
} from './useAccounting';

import { reportsService } from '../services/reports';

import type {
    ReportRequest,
} from '../types/reports';


export const reportKeys = {

    all: [
        'accounting',
        'reports',
    ] as const,

    report: (request: ReportRequest | null) => [

        'accounting',

        'reports',

        request,

    ] as const,
};


export function useReportPermissions() {

    return useAccountingPermissions();
}


export function useFinancialReport(
    request: ReportRequest | null,
    enabled = true,
) {

    const { user } = useAuth();

    const { canView } =
        useReportPermissions();

    return useQuery({

        queryKey: [

            user?.id,

            ...reportKeys.report(
                request,
            ),
        ],

        queryFn: ({ signal }) => {

            if (
                !canView ||
                !user ||
                !request
            ) {

                throw new Error(
                    'Financial report access is unavailable.',
                );
            }

            return reportsService.getReport(
                request,
                signal,
            );
        },

        enabled: Boolean(

            enabled &&

            canView &&

            user &&

            request
        ),

        staleTime: 0,

        gcTime: 0,

        retry: false,

        refetchOnWindowFocus: false,

        refetchOnReconnect: false,

        refetchInterval: false,
    });
}

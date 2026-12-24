import api from './api';

import type {
    AsOfReportFilters,
    ProfitLossFilters,
    DailyReportFilters,
    TrialBalanceReport,
    ProfitLossReport,
    BalanceSheetReport,
    DailyFinancialReport,
    FinancialReport,
    ReportRequest,
} from '../types/reports';


export const reportsService = {

    async getTrialBalance(
        filters: AsOfReportFilters = {},
        signal?: AbortSignal,
    ): Promise<TrialBalanceReport> {

        const response =
            await api.get<TrialBalanceReport>(
                'accounting/reports/trial-balance/',
                {
                    params: filters,
                    signal,
                },
            );

        return response.data;
    },


    async getProfitAndLoss(
        filters: ProfitLossFilters,
        signal?: AbortSignal,
    ): Promise<ProfitLossReport> {

        const response =
            await api.get<ProfitLossReport>(
                'accounting/reports/profit-and-loss/',
                {
                    params: filters,
                    signal,
                },
            );

        return response.data;
    },


    async getBalanceSheet(
        filters: AsOfReportFilters = {},
        signal?: AbortSignal,
    ): Promise<BalanceSheetReport> {

        const response =
            await api.get<BalanceSheetReport>(
                'accounting/reports/balance-sheet/',
                {
                    params: filters,
                    signal,
                },
            );

        return response.data;
    },


    async getDailyReport(
        filters: DailyReportFilters = {},
        signal?: AbortSignal,
    ): Promise<DailyFinancialReport> {

        const response =
            await api.get<DailyFinancialReport>(
                'accounting/reports/daily/',
                {
                    params: filters,
                    signal,
                },
            );

        return response.data;
    },


    async getReport(
        request: ReportRequest,
        signal?: AbortSignal,
    ): Promise<FinancialReport> {

        switch (request.type) {

            case 'trial_balance':

                return reportsService.getTrialBalance(
                    request.filters,
                    signal,
                );

            case 'profit_and_loss':

                return reportsService.getProfitAndLoss(
                    request.filters,
                    signal,
                );

            case 'balance_sheet':

                return reportsService.getBalanceSheet(
                    request.filters,
                    signal,
                );

            case 'daily_financial_report':

                return reportsService.getDailyReport(
                    request.filters,
                    signal,
                );
        }
    },
};

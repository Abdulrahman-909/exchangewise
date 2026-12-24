import type { AccountType } from './accounting';


export type ReportType =
    | 'trial_balance'
    | 'profit_and_loss'
    | 'balance_sheet'
    | 'daily_financial_report';


export interface ReportFilters {

    currency_code?: string;

    include_empty?: boolean;
}


export interface AsOfReportFilters
    extends ReportFilters {

    as_of?: string;
}


export interface ProfitLossFilters
    extends ReportFilters {

    date_from: string;

    date_to?: string;
}


export interface DailyReportFilters
    extends ReportFilters {

    report_date?: string;
}


export interface ReportAccount {

    account_id: number;

    account_code: string;

    account_name: string;

    account_type: AccountType;
}


export interface CurrencyReport {

    currency: string;

    currency_name: string;

    currency_is_active: boolean;

    decimal_places: number;
}


export interface BaseFinancialReport<T extends ReportType> {

    report_type: T;

    currency_code: string | null;

    include_empty: boolean;

    currency_count: number;
}


// Trial Balance


export interface TrialBalanceAccount
    extends ReportAccount {

    normal_balance: 'debit' | 'credit';

    total_debit: string;

    total_credit: string;

    debit_balance: string;

    credit_balance: string;
}


export interface TrialBalanceCurrency
    extends CurrencyReport {

    accounts: TrialBalanceAccount[];

    account_count: number;

    total_posted_debit: string;

    total_posted_credit: string;

    total_debit_balance: string;

    total_credit_balance: string;

    difference: string;

    is_balanced: boolean;
}


export interface TrialBalanceReport
    extends BaseFinancialReport<'trial_balance'> {

    as_of: string;

    is_balanced: boolean;

    currencies: TrialBalanceCurrency[];
}


// Profit and Loss


export interface ProfitLossAccount
    extends ReportAccount {

    is_active: boolean;

    total_debit: string;

    total_credit: string;

    amount: string;
}


export interface ProfitLossCurrency
    extends CurrencyReport {

    revenue_accounts: ProfitLossAccount[];

    expense_accounts: ProfitLossAccount[];

    revenue_account_count: number;

    expense_account_count: number;

    total_revenue: string;

    total_expenses: string;

    net_profit: string;

    result: 'profit' | 'loss' | 'break_even';
}


export interface ProfitLossReport
    extends BaseFinancialReport<'profit_and_loss'> {

    date_from: string;

    date_to: string;

    currencies: ProfitLossCurrency[];
}


// Balance Sheet


export interface BalanceSheetAccount
    extends ReportAccount {

    normal_balance: 'debit' | 'credit';

    amount: string;
}


export interface BalanceSheetCurrency
    extends CurrencyReport {

    asset_accounts: BalanceSheetAccount[];

    liability_accounts: BalanceSheetAccount[];

    equity_accounts: BalanceSheetAccount[];

    asset_account_count: number;

    liability_account_count: number;

    equity_account_count: number;

    total_assets: string;

    total_liabilities: string;

    recorded_equity: string;

    accumulated_revenue: string;

    accumulated_expenses: string;

    unclosed_earnings: string;

    total_equity: string;

    total_liabilities_and_equity: string;

    difference: string;

    is_balanced: boolean;
}


export interface BalanceSheetReport
    extends BaseFinancialReport<'balance_sheet'> {

    as_of: string;

    is_balanced: boolean;

    currencies: BalanceSheetCurrency[];
}


// Daily Financial Report


export interface DailyReportAccount
    extends ReportAccount {

    normal_balance: 'debit' | 'credit';

    is_active: boolean;

    is_cash: boolean;

    opening_balance: string;

    total_debit: string;

    total_credit: string;

    net_movement: string;

    closing_balance: string;
}


export interface DailyReportCurrency
    extends CurrencyReport {

    accounts: DailyReportAccount[];

    account_count: number;

    movement_account_count: number;

    opening_cash: string;

    cash_debit: string;

    cash_credit: string;

    net_cash_movement: string;

    closing_cash: string;

    total_revenue: string;

    total_expenses: string;

    net_profit: string;

    total_debit: string;

    total_credit: string;

    difference: string;

    is_balanced: boolean;
}


export interface DailyFinancialReport
    extends BaseFinancialReport<'daily_financial_report'> {

    report_date: string;

    is_balanced: boolean;

    currencies: DailyReportCurrency[];
}


// Unified report request and response types


export type FinancialReport =
    | TrialBalanceReport
    | ProfitLossReport
    | BalanceSheetReport
    | DailyFinancialReport;


export type ReportRequest =
    | {
        type: 'trial_balance';
        filters: AsOfReportFilters;
    }
    | {
        type: 'profit_and_loss';
        filters: ProfitLossFilters;
    }
    | {
        type: 'balance_sheet';
        filters: AsOfReportFilters;
    }
    | {
        type: 'daily_financial_report';
        filters: DailyReportFilters;
    };

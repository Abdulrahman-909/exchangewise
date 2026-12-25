export type DashboardMoney = string;

export type ExchangeDirection = 'buy' | 'sell';

export type RemittanceDirection = 'incoming' | 'outgoing';

export type RemittanceStatus = 'pending' | 'paid' | 'cancelled';

export type TreasuryTransactionType =
    | 'cash_in'
    | 'cash_out'
    | 'transfer';


export interface DashboardCurrencyBalance {

    currency: string;

    account_count: number;

    balance: DashboardMoney;
}


export interface DashboardTreasuryMovement {

    id: number;

    reference: string;

    transaction_type: TreasuryTransactionType;

    currency__code: string;

    amount: DashboardMoney;

    transaction_date: string;

    created_at: string;
}


export interface DashboardTreasury {

    open_session_count: number;

    today_open_session_count: number;

    today_closed_session_count: number;

    earlier_open_session_count: number;

    currencies: DashboardCurrencyBalance[];

    recent_activity: DashboardTreasuryMovement[];
}


export interface DashboardExchangePair {

    transaction_type: ExchangeDirection;

    base_currency: string;

    quote_currency: string;

    transaction_count: number;

    total_base_amount: DashboardMoney;

    total_quote_amount: DashboardMoney;
}


export interface DashboardExchangeMovement {

    id: number;

    reference: string;

    transaction_type: ExchangeDirection;

    business_date: string;

    created_at: string;

    base_currency__code: string;

    quote_currency__code: string;

    base_amount: DashboardMoney;

    quote_amount: DashboardMoney;
}


export interface DashboardExchange {

    transaction_count: number;

    buy_count: number;

    sell_count: number;

    currency_pairs: DashboardExchangePair[];

    recent_activity: DashboardExchangeMovement[];
}


export interface DashboardOutstandingRemittance {

    currency: string;

    direction: RemittanceDirection;

    remittance_count: number;

    total_amount: DashboardMoney;
}


export interface DashboardDailyRemittance
    extends DashboardOutstandingRemittance {

    status: RemittanceStatus;
}


export interface DashboardRemittanceMovement {

    id: number;

    reference: string;

    number: number;

    direction: RemittanceDirection;

    status: RemittanceStatus;

    currency__code: string;

    amount: DashboardMoney;

    business_date: string;

    created_at: string;
}


export interface DashboardRemittances {

    daily_registration_count: number;

    outstanding_count: number;

    daily_activity: DashboardDailyRemittance[];

    outstanding: DashboardOutstandingRemittance[];

    recent_activity: DashboardRemittanceMovement[];
}


export interface DashboardCounterpartyBalance {

    currency: string;

    receivable_account_count: number;

    payable_account_count: number;

    total_receivable: DashboardMoney;

    total_payable: DashboardMoney;

    net_balance: DashboardMoney;
}


export interface DashboardCounterparties {

    currency_count: number;

    currencies: DashboardCounterpartyBalance[];
}


export interface DashboardFinancialCurrency {

    currency: string;

    currency_name: string;

    currency_is_active: boolean;

    decimal_places: number;

    opening_cash: DashboardMoney;

    cash_debit: DashboardMoney;

    cash_credit: DashboardMoney;

    net_cash_movement: DashboardMoney;

    closing_cash: DashboardMoney;

    total_revenue: DashboardMoney;

    total_expenses: DashboardMoney;

    net_profit: DashboardMoney;

    is_balanced: boolean;
}


export interface DashboardFinancial {

    currency_count: number;

    is_balanced: boolean;

    currencies: DashboardFinancialCurrency[];
}


export interface DashboardTrendDay {

    date: string;

    total_revenue: DashboardMoney;

    total_expenses: DashboardMoney;

    net_profit: DashboardMoney;
}


export interface DashboardCurrencyTrend {

    currency: string;

    currency_name: string;

    currency_is_active: boolean;

    days: DashboardTrendDay[];
}


export interface DashboardFinancialTrend {

    date_from: string;

    date_to: string;

    day_count: number;

    currency_count: number;

    currencies: DashboardCurrencyTrend[];
}


export interface DashboardSections {

    treasury?: DashboardTreasury;

    exchange?: DashboardExchange;

    remittances?: DashboardRemittances;

    customers?: DashboardCounterparties;

    partners?: DashboardCounterparties;

    financial?: DashboardFinancial;

    financial_trend?: DashboardFinancialTrend;
}


export interface DashboardResponse {

    business_date: string;

    generated_at: string;

    sections: DashboardSections;
}

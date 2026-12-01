
export interface Currency {
    id: number;
    code: string;
    name_en: string;
    name_fa: string;
    symbol: string;
    decimal_places: number;
    is_active: boolean;
    created_at: string;
    updated_at: string;
}


export interface ExchangeRate {
    id: number;

    base_currency: number;
    base_currency_code: string;

    quote_currency: number;
    quote_currency_code: string;

    unit_quantity: number;

    buy_rate: string;
    sell_rate: string;

    effective_at: string;

    created_by: number;
    created_by_username: string;

    notes: string;
    created_at: string;
}


export interface ExchangeRateCreate {
    base_currency: number;
    quote_currency: number;

    unit_quantity?: number;

    buy_rate: string;
    sell_rate: string;

    effective_at?: string;
    notes?: string;
}


export interface PaginatedResponse<T> {
    count: number;
    next: string | null;
    previous: string | null;
    results: T[];
}


export interface CurrencyFilters {
    is_active?: boolean;
    search?: string;
    ordering?: string;
    page?: number;
}


export interface ExchangeRateFilters {
    base_currency?: number;
    quote_currency?: number;
    search?: string;
    ordering?: string;
    page?: number;
}


export interface CurrentExchangeRateFilters {
    base_currency?: number;
    quote_currency?: number;
    ordering?: string;
    page?: number;
}


export type CurrencyListResponse =
    PaginatedResponse<Currency>;


export type ExchangeRateListResponse =
    PaginatedResponse<ExchangeRate>;

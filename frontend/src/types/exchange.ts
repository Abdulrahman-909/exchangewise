export type ExchangeTransactionType = 'buy' | 'sell';

export interface ExchangePreviewRequest {
    transaction_type: ExchangeTransactionType;
    exchange_rate_id: number;
    base_amount: string;
}

export interface ExchangeCreate
    extends ExchangePreviewRequest {

    reference: string;
    session_id: number;
    notes: string;
}

export interface ExchangeAmounts {
    transaction_type: ExchangeTransactionType;
    exchange_rate_id: number;

    base_currency_id: number;
    quote_currency_id: number;

    base_currency: string;
    quote_currency: string;

    base_amount: string;
    quote_amount: string;
    applied_rate: string;
    unit_quantity: number;
}

export interface ExchangePreview
    extends ExchangeAmounts {

    incoming_currency: string;
    incoming_amount: string;

    outgoing_currency: string;
    outgoing_amount: string;

    calculated_at: string;
}

export interface ExchangeTransaction
    extends ExchangeAmounts {

    id: number;
    reference: string;

    session_id: number;
    register_id: number;
    register_code: string;

    incoming_movement_id: number;
    outgoing_movement_id: number;

    incoming_journal_number: string;
    outgoing_journal_number: string;

    business_date: string;

    created_by_id: number;
    created_by: string;
    created_at: string;

    notes: string;
}

export interface ExchangeTransactionFilters {
    register_id?: number;
    session_id?: number;

    base_currency_id?: number;
    quote_currency_id?: number;

    reference?: string;
    transaction_type?: ExchangeTransactionType;

    date_from?: string;
    date_to?: string;

    page?: number;
    page_size?: number;
}

export interface ExchangeTransactionListResponse {
    count: number;
    page: number;
    page_size: number;
    total_pages: number;
    has_next: boolean;
    has_previous: boolean;
    results: ExchangeTransaction[];
}

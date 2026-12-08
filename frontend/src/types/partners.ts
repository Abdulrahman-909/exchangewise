export interface Partner {
    id: number;
    code: string;
    name: string;
    contact_person: string;
    province: string;
    city: string;
    phone: string;
    address: string;
    notes: string;
    is_active: boolean;
    created_by_id: number;
    created_by: string;
    created_at: string;
    updated_at: string;
}

export interface PartnerCreate {
    code: string;
    name: string;
    province: string;
    contact_person?: string;
    city?: string;
    phone?: string;
    address?: string;
    notes?: string;
}

export type PartnerUpdate = Partial<
    Omit<PartnerCreate, 'code'>
>;

export interface PaginationFilters {
    page?: number;
    page_size?: number;
}

export interface PartnerFilters extends PaginationFilters {
    search?: string;
    province?: string;
    is_active?: boolean;
}

export interface PartnerAccount {
    id: number;
    partner_id: number;
    partner_code: string;
    partner_name: string;
    currency_id: number;
    currency: string;
    decimal_places: number;
    receivable_account_id: number;
    receivable_account_code: string;
    payable_account_id: number;
    payable_account_code: string;
    is_active: boolean;
    created_by_id: number;
    created_at: string;
    updated_at: string;
}

export interface PartnerAccountCreate {
    partner_id: number;
    currency_id: number;
}

export interface PartnerAccountFilters
    extends PaginationFilters {

    partner_id?: number;
    currency_id?: number;
    is_active?: boolean;
}

export type PartnerBalanceType =
    | 'receivable'
    | 'payable'
    | 'balanced';

export interface PartnerBalance {
    partner_account_id: number;
    partner_id: number;
    partner_code: string;
    partner_name: string;
    currency: string;
    receivable: string;
    payable: string;
    net_balance: string;
    balance_type: PartnerBalanceType;
    as_of: string | null;
}

export interface PartnerStatementLine {
    id: number;
    journal_id: number;
    journal_number: string;
    entry_date: string;
    source_type: string;
    source_reference: string;
    journal_status: string;
    account_code: string;
    account_type: 'receivable' | 'payable';
    currency: string;
    debit: string;
    credit: string;
    description: string;
}

export interface PartnerStatementFilters
    extends PaginationFilters {

    date_from?: string;
    date_to?: string;
}

export interface PartnerPaginatedResponse<T> {
    count: number;
    page: number;
    page_size: number;
    total_pages: number;
    has_next: boolean;
    has_previous: boolean;
    results: T[];
}

export type PartnerListResponse =
    PartnerPaginatedResponse<Partner>;

export type PartnerAccountListResponse =
    PartnerPaginatedResponse<PartnerAccount>;

export type PartnerStatementResponse =
    PartnerPaginatedResponse<PartnerStatementLine>;

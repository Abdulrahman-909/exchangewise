import type { PaginatedResponse } from './currency';

export type AccountType =
    | 'asset'
    | 'liability'
    | 'equity'
    | 'revenue'
    | 'expense';

export interface LedgerAccount {
    id: number;
    code: string;
    name_en: string;
    name_fa: string;
    account_type: AccountType;
    currency: number | null;
    currency_code: string | null;
    parent: number | null;
    parent_code: string | null;
    normal_balance: string;
    is_postable: boolean;
    is_system: boolean;
    is_active: boolean;
    description: string;
    created_at: string;
    updated_at: string;
}

export interface AccountFilters {
    account_type?: AccountType;
    currency?: number;
    parent?: number;
    is_active?: boolean;
    is_postable?: boolean;
    is_system?: boolean;
    search?: string;
    ordering?: string;
    page?: number;
}

export type AccountListResponse =
    PaginatedResponse<LedgerAccount>;

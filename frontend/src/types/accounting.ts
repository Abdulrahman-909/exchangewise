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


export type JournalStatus =
    | 'draft'
    | 'posted'
    | 'reversed';


export type JournalSourceType =
    | 'manual'
    | 'opening'
    | 'exchange'
    | 'remittance'
    | 'treasury'
    | 'customer'
    | 'partner'
    | 'expense'
    | 'settlement'
    | 'reversal';


export interface JournalEntry {

    id: number;

    entry_number: string;

    entry_date: string;

    description: string;

    source_type: JournalSourceType;

    source_reference: string;

    status: JournalStatus;

    created_by: number;

    created_by_username: string;

    posted_by: number | null;

    posted_by_username: string | null;

    posted_at: string | null;

    reversal_of: number | null;

    created_at: string;

    updated_at: string;
}


export interface JournalEntryLine {

    id: number;

    line_number: number;

    account: number;

    account_code: string;

    account_name: string;

    currency_code: string | null;

    debit: string;

    credit: string;

    description: string;

    created_at: string;
}


export interface JournalEntryDetail
    extends JournalEntry {

    lines: JournalEntryLine[];
}


export interface JournalFilters {

    status?: JournalStatus;

    source_type?: JournalSourceType;

    source_reference?: string;

    account?: number;

    created_by?: number;

    posted_by?: number;

    reversal_of?: number;

    date_from?: string;

    date_to?: string;

    search?: string;

    ordering?: string;

    page?: number;
}


export type JournalListResponse =
    PaginatedResponse<JournalEntry>;


export interface AccountBalance {

    account_id: number;

    account_code: string;

    account_name: string;

    account_type: AccountType;

    currency: string;

    normal_balance: 'debit' | 'credit';

    total_debit: string;

    total_credit: string;

    balance: string;

    as_of: string | null;
}


export interface AccountBalanceFilters {

    as_of?: string;

    currency_code?: string;

    include_inactive?: boolean;
}


export interface LedgerStatementFilters {

    date_from?: string;

    date_to?: string;

    page?: number;

    page_size?: number;
}


export interface LedgerStatementLine {

    id: number;

    line_number: number;

    journal_id: number;

    journal_number: string;

    entry_date: string;

    source_type: JournalSourceType;

    source_reference: string;

    journal_status: 'posted' | 'reversed';

    reversal_of_id: number | null;

    description: string;

    debit: string;

    credit: string;

    running_balance: string;
}


export interface LedgerStatement {

    account_id: number;

    account_code: string;

    account_name: string;

    account_type: AccountType;

    currency: string;

    normal_balance: 'debit' | 'credit';

    date_from: string | null;

    date_to: string | null;

    opening_debit: string;

    opening_credit: string;

    opening_balance: string;

    total_debit: string;

    total_credit: string;

    net_movement: string;

    closing_balance: string;

    count: number;

    page: number;

    page_size: number;

    total_pages: number;

    has_next: boolean;

    has_previous: boolean;

    results: LedgerStatementLine[];
}

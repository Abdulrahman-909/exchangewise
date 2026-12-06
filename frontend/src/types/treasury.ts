export type DecimalString = string;

export type SessionStatus = 'open' | 'closed';

export type CashTransactionType =
    | 'cash_in'
    | 'cash_out'
    | 'transfer';

export type CashCountType =
    | 'opening'
    | 'closing';

export type DifferenceStatus =
    | 'balanced'
    | 'shortage'
    | 'surplus';


export interface CashRegister {
    id: number;
    code: string;
    name_en: string;
    name_fa: string;
    description: string;
    is_active: boolean;
    created_at: string;
    updated_at: string;
}


export interface CashRegisterCreate {
    code: string;
    name_en: string;
    name_fa: string;
    description?: string;
}


export interface CashRegisterUpdate {
    name_en?: string;
    name_fa?: string;
    description?: string;
}


export interface CashRegisterAccount {
    id: number;
    register_id: number;
    register_code: string;
    register_name: string;
    currency_id: number;
    currency: string;
    decimal_places: number;
    account_id: number;
    account_code: string;
    account_name: string;
    is_active: boolean;
    created_at: string;
}


export interface RegisterAccountCreate {
    register_id: number;
    currency_id: number;
    account_id: number;
}


export interface CashSession {
    id: number;
    register_id: number;
    register_code: string;
    register_name: string;
    business_date: string;
    status: SessionStatus;
    opened_by_id: number;
    opened_by: string;
    opened_at: string;
    closed_by_id: number | null;
    closed_by: string | null;
    closed_at: string | null;
    has_discrepancy: boolean;
    discrepancy_reason: string;
    discrepancy_approved_by_id: number | null;
    discrepancy_approved_by: string | null;
    discrepancy_approved_at: string | null;
    notes: string;
}


export interface CashSessionOpen {
    register_id: number;
    business_date?: string;
    notes?: string;
}


export interface CashSessionClose {
    discrepancy_reason?: string;
}


export interface CashTransaction {
    id: number;
    reference: string;
    transaction_type: CashTransactionType;
    source_account_id: number | null;
    destination_account_id: number | null;
    source_session_id: number | null;
    destination_session_id: number | null;
    source_register_code: string | null;
    destination_register_code: string | null;
    currency_id: number;
    currency: string;
    amount: DecimalString;
    transaction_date: string;
    description: string;
    journal_entry_id: number;
    journal_entry_number: string;
    created_by_id: number;
    created_by: string;
    created_at: string;
}


export interface CashMovementBase {
    reference: string;
    amount: DecimalString;
    description: string;
}


export interface CashMovementCreate
    extends CashMovementBase {

    session_id: number;
    register_account_id: number;
    counterpart_account_id: number;
}


export interface CashTransferCreate
    extends CashMovementBase {

    source_session_id: number;
    destination_session_id: number;
    source_register_account_id: number;
    destination_register_account_id: number;
}


export interface CashCount {
    id: number;
    session_id: number;
    session_status: SessionStatus;
    business_date: string;
    register_id: number;
    register_code: string;
    register_name: string;
    register_account_id: number;
    account_id: number;
    account_code: string;
    currency_id: number;
    currency: string;
    count_type: CashCountType;
    expected_amount: DecimalString;
    counted_amount: DecimalString;
    difference: DecimalString;
    difference_status: DifferenceStatus;
    counted_by_id: number;
    counted_by: string;
    counted_at: string;
    notes: string;
}


export interface CashCountCreate {
    session_id: number;
    register_account_id: number;
    counted_amount: DecimalString;
    notes?: string;
}


export interface RegisterBalance {
    register_id: number;
    register_code: string;
    register_name: string;
    register_account_id: number;
    account_id: number;
    account_code: string;
    account_name: string;
    currency_id: number;
    currency: string;
    total_debit: DecimalString;
    total_credit: DecimalString;
    balance: DecimalString;
    is_active: boolean;
    as_of: string | null;
}


export interface SessionBalance {
    session_id: number;
    session_status: SessionStatus;
    business_date: string;
    register_id: number;
    register_code: string;
    register_account_id: number;
    account_id: number;
    currency_id: number;
    currency: string;
    opening_balance: DecimalString;
    cash_in: DecimalString;
    cash_out: DecimalString;
    transfer_in: DecimalString;
    transfer_out: DecimalString;
    total_in: DecimalString;
    total_out: DecimalString;
    net_movement: DecimalString;
    expected_balance: DecimalString;
}


export interface CashRegisterFilters {
    include_inactive?: boolean;
}


export interface RegisterAccountFilters
    extends CashRegisterFilters {

    register_id?: number;
    currency_id?: number;
}


export interface CashSessionFilters {
    register_id?: number;
    status?: SessionStatus;
    business_date?: string;
}


export interface CashCountFilters {
    session_id?: number;
    register_id?: number;
    register_account_id?: number;
    currency_id?: number;
    count_type?: CashCountType;
}


export interface RegisterBalanceFilters
    extends CashRegisterFilters {

    as_of?: string;
}


export interface AllRegisterBalanceFilters
    extends RegisterBalanceFilters {

    currency_id?: number;
}


export interface CashTransactionFilters {
    register_id?: number;
    session_id?: number;
    currency_id?: number;
    transaction_type?: CashTransactionType;
    date_from?: string;
    date_to?: string;
    page?: number;
    page_size?: number;
}


export interface CashTransactionListResponse {
    count: number;
    page: number;
    page_size: number;
    total_pages: number;
    has_next: boolean;
    has_previous: boolean;
    results: CashTransaction[];
}

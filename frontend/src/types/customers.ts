export interface Customer {
    id: number;
    code: string;
    name: string;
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

export interface CustomerCreate {
    code: string;
    name: string;
    province?: string;
    city?: string;
    phone?: string;
    address?: string;
    notes?: string;
}

export type CustomerUpdate = Partial<
    Omit<CustomerCreate, 'code'>
>;

export interface PaginationFilters {
    page?: number;
    page_size?: number;
}

export interface CustomerFilters extends PaginationFilters {
    search?: string;
    province?: string;
    is_active?: boolean;
}

export interface CustomerAccount {
    id: number;
    customer_id: number;
    customer_code: string;
    customer_name: string;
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

export interface CustomerAccountCreate {
    customer_id: number;
    currency_id: number;
}

export interface CustomerAccountFilters
    extends PaginationFilters {

    customer_id?: number;
    currency_id?: number;
    is_active?: boolean;
}

export type CustomerBalanceType =
    | 'receivable'
    | 'payable'
    | 'balanced';

export interface CustomerBalance {
    customer_account_id: number;
    customer_id: number;
    customer_code: string;
    customer_name: string;
    currency: string;
    receivable: string;
    payable: string;
    net_balance: string;
    balance_type: CustomerBalanceType;
    as_of: string | null;
}

export interface CustomerStatementLine {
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

export interface CustomerStatementFilters
    extends PaginationFilters {

    date_from?: string;
    date_to?: string;
}

export interface CustomerPaginatedResponse<T> {
    count: number;
    page: number;
    page_size: number;
    total_pages: number;
    has_next: boolean;
    has_previous: boolean;
    results: T[];
}

export type CustomerListResponse =
    CustomerPaginatedResponse<Customer>;

export type CustomerAccountListResponse =
    CustomerPaginatedResponse<CustomerAccount>;

export type CustomerStatementResponse =
    CustomerPaginatedResponse<CustomerStatementLine>;



export type CustomerOperation =
    | 'deposit'
    | 'withdrawal'
    | 'loan'
    | 'repayment'
    | 'reversal';


export type CustomerCreateOperation =
    Exclude<CustomerOperation, 'reversal'>;


export interface CustomerTransaction {

    id: number;
    reference: string;

    customer_account_id: number;
    customer_id: number;
    customer_code: string;
    customer_name: string;

    currency_id: number;
    currency_code: string;

    operation: CustomerOperation;
    amount: string;

    loan_id: number | null;
    reversal_of_id: number | null;
    reversal_transaction_id: number | null;
    outstanding_amount: string | null;

    session_id: number;
    register_code: string;

    cash_transaction_id: number;
    cash_operation: 'cash_in' | 'cash_out';

    journal_entry_id: number;
    journal_number: string;

    business_date: string;
    notes: string;

    created_by_id: number;
    created_by: string;
    created_at: string;
}


export interface CustomerTransactionCreate {

    reference: string;
    customer_account_id: number;

    operation: CustomerCreateOperation;
    amount: string;

    session_id: number;
    loan_id?: number | null;
    notes?: string;
}


export interface CustomerTransactionReverse {

    reference: string;
    session_id: number;
    reason: string;
}


export interface CustomerTransactionFilters
    extends PaginationFilters {

    reference?: string;
    customer_id?: number;
    customer_account_id?: number;
    currency_id?: number;
    operation?: CustomerOperation;
    date_from?: string;
    date_to?: string;
    outstanding_only?: boolean;
}


export type CustomerTransactionListResponse =
    CustomerPaginatedResponse<CustomerTransaction>;

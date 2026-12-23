export type ExpenseCategoryKind =
    | 'income'
    | 'expense';


export type ExpenseOperation =
    | ExpenseCategoryKind
    | 'reversal';


export interface ExpensePaginationFilters {
    page?: number;
    page_size?: number;
}


export interface ExpensePaginatedResponse<T> {
    count: number;
    page: number;
    page_size: number;
    total_pages: number;
    has_next: boolean;
    has_previous: boolean;
    results: T[];
}


export interface ExpenseCategory {
    id: number;
    code: string;
    name_en: string;
    name_fa: string;
    kind: ExpenseCategoryKind;
    description: string;
    is_active: boolean;
    created_by_id: number;
    created_by: string;
    created_at: string;
    updated_at: string;
}


export interface ExpenseCategoryCreate {
    code: string;
    name_en: string;
    name_fa?: string;
    kind: ExpenseCategoryKind;
    description?: string;
}


export interface ExpenseCategoryUpdate {
    name_en?: string;
    name_fa?: string;
    description?: string;
    is_active?: boolean;
}


export interface ExpenseCategoryFilters
    extends ExpensePaginationFilters {

    kind?: ExpenseCategoryKind;
    is_active?: boolean;
    search?: string;
}


export type ExpenseCategoryListResponse =
    ExpensePaginatedResponse<ExpenseCategory>;


export interface ExpenseTransaction {

    id: number;
    reference: string;

    category_id: number;
    category_code: string;
    category_name_en: string;
    category_name_fa: string;
    category_kind: ExpenseCategoryKind;

    currency_id: number;
    currency_code: string;

    operation: ExpenseOperation;
    amount: string;

    reversal_of_id: number | null;
    reversal_transaction_id: number | null;

    session_id: number;
    register_code: string;

    cash_transaction_id: number;
    cash_operation: 'cash_in' | 'cash_out';

    journal_entry_id: number;
    journal_number: string;

    business_date: string;
    external_reference: string;
    notes: string;

    created_by_id: number;
    created_by: string;
    created_at: string;
}


export interface ExpenseTransactionCreate {

    reference: string;

    category_id: number;
    currency_id: number;

    operation: ExpenseCategoryKind;
    amount: string;

    session_id: number;

    external_reference?: string;
    notes?: string;
}


export interface ExpenseTransactionReverse {

    reference: string;
    session_id: number;
    reason: string;
}


export interface ExpenseTransactionFilters
    extends ExpensePaginationFilters {

    reference?: string;
    category_id?: number;
    currency_id?: number;
    category_kind?: ExpenseCategoryKind;
    operation?: ExpenseOperation;

    date_from?: string;
    date_to?: string;
    search?: string;
}


export type ExpenseTransactionListResponse =
    ExpensePaginatedResponse<ExpenseTransaction>;

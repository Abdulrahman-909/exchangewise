export type RemittanceDirection =
    | 'incoming'
    | 'outgoing';

export type RemittanceStatus =
    | 'pending'
    | 'paid'
    | 'cancelled';

export type CommissionMethod =
    | 'added'
    | 'deducted';

export type CommissionMode =
    | 'automatic'
    | 'manual';

export type RemittancePaymentOperation =
    | 'registration'
    | 'payout'
    | 'refund'
    | 'cancellation';

export type RemittanceEventType =
    | 'created'
    | 'paid'
    | 'confirmed'
    | 'cancelled'
    | 'refunded';


export interface CommissionPreviewRequest {

    partner_account_id: number;

    direction: RemittanceDirection;

    amount: string;

    commission_method: CommissionMethod;

    commission_mode: CommissionMode;

    manual_commission?: string | null;

    sender_discount?: string;
}


export interface RemittanceAmounts {

    commission_rule_id: number | null;

    commission_mode: CommissionMode;

    commission_method: CommissionMethod;

    amount: string;

    standard_commission: string;

    sender_commission: string;

    receiver_commission: string;

    commission_discount: string;

    total_commission: string;

    customer_amount: string;

    payout_amount: string;
}


export interface CommissionPreview
    extends RemittanceAmounts {

    partner_account_id: number;

    partner_id: number;

    currency_id: number;

    currency_code: string;

    direction: RemittanceDirection;

    calculated_at: string;
}


export interface RemittanceCreate
    extends CommissionPreviewRequest {

    reference: string;

    session_id?: number | null;

    sender_name: string;

    receiver_name: string;

    sender_phone?: string;

    receiver_phone?: string;

    external_reference?: string;

    commission_reason?: string;

    notes?: string;
}


export interface RemittancePayout {

    reference: string;

    session_id: number;

    notes?: string;
}


export interface RemittanceConfirm {

    confirmation: string;
}


export interface RemittanceCancel {

    reference: string;

    reason: string;

    session_id?: number | null;

    partner_unpaid_confirmed?: boolean;
}


export interface RemittancePayment {

    id: number;

    reference: string;

    operation: RemittancePaymentOperation;

    amount: string;

    session_id: number | null;

    cash_transaction_id: number | null;

    journal_entry_id: number;

    journal_number: string;

    allocation_journal_id: number | null;

    allocation_journal_number: string | null;

    business_date: string;

    operator: string;

    notes: string;

    created_at: string;
}


export interface RemittanceEvent {

    id: number;

    event_type: RemittanceEventType;

    previous_status: RemittanceStatus | '';

    new_status: RemittanceStatus;

    operator: string;

    description: string;

    performed_at: string;
}


export interface Remittance
    extends RemittanceAmounts {

    id: number;

    reference: string;

    number: string;

    external_reference: string;

    partner_id: number;

    partner_account_id: number;

    partner_code: string;

    partner_name: string;

    currency_id: number;

    currency_code: string;

    direction: RemittanceDirection;

    status: RemittanceStatus;

    sender_name: string;

    receiver_name: string;

    business_date: string;

    operator: string;

    created_at: string;
}


export interface RemittanceDetail
    extends Remittance {

    sender_phone: string;

    receiver_phone: string;

    commission_reason: string;

    commission_authorized_by_id: number | null;

    notes: string;

    payments: RemittancePayment[];

    events: RemittanceEvent[];

    updated_at: string;
}


export interface RemittancePaginationFilters {

    page?: number;

    page_size?: number;
}


export interface RemittanceFilters
    extends RemittancePaginationFilters {

    direction?: RemittanceDirection;

    status?: RemittanceStatus;

    partner_id?: number;

    currency_id?: number;

    number?: string;

    reference?: string;

    external_reference?: string;

    search?: string;

    date_from?: string;

    date_to?: string;
}


export interface CommissionRule {

    id: number;

    currency_id: number;

    currency_code: string;

    direction: RemittanceDirection;

    minimum_amount: string;

    maximum_amount: string | null;

    commission_amount: string;

    is_active: boolean;

    created_by_username: string;

    created_at: string;

    updated_at: string;
}


export interface CommissionRuleCreate {

    currency_id: number;

    direction: RemittanceDirection;

    minimum_amount: string;

    maximum_amount?: string | null;

    commission_amount: string;
}


export interface CommissionRuleFilters
    extends RemittancePaginationFilters {

    currency_id?: number;

    direction?: RemittanceDirection;

    is_active?: boolean;
}


export interface RemittancePaginatedResponse<T> {

    count: number;

    page: number;

    page_size: number;

    total_pages: number;

    has_next: boolean;

    has_previous: boolean;

    results: T[];
}


export type RemittanceListResponse =
    RemittancePaginatedResponse<Remittance>;


export type CommissionRuleListResponse =
    RemittancePaginatedResponse<CommissionRule>;

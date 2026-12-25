export interface SystemSettingsFields {

    office_name: string;

    office_name_fa: string;

    address: string;

    phone_number: string;

    email: string;

    receipt_footer: string;

    default_currency_id: number | null;
}


export interface SystemSettings
    extends SystemSettingsFields {

    initialized: boolean;

    default_currency_code: string | null;

    default_currency_is_active: boolean | null;

    revision: string;

    updated_by_id: number | null;

    updated_by_username: string | null;

    created_at: string | null;

    updated_at: string | null;
}


export interface UpdateSystemSettingsRequest
    extends Partial<SystemSettingsFields> {

    expected_revision: string;
}


export interface SystemSettingsConflict {

    code: 'settings_conflict';

    detail: string;

    current_revision: string;
}

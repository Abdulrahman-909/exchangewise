import type {
    User,
    UserRole,
} from './auth';


export interface ManagedUser extends User {

    is_protected: boolean;

    last_login: string | null;

    created_at: string;

    updated_at: string;
}


export interface ManagedUserFilters {

    search?: string;

    role?: UserRole;

    is_active?: 'true' | 'false';

    page?: number;

    page_size?: number;
}


export interface ManagedUserListResponse {

    count: number;

    next: string | null;

    previous: string | null;

    results: ManagedUser[];
}


export interface UserProfileFields {

    first_name?: string;

    last_name?: string;

    email?: string;

    phone_number?: string;
}


export interface CreateManagedUserRequest
    extends UserProfileFields {

    username: string;

    password: string;

    role: UserRole;
}


export interface ResetManagedPasswordRequest {

    new_password: string;
}


export interface ChangeOwnPasswordRequest {

    current_password: string;

    new_password: string;
}


export interface PasswordOperationResponse {

    message: string;
}

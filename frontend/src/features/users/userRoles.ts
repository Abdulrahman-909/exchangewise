import type { UserRole } from '../../types/auth';

export const userRoles: UserRole[] = [
    'owner',
    'manager',
    'accountant',
    'cashier',
    'viewer',
];

export function roleLabel(role: UserRole): string {
    return role.charAt(0).toUpperCase() + role.slice(1);
}

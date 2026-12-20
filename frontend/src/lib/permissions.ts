
import type { UserRole } from '../types/auth'


export type ModuleId =
  | 'dashboard'
  | 'exchange'
  | 'remittances'
  | 'treasury'
  | 'partners'
  | 'customers'
  | 'expenses'
  | 'journal'
  | 'reports'
  | 'users'
  | 'settings'


export const modulePermissions: Record<
  ModuleId,
  readonly UserRole[]
> = {

  dashboard: [
    'owner',
    'manager',
    'accountant',
    'cashier',
    'viewer',
  ],

  exchange: [
    'owner',
    'manager',
    'accountant',
    'cashier',
  ],

  remittances: [
    'owner',
    'manager',
    'accountant',
    'cashier',
  ],

  treasury: [
    'owner',
    'manager',
    'accountant',
    'cashier',
  ],

  partners: [
    'owner',
    'manager',
    'accountant',
  ],

  customers: [
    'owner',
    'manager',
    'accountant',
  ],

  expenses: [
    'owner',
    'manager',
    'accountant',
  ],

  journal: [
    'owner',
    'manager',
    'accountant',
  ],

  reports: [
    'owner',
    'manager',
    'accountant',
  ],

  users: [
    'owner',
  ],

  settings: [
    'owner',
  ],

}


export function canAccessModule(
  role: UserRole | null | undefined,
  module: ModuleId,
): boolean {

  if (!role) return false

  return modulePermissions[module]?.includes(role) ?? false

}


export function getAccessibleModules(
  role: UserRole | null | undefined,
): ModuleId[] {

  return (
    Object.keys(modulePermissions) as ModuleId[]
  ).filter((module) =>
    canAccessModule(role, module)
  )

}


import { describe, it, expect } from 'vitest'

import {
  canAccessModule,
  getAccessibleModules,
} from '../lib/permissions'

import type { ModuleId } from '../lib/permissions'
import type { UserRole } from '../types/auth'

const allModules: ModuleId[] = [
  'dashboard',
  'exchange',
  'remittances',
  'treasury',
  'partners',
  'customers',
  'expenses',
  'journal',
  'reports',
  'users',
  'settings',
]

const expectedPermissions: Record<UserRole, ModuleId[]> = {
  owner: [...allModules],

  manager: [
    'dashboard',
    'exchange',
    'remittances',
    'treasury',
    'partners',
    'customers',
    'expenses',
    'journal',
    'reports',
  ],

  accountant: [
    'exchange',
    'remittances',
    'dashboard',
    'treasury',
    'partners',
    'customers',
    'expenses',
    'journal',
    'reports',
  ],

  cashier: [
    'dashboard',
    'exchange',
    'remittances',
    'treasury',
  ],

  viewer: [
    'dashboard',
  ],
}

const roles: UserRole[] = [
  'owner',
  'manager',
  'accountant',
  'cashier',
  'viewer',
]

describe('canAccessModule', () => {
  describe.each(roles)('%s permissions', (role) => {
    it.each(allModules)(
      'correctly checks access to %s',
      (module) => {
        const expected =
          expectedPermissions[role].includes(module)

        expect(
          canAccessModule(role, module),
        ).toBe(expected)
      },
    )
  })

  it('denies access when role is null', () => {
    for (const module of allModules) {
      expect(
        canAccessModule(null, module),
      ).toBe(false)
    }
  })

  it('denies access when role is undefined', () => {
    for (const module of allModules) {
      expect(
        canAccessModule(undefined, module),
      ).toBe(false)
    }
  })

  it('denies access for an unknown role', () => {
    const invalidRole = 'unknown' as UserRole

    for (const module of allModules) {
      expect(
        canAccessModule(invalidRole, module),
      ).toBe(false)
    }
  })

  it('denies access to an unknown module', () => {
    const invalidModule = 'unknown' as ModuleId

    expect(
      canAccessModule('owner', invalidModule),
    ).toBe(false)
  })
})

describe('getAccessibleModules', () => {
  it.each(roles)(
    'returns the correct modules for %s',
    (role) => {
      expect(
        [...getAccessibleModules(role)].sort(),
      ).toEqual(
        [...expectedPermissions[role]].sort(),
      )
    },
  )

  it('returns no modules for a null role', () => {
    expect(
      getAccessibleModules(null),
    ).toEqual([])
  })

  it('returns no modules for an undefined role', () => {
    expect(
      getAccessibleModules(undefined),
    ).toEqual([])
  })

  it('returns no modules for an unknown role', () => {
    expect(
      getAccessibleModules('unknown' as UserRole),
    ).toEqual([])
  })
})

import {
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import { customerService } from '../services/customers';

import {
    loadPendingCustomerTransaction,
    savePendingCustomerTransaction,
    clearPendingCustomerTransaction,
    verifyPendingCustomerTransaction,
    subscribePendingCustomerTransaction,
} from '../lib/customerRecovery';

import type {
    CustomerTransaction,
    CustomerTransactionListResponse,
} from '../types/customers';


vi.mock('../services/customers', () => ({

    customerService: {

        getTransactions: vi.fn(),

        getTransaction: vi.fn(),
    },
}));


const reference =
    '12345678-1234-4234-8234-123456789abc';

const otherReference =
    '87654321-4321-4321-8321-abcdef123456';

const storageKey =
    'exchangewise:customer:pending:v1:1';


function transaction(
    overrides: Partial<CustomerTransaction> = {},
): CustomerTransaction {

    return {

        id: 10,
        reference,
        created_by_id: 1,

        ...overrides,

    } as CustomerTransaction;
}


function response(
    results: CustomerTransaction[],
): CustomerTransactionListResponse {

    return {

        count: results.length,

        page: 1,

        page_size: 1,

        total_pages: 1,

        has_next: false,

        has_previous: false,

        results,
    };
}


beforeEach(() => {

    localStorage.clear();

    vi.resetAllMocks();
});


describe('Customer transaction recovery storage', () => {

    it('returns null when there is no pending transaction', () => {

        expect(
            loadPendingCustomerTransaction(1),
        ).toBeNull();
    });


    it('saves and restores a pending reference', () => {

        savePendingCustomerTransaction(1, reference);

        expect(
            loadPendingCustomerTransaction(1),
        ).toBe(reference);
    });


    it('isolates pending transactions by user', () => {

        savePendingCustomerTransaction(1, reference);

        savePendingCustomerTransaction(2, otherReference);

        expect(
            loadPendingCustomerTransaction(1),
        ).toBe(reference);

        expect(
            loadPendingCustomerTransaction(2),
        ).toBe(otherReference);
    });


    it('allows the same reference to be saved again', () => {

        savePendingCustomerTransaction(1, reference);

        expect(() =>
            savePendingCustomerTransaction(1, reference),
        ).not.toThrow();
    });


    it('normalizes uppercase references', () => {

        savePendingCustomerTransaction(
            1,
            reference.toUpperCase(),
        );

        expect(
            loadPendingCustomerTransaction(1),
        ).toBe(reference);
    });


    it('blocks replacement of an unresolved reference', () => {

        savePendingCustomerTransaction(1, reference);

        expect(() =>
            savePendingCustomerTransaction(1, otherReference),
        ).toThrow();

        expect(
            loadPendingCustomerTransaction(1),
        ).toBe(reference);
    });


    it('rejects invalid references', () => {

        expect(() =>
            savePendingCustomerTransaction(1, 'invalid-reference'),
        ).toThrow();
    });


    it('rejects invalid user identifiers', () => {

        expect(() =>
            savePendingCustomerTransaction(0, reference),
        ).toThrow();

        expect(() =>
            savePendingCustomerTransaction(-1, reference),
        ).toThrow();

        expect(() =>
            savePendingCustomerTransaction(1.5, reference),
        ).toThrow();
    });


    it('clears the matching reference', () => {

        savePendingCustomerTransaction(1, reference);

        clearPendingCustomerTransaction(1, reference);

        expect(
            loadPendingCustomerTransaction(1),
        ).toBeNull();
    });


    it('rejects clearing an unrelated reference', () => {

        savePendingCustomerTransaction(1, reference);

        expect(() =>
            clearPendingCustomerTransaction(1, otherReference),
        ).toThrow();

        expect(
            loadPendingCustomerTransaction(1),
        ).toBe(reference);
    });


    it('rejects malformed stored recovery information', () => {

        localStorage.setItem(storageKey, 'invalid-json');

        expect(() =>
            loadPendingCustomerTransaction(1),
        ).toThrow();
    });


    it('rejects stored records belonging to another user', () => {

        localStorage.setItem(
            storageKey,
            JSON.stringify({
                version: 1,
                userId: 2,
                reference,
            }),
        );

        expect(() =>
            loadPendingCustomerTransaction(1),
        ).toThrow();
    });


    it('does not permit extra customer data in recovery storage', () => {

        localStorage.setItem(
            storageKey,
            JSON.stringify({
                version: 1,
                userId: 1,
                reference,
                customerName: 'Test Customer',
            }),
        );

        expect(() =>
            loadPendingCustomerTransaction(1),
        ).toThrow();
    });


    it('notifies subscribers when recovery data changes', () => {

        const listener = vi.fn();

        const unsubscribe =
            subscribePendingCustomerTransaction(
                1,
                listener,
            );

        savePendingCustomerTransaction(1, reference);

        clearPendingCustomerTransaction(1, reference);

        expect(listener).toHaveBeenCalledTimes(2);

        unsubscribe();

        savePendingCustomerTransaction(1, reference);

        expect(listener).toHaveBeenCalledTimes(2);
    });

});


describe('Customer transaction server verification', () => {

    it('verifies a matching recorded transaction', async () => {

        const recorded = transaction();

        vi.mocked(
            customerService.getTransactions,
        ).mockResolvedValue(response([recorded]));

        vi.mocked(
            customerService.getTransaction,
        ).mockResolvedValue(recorded);

        const result =
            await verifyPendingCustomerTransaction(
                1,
                reference,
            );

        expect(result).toEqual(recorded);

        expect(
            customerService.getTransactions,
        ).toHaveBeenCalledWith({
            reference,
            page: 1,
            page_size: 1,
        });

        expect(
            customerService.getTransaction,
        ).toHaveBeenCalledWith(recorded.id);
    });


    it('keeps missing transactions unresolved', async () => {

        vi.mocked(
            customerService.getTransactions,
        ).mockResolvedValue(response([]));

        expect(
            await verifyPendingCustomerTransaction(
                1,
                reference,
            ),
        ).toBeNull();
    });


    it('rejects unrelated search results', async () => {

        vi.mocked(
            customerService.getTransactions,
        ).mockResolvedValue(
            response([
                transaction({ reference: otherReference }),
            ]),
        );

        expect(
            await verifyPendingCustomerTransaction(
                1,
                reference,
            ),
        ).toBeNull();

        expect(
            customerService.getTransaction,
        ).not.toHaveBeenCalled();
    });


    it('rejects a mismatching transaction detail', async () => {

        vi.mocked(
            customerService.getTransactions,
        ).mockResolvedValue(
            response([transaction()]),
        );

        vi.mocked(
            customerService.getTransaction,
        ).mockResolvedValue(
            transaction({ reference: otherReference }),
        );

        await expect(
            verifyPendingCustomerTransaction(1, reference),
        ).rejects.toThrow();
    });


    it('rejects transactions created by another user', async () => {

        vi.mocked(
            customerService.getTransactions,
        ).mockResolvedValue(
            response([transaction()]),
        );

        vi.mocked(
            customerService.getTransaction,
        ).mockResolvedValue(
            transaction({ created_by_id: 2 }),
        );

        await expect(
            verifyPendingCustomerTransaction(1, reference),
        ).rejects.toThrow();
    });


    it('preserves pending recovery when the server is unavailable', async () => {

        savePendingCustomerTransaction(1, reference);

        vi.mocked(
            customerService.getTransactions,
        ).mockRejectedValue(
            new Error('Network unavailable'),
        );

        await expect(
            verifyPendingCustomerTransaction(1, reference),
        ).rejects.toThrow();

        expect(
            loadPendingCustomerTransaction(1),
        ).toBe(reference);
    });

});

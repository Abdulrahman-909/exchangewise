import {
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import { expenseService } from '../services/expenses';

import {
    isExpenseReference,
    loadPendingExpenseTransaction,
    savePendingExpenseTransaction,
    clearPendingExpenseTransaction,
    verifyPendingExpenseTransaction,
    subscribePendingExpenseTransaction,
} from '../lib/expenseRecovery';

import type {
    ExpenseTransaction,
    ExpenseTransactionListResponse,
} from '../types/expenses';


vi.mock('../services/expenses', () => ({

    expenseService: {

        getTransactions: vi.fn(),

        getTransaction: vi.fn(),
    },
}));


const reference =
    '12345678-1234-4234-8234-123456789abc';

const anotherReference =
    '87654321-4321-4321-9321-abcdef123456';

const storageKey =
    'exchangewise:expenses:pending:v1:1';


const recorded: ExpenseTransaction = {

    id: 10,

    reference,

    category_id: 1,

    category_code: 'RENT',

    category_name_en: 'Office Rent',

    category_name_fa: '',

    category_kind: 'expense',

    currency_id: 1,

    currency_code: 'PKR',

    operation: 'expense',

    amount: '300.000000',

    reversal_of_id: null,

    reversal_transaction_id: null,

    session_id: 4,

    register_code: 'M09-TEST',

    cash_transaction_id: 12,

    cash_operation: 'cash_out',

    journal_entry_id: 18,

    journal_number: 'JE-2026-000018',

    business_date: '2026-12-23',

    external_reference: 'M09-EXP-001',

    notes: '',

    created_by_id: 1,

    created_by: 'admin',

    created_at: '2026-12-23T13:10:00Z',
};


function response(
    results: ExpenseTransaction[],
): ExpenseTransactionListResponse {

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


describe('Expense recovery reference validation', () => {

    it('accepts valid version four references', () => {

        expect(
            isExpenseReference(reference),
        ).toBe(true);

        expect(
            isExpenseReference(reference.toUpperCase()),
        ).toBe(true);
    });


    it('rejects malformed references', () => {

        for (const value of [

            null,

            undefined,

            100,

            '',

            'invalid-reference',

            '12345678-1234-1234-8234-123456789abc',

        ]) {

            expect(
                isExpenseReference(value),
            ).toBe(false);
        }
    });
});


describe('Expense recovery storage', () => {

    it('returns null when no transaction is pending', () => {

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('saves and restores a pending reference', () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(reference);
    });


    it('normalizes uppercase references', () => {

        savePendingExpenseTransaction(
            1,
            reference.toUpperCase(),
        );

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(reference);
    });


    it('isolates pending transactions by user', () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        savePendingExpenseTransaction(
            2,
            anotherReference,
        );

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(reference);

        expect(
            loadPendingExpenseTransaction(2),
        ).toBe(anotherReference);
    });


    it('rejects invalid user identifiers', () => {

        expect(() =>
            loadPendingExpenseTransaction(0),
        ).toThrow();

        expect(() =>
            loadPendingExpenseTransaction(-1),
        ).toThrow();

        expect(() =>
            loadPendingExpenseTransaction(1.5),
        ).toThrow();
    });


    it('allows saving the same reference again', () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        savePendingExpenseTransaction(
            1,
            reference,
        );

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(reference);
    });


    it('blocks replacement with another reference', () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        expect(() =>

            savePendingExpenseTransaction(
                1,
                anotherReference,
            ),

        ).toThrow();

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(reference);
    });


    it('prevents clearing the wrong reference', () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        expect(() =>

            clearPendingExpenseTransaction(
                1,
                anotherReference,
            ),

        ).toThrow();

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(reference);
    });


    it('clears only the matching reference', () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        clearPendingExpenseTransaction(
            1,
            reference,
        );

        expect(
            loadPendingExpenseTransaction(1),
        ).toBeNull();
    });


    it('rejects corrupted recovery records', () => {

        localStorage.setItem(

            storageKey,

            'invalid JSON',
        );

        expect(() =>
            loadPendingExpenseTransaction(1),
        ).toThrow();
    });


    it('rejects a stored record belonging to another user', () => {

        localStorage.setItem(

            storageKey,

            JSON.stringify({

                version: 1,

                userId: 2,

                reference,
            }),
        );

        expect(() =>
            loadPendingExpenseTransaction(1),
        ).toThrow();
    });


    it('does not store financial transaction details', () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        expect(

            JSON.parse(
                localStorage.getItem(storageKey)!,
            ),

        ).toEqual({

            version: 1,

            userId: 1,

            reference,
        });
    });


    it('rejects unexpected financial data in recovery storage', () => {

        localStorage.setItem(

            storageKey,

            JSON.stringify({

                version: 1,

                userId: 1,

                reference,

                amount: '300',
            }),
        );

        expect(() =>
            loadPendingExpenseTransaction(1),
        ).toThrow();
    });


    it('notifies subscribers when recovery changes', () => {

        const listener = vi.fn();

        const unsubscribe =
            subscribePendingExpenseTransaction(
                1,
                listener,
            );

        try {

            savePendingExpenseTransaction(
                1,
                reference,
            );

            clearPendingExpenseTransaction(
                1,
                reference,
            );

            expect(listener).toHaveBeenCalledTimes(2);

        } finally {

            unsubscribe();
        }

        savePendingExpenseTransaction(
            1,
            reference,
        );

        expect(listener).toHaveBeenCalledTimes(2);
    });


    it('recognizes storage changes from another tab', () => {

        const listener = vi.fn();

        const unsubscribe =
            subscribePendingExpenseTransaction(
                1,
                listener,
            );

        try {

            window.dispatchEvent(

                new StorageEvent('storage', {

                    key: storageKey,
                }),
            );

            expect(listener).toHaveBeenCalledTimes(1);

            window.dispatchEvent(

                new StorageEvent('storage', {

                    key: 'unrelated-storage-key',
                }),
            );

            expect(listener).toHaveBeenCalledTimes(1);

        } finally {

            unsubscribe();
        }
    });
});


describe('Expense server recovery verification', () => {

    it('finds a successfully recorded expense', async () => {

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([recorded]),
        );

        vi.mocked(
            expenseService.getTransaction,
        ).mockResolvedValue(
            recorded,
        );

        const result =
            await verifyPendingExpenseTransaction(
                1,
                reference,
            );

        expect(result).toEqual({

            state: 'reference-found',

            transaction: recorded,
        });

        expect(
            expenseService.getTransactions,
        ).toHaveBeenCalledWith({

            reference,

            page: 1,

            page_size: 1,
        });

        expect(
            expenseService.getTransaction,
        ).toHaveBeenCalledWith(10);
    });


    it('recognizes a completed reversal', async () => {

        const reversal: ExpenseTransaction = {

            ...recorded,

            id: 11,

            operation: 'reversal',

            reversal_of_id: 10,

            cash_operation: 'cash_in',
        };

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([reversal]),
        );

        vi.mocked(
            expenseService.getTransaction,
        ).mockResolvedValue(
            reversal,
        );

        const result =
            await verifyPendingExpenseTransaction(
                1,
                reference,
            );

        expect(result.transaction).toEqual(reversal);

        expect(result.state).toBe('reference-found');
    });


    it('keeps missing transactions unresolved', async () => {

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([]),
        );

        const result =
            await verifyPendingExpenseTransaction(
                1,
                reference,
            );

        expect(result).toEqual({

            state: 'unresolved',

            transaction: null,
        });

        expect(
            expenseService.getTransaction,
        ).not.toHaveBeenCalled();
    });


    it('rejects a different transaction reference', async () => {

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([{

                ...recorded,

                reference: anotherReference,
            }]),
        );

        const result =
            await verifyPendingExpenseTransaction(
                1,
                reference,
            );

        expect(result.state).toBe('unresolved');
    });


    it('rejects transactions recorded by another user', async () => {

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([{

                ...recorded,

                created_by_id: 2,
            }]),
        );

        const result =
            await verifyPendingExpenseTransaction(
                1,
                reference,
            );

        expect(result.state).toBe('unresolved');
    });


    it('rejects a mismatched transaction detail reference', async () => {

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([recorded]),
        );

        vi.mocked(
            expenseService.getTransaction,
        ).mockResolvedValue({

            ...recorded,

            reference: anotherReference,
        });

        const result =
            await verifyPendingExpenseTransaction(
                1,
                reference,
            );

        expect(result.state).toBe('unresolved');
    });


    it('rejects mismatched transaction detail identifiers', async () => {

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([recorded]),
        );

        vi.mocked(
            expenseService.getTransaction,
        ).mockResolvedValue({

            ...recorded,

            id: 999,
        });

        const result =
            await verifyPendingExpenseTransaction(
                1,
                reference,
            );

        expect(result.state).toBe('unresolved');
    });


    it('rejects mismatched transaction detail ownership', async () => {

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([recorded]),
        );

        vi.mocked(
            expenseService.getTransaction,
        ).mockResolvedValue({

            ...recorded,

            created_by_id: 2,
        });

        const result =
            await verifyPendingExpenseTransaction(
                1,
                reference,
            );

        expect(result.state).toBe('unresolved');
    });


    it('preserves pending recovery after a network failure', async () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        vi.mocked(
            expenseService.getTransactions,
        ).mockRejectedValue(
            new Error('Network unavailable'),
        );

        await expect(

            verifyPendingExpenseTransaction(
                1,
                reference,
            ),

        ).rejects.toThrow('Network unavailable');

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(reference);
    });


    it('preserves recovery when a reference is not found', async () => {

        savePendingExpenseTransaction(
            1,
            reference,
        );

        vi.mocked(
            expenseService.getTransactions,
        ).mockResolvedValue(
            response([]),
        );

        await verifyPendingExpenseTransaction(
            1,
            reference,
        );

        expect(
            loadPendingExpenseTransaction(1),
        ).toBe(reference);
    });
});

import {
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    isPendingMovement,
    loadPendingMovement,
    savePendingMovement,
    clearPendingMovement,
} from '../lib/treasuryRecovery';

import type {
    PendingMovement,
} from '../lib/treasuryRecovery';


const userId = 1;

const key = 'exchangewise:treasury:pending:v1:1';


function makeMovement(): PendingMovement {

    return {
        type: 'cash_in',
        payload: {
            reference: '550e8400-e29b-41d4-a716-446655440000',
            session_id: 1,
            register_account_id: 2,
            counterpart_account_id: 3,
            amount: '1000.50',
            description: 'Test deposit',
        },
    };
}


function makeTransfer(): PendingMovement {

    return {
        type: 'transfer',
        payload: {
            reference: '550e8400-e29b-41d4-a716-446655440001',
            source_session_id: 1,
            destination_session_id: 2,
            source_register_account_id: 3,
            destination_register_account_id: 4,
            amount: '500.25',
            description: 'Test transfer',
        },
    };
}


beforeEach(() => {

    vi.restoreAllMocks();
    localStorage.clear();

});


describe('Treasury transaction recovery', () => {

    it('returns null when no pending transaction exists', () => {

        expect(loadPendingMovement(userId)).toBeNull();

    });


    it('persists the original transaction payload', () => {

        const movement = makeMovement();

        savePendingMovement(userId, movement);

        expect(loadPendingMovement(userId))
            .toEqual(movement);

    });


    it('preserves the original UUID and decimal precision', () => {

        const movement = makeMovement();

        movement.payload.amount =
            '999999999999999999.123456';

        savePendingMovement(userId, movement);

        const recovered = loadPendingMovement(userId);

        expect(recovered?.payload.reference)
            .toBe(movement.payload.reference);

        expect(recovered?.payload.amount)
            .toBe('999999999999999999.123456');

    });


    it('persists a transfer payload', () => {

        const movement = makeTransfer();

        savePendingMovement(userId, movement);

        expect(loadPendingMovement(userId))
            .toEqual(movement);

    });


    it('supports cash out recovery', () => {

        const movement = {
            ...makeMovement(),
            type: 'cash_out',
        } as PendingMovement;

        savePendingMovement(userId, movement);

        expect(loadPendingMovement(userId))
            .toEqual(movement);

    });


    it('allows the same pending transaction to be saved again', () => {

        const movement = makeMovement();

        savePendingMovement(userId, movement);
        savePendingMovement(userId, movement);

        expect(loadPendingMovement(userId))
            .toEqual(movement);

    });


    it('rejects replacement of an unresolved transaction', () => {

        const original = makeMovement();

        savePendingMovement(userId, original);

        const replacement = makeMovement();

        replacement.payload.amount = '2000.00';

        expect(() =>
            savePendingMovement(userId, replacement),
        ).toThrow();

        expect(loadPendingMovement(userId))
            .toEqual(original);

    });


    it('isolates recovery records by user ID', () => {

        const first = makeMovement();
        const second = makeTransfer();

        savePendingMovement(1, first);
        savePendingMovement(2, second);

        expect(loadPendingMovement(1)).toEqual(first);
        expect(loadPendingMovement(2)).toEqual(second);
        expect(loadPendingMovement(3)).toBeNull();

    });


    it('clears the matching confirmed transaction', () => {

        const movement = makeMovement();

        savePendingMovement(userId, movement);

        clearPendingMovement(userId, movement);

        expect(loadPendingMovement(userId)).toBeNull();

    });


    it('rejects clearing a different transaction', () => {

        const original = makeMovement();

        savePendingMovement(userId, original);

        expect(() =>
            clearPendingMovement(userId, makeTransfer()),
        ).toThrow();

        expect(loadPendingMovement(userId))
            .toEqual(original);

    });


    it('rejects malformed stored JSON', () => {

        localStorage.setItem(key, '{invalid');

        expect(() =>
            loadPendingMovement(userId),
        ).toThrow();

    });


    it('rejects a stored record belonging to another user', () => {

        localStorage.setItem(
            key,
            JSON.stringify({
                version: 1,
                userId: 2,
                movement: makeMovement(),
            }),
        );

        expect(() =>
            loadPendingMovement(userId),
        ).toThrow();

    });


    it('rejects unsupported recovery versions', () => {

        localStorage.setItem(
            key,
            JSON.stringify({
                version: 99,
                userId,
                movement: makeMovement(),
            }),
        );

        expect(() =>
            loadPendingMovement(userId),
        ).toThrow();

    });


    it('rejects invalid transaction references', () => {

        const movement = makeMovement();

        movement.payload.reference = 'invalid';

        expect(isPendingMovement(movement)).toBe(false);

    });


    it.each([
        '0',
        '0.000000',
        '-100',
        '1e3',
        'NaN',
        'Infinity',
        '1.1234567',
        '1000000000000000000',
    ])('rejects invalid amount %s', amount => {

        const movement = makeMovement();

        movement.payload.amount = amount;

        expect(isPendingMovement(movement)).toBe(false);

    });


    it('rejects unexpected payload fields', () => {

        const movement = makeMovement();

        expect(isPendingMovement({
            ...movement,
            payload: {
                ...movement.payload,
                approved: true,
            },
        })).toBe(false);

    });


    it('rejects invalid account identifiers', () => {

        const movement = makeMovement();

        expect(isPendingMovement({
            ...movement,
            payload: {
                ...movement.payload,
                register_account_id: -1,
            },
        })).toBe(false);

    });


    it('rejects transfers within the same session', () => {

        const movement = makeTransfer();

        expect(isPendingMovement({
            ...movement,
            payload: {
                ...movement.payload,
                source_session_id: 1,
                destination_session_id: 1,
            },
        })).toBe(false);

    });


    it('rejects invalid user identifiers', () => {

        expect(() =>
            loadPendingMovement(0),
        ).toThrow();

        expect(() =>
            loadPendingMovement(-1),
        ).toThrow();

    });


    it('reports storage write failures', () => {

        vi.spyOn(Storage.prototype, 'setItem')
            .mockImplementation(() => {
                throw new Error('Storage unavailable');
            });

        expect(() =>
            savePendingMovement(userId, makeMovement()),
        ).toThrow('Storage unavailable');

    });


    it('reports storage read failures', () => {

        vi.spyOn(Storage.prototype, 'getItem')
            .mockImplementation(() => {
                throw new Error('Storage unavailable');
            });

        expect(() =>
            loadPendingMovement(userId),
        ).toThrow('Storage unavailable');

    });


    it('preserves recovery when storage removal fails', () => {

        const movement = makeMovement();

        savePendingMovement(userId, movement);

        vi.spyOn(Storage.prototype, 'removeItem')
            .mockImplementation(() => {
                throw new Error('Removal failed');
            });

        expect(() =>
            clearPendingMovement(userId, movement),
        ).toThrow('Removal failed');

        expect(loadPendingMovement(userId))
            .toEqual(movement);

    });

});

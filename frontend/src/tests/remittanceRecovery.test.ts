import {
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    isPendingRemittance,
    loadPendingRemittance,
    savePendingRemittance,
    clearPendingRemittance,
    subscribePendingRemittance,
    verifyPendingRemittance,
} from '../lib/remittanceRecovery';

import { remittanceService } from '../services/remittances';

import type {
    PendingRemittance,
} from '../lib/remittanceRecovery';

import type {
    RemittanceDetail,
} from '../types/remittances';


vi.mock('../services/remittances', () => ({
    remittanceService: {
        getRemittances: vi.fn(),
        getRemittance: vi.fn(),
    },
}));


const reference = 'ee376cf6-c2a6-4cc7-a3ad-605cf167dde4';

const otherReference = '028f4874-7f61-4c8a-a232-bc69480ad12a';

const registration: PendingRemittance = {
    action: 'register',
    reference,
};

const payout: PendingRemittance = {
    action: 'payout',
    remittanceId: 2,
    reference,
};

const cancellation: PendingRemittance = {
    action: 'cancel',
    remittanceId: 2,
    reference,
};

const confirmation: PendingRemittance = {
    action: 'confirm',
    remittanceId: 2,
};


function mockDetail(
    status: string,
    payments: object[] = [],
): RemittanceDetail {

    return {
        id: 2,
        reference,
        status,
        payments,
        events: [],
    } as unknown as RemittanceDetail;

}


function mockList(
    results: object[],
) {

    vi.mocked(
        remittanceService.getRemittances,
    ).mockResolvedValue(
        { results } as unknown as Awaited<
            ReturnType<typeof remittanceService.getRemittances>
        >,
    );

}


beforeEach(() => {

    localStorage.clear();

    vi.resetAllMocks();

});


describe('Remittance recovery validation', () => {

    it('accepts supported recovery operations', () => {

        expect(isPendingRemittance(registration)).toBe(true);
        expect(isPendingRemittance(payout)).toBe(true);
        expect(isPendingRemittance(cancellation)).toBe(true);
        expect(isPendingRemittance(confirmation)).toBe(true);

    });


    it('rejects invalid transaction references', () => {

        expect(isPendingRemittance({
            action: 'register',
            reference: 'invalid-reference',
        })).toBe(false);

    });


    it('rejects invalid remittance identifiers', () => {

        expect(isPendingRemittance({
            action: 'confirm',
            remittanceId: 0,
        })).toBe(false);

        expect(isPendingRemittance({
            action: 'confirm',
            remittanceId: -1,
        })).toBe(false);

    });


    it('rejects extra customer information', () => {

        expect(isPendingRemittance({
            ...registration,
            sender_name: 'Test Customer',
        })).toBe(false);

    });

});


describe('Remittance recovery storage', () => {

    it('returns null when no operation exists', () => {

        expect(loadPendingRemittance(1)).toBeNull();

    });


    it('saves and restores a pending operation', () => {

        savePendingRemittance(1, registration);

        expect(loadPendingRemittance(1)).toEqual(registration);

    });


    it('isolates recovery records by user', () => {

        savePendingRemittance(1, registration);
        savePendingRemittance(2, payout);

        expect(loadPendingRemittance(1)).toEqual(registration);
        expect(loadPendingRemittance(2)).toEqual(payout);
        expect(loadPendingRemittance(3)).toBeNull();

    });


    it('allows the same operation to be saved again', () => {

        savePendingRemittance(1, registration);

        expect(() => {
            savePendingRemittance(1, registration);
        }).not.toThrow();

    });


    it('blocks replacement by a different operation', () => {

        savePendingRemittance(1, registration);

        expect(() => {
            savePendingRemittance(1, payout);
        }).toThrow();

        expect(loadPendingRemittance(1)).toEqual(registration);

    });


    it('prevents clearing the wrong operation', () => {

        savePendingRemittance(1, registration);

        expect(() => {
            clearPendingRemittance(1, payout);
        }).toThrow();

        expect(loadPendingRemittance(1)).toEqual(registration);

    });


    it('clears the matching operation', () => {

        savePendingRemittance(1, registration);
        clearPendingRemittance(1, registration);

        expect(loadPendingRemittance(1)).toBeNull();

    });


    it('rejects corrupted recovery records', () => {

        localStorage.setItem(
            'exchangewise:remittance:pending:v1:1',
            '{invalid json',
        );

        expect(() => loadPendingRemittance(1)).toThrow();

    });


    it('notifies subscribers when recovery data changes', () => {

        const listener = vi.fn();

        const unsubscribe = subscribePendingRemittance(
            1,
            listener,
        );

        try {

            savePendingRemittance(1, registration);
            clearPendingRemittance(1, registration);

            expect(listener).toHaveBeenCalledTimes(2);

        } finally {

            unsubscribe();

        }

        savePendingRemittance(1, registration);

        expect(listener).toHaveBeenCalledTimes(2);

    });

});


describe('Remittance server recovery verification', () => {

    it('finds a previously registered remittance', async () => {

        mockList([{ id: 2, reference }]);

        const detail = mockDetail('pending');

        vi.mocked(
            remittanceService.getRemittance,
        ).mockResolvedValue(detail);

        await expect(
            verifyPendingRemittance(registration),
        ).resolves.toEqual({
            state: 'reference-found',
            remittance: detail,
        });

        expect(
            remittanceService.getRemittances,
        ).toHaveBeenCalledWith({
            reference,
            page: 1,
            page_size: 1,
        });

        expect(
            remittanceService.getRemittance,
        ).toHaveBeenCalledWith(2);

    });


    it('keeps missing registrations unresolved', async () => {

        mockList([]);

        await expect(
            verifyPendingRemittance(registration),
        ).resolves.toEqual({
            state: 'unresolved',
            remittance: null,
        });

        expect(
            remittanceService.getRemittance,
        ).not.toHaveBeenCalled();

    });


    it('does not accept a different registration reference', async () => {

        mockList([{ id: 2, reference: otherReference }]);

        await expect(
            verifyPendingRemittance(registration),
        ).resolves.toEqual({
            state: 'unresolved',
            remittance: null,
        });

    });


    it('recognizes a completed payout by reference', async () => {

        const detail = mockDetail('paid', [
            { operation: 'payout', reference },
        ]);

        vi.mocked(
            remittanceService.getRemittance,
        ).mockResolvedValue(detail);

        await expect(
            verifyPendingRemittance(payout),
        ).resolves.toEqual({
            state: 'reference-found',
            remittance: detail,
        });

    });


    it('recognizes a completed refund by reference', async () => {

        const detail = mockDetail('cancelled', [
            { operation: 'refund', reference },
        ]);

        vi.mocked(
            remittanceService.getRemittance,
        ).mockResolvedValue(detail);

        await expect(
            verifyPendingRemittance(cancellation),
        ).resolves.toEqual({
            state: 'reference-found',
            remittance: detail,
        });

    });


    it('recognizes an incoming cancellation by reference', async () => {

        const detail = mockDetail('cancelled', [
            { operation: 'cancellation', reference },
        ]);

        vi.mocked(
            remittanceService.getRemittance,
        ).mockResolvedValue(detail);

        await expect(
            verifyPendingRemittance(cancellation),
        ).resolves.toEqual({
            state: 'reference-found',
            remittance: detail,
        });

    });


    it('rejects a matching reference with the wrong operation type', async () => {

        const detail = mockDetail('pending', [
            { operation: 'registration', reference },
        ]);

        vi.mocked(
            remittanceService.getRemittance,
        ).mockResolvedValue(detail);

        await expect(
            verifyPendingRemittance(payout),
        ).resolves.toEqual({
            state: 'unresolved',
            remittance: detail,
        });

    });


    it('recognizes finalized remittances without claiming a reference match', async () => {

        const detail = mockDetail('paid');

        vi.mocked(
            remittanceService.getRemittance,
        ).mockResolvedValue(detail);

        await expect(
            verifyPendingRemittance(confirmation),
        ).resolves.toEqual({
            state: 'finalized',
            remittance: detail,
        });

    });


    it('keeps pending confirmations unresolved', async () => {

        const detail = mockDetail('pending');

        vi.mocked(
            remittanceService.getRemittance,
        ).mockResolvedValue(detail);

        await expect(
            verifyPendingRemittance(confirmation),
        ).resolves.toEqual({
            state: 'unresolved',
            remittance: detail,
        });

    });


    it('preserves recovery data when server verification fails', async () => {

        savePendingRemittance(1, payout);

        vi.mocked(
            remittanceService.getRemittance,
        ).mockRejectedValue(
            new Error('Connection interrupted'),
        );

        await expect(
            verifyPendingRemittance(payout),
        ).rejects.toThrow('Connection interrupted');

        expect(loadPendingRemittance(1)).toEqual(payout);

    });

});

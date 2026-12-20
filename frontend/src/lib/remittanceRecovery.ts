import { remittanceService } from '../services/remittances';

import type {
    RemittanceDetail,
} from '../types/remittances';


export type PendingRemittance =
    | {
        action: 'register';
        reference: string;
    }
    | {
        action: 'payout' | 'cancel';
        remittanceId: number;
        reference: string;
    }
    | {
        action: 'confirm';
        remittanceId: number;
    };


export interface RemittanceRecoveryResult {

    state:
        | 'reference-found'
        | 'finalized'
        | 'unresolved';

    remittance: RemittanceDetail | null;
}


function validId(value: unknown): value is number {

    return (
        typeof value === 'number' &&
        Number.isSafeInteger(value) &&
        value > 0
    );
}


function validReference(
    value: unknown,
): value is string {

    return (
        typeof value === 'string' &&
        /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
            value,
        )
    );
}


function storageKey(userId: number): string {

    if (!validId(userId)) {

        throw new Error(
            'Invalid recovery user.',
        );
    }

    return `exchangewise:remittance:pending:v1:${userId}`;
}


export function isPendingRemittance(
    value: unknown,
): value is PendingRemittance {

    if (
        !value ||
        typeof value !== 'object' ||
        Array.isArray(value)
    ) {
        return false;
    }

    const data = value as Record<string, unknown>;

    const keyCount = Object.keys(data).length;

    if (data.action === 'register') {

        return (
            keyCount === 2 &&
            validReference(data.reference)
        );
    }

    if (
        data.action === 'payout' ||
        data.action === 'cancel'
    ) {

        return (
            keyCount === 3 &&
            validId(data.remittanceId) &&
            validReference(data.reference)
        );
    }

    if (data.action === 'confirm') {

        return (
            keyCount === 2 &&
            validId(data.remittanceId)
        );
    }

    return false;
}


function operationIdentity(
    operation: PendingRemittance,
): string {

    if (operation.action === 'register') {

        return JSON.stringify([
            operation.action,
            operation.reference.toLowerCase(),
        ]);
    }

    if (operation.action === 'confirm') {

        return JSON.stringify([
            operation.action,
            operation.remittanceId,
        ]);
    }

    return JSON.stringify([
        operation.action,
        operation.remittanceId,
        operation.reference.toLowerCase(),
    ]);
}


function sameOperation(
    first: PendingRemittance,
    second: PendingRemittance,
): boolean {

    return (
        operationIdentity(first) ===
        operationIdentity(second)
    );
}


export function loadPendingRemittance(
    userId: number,
): PendingRemittance | null {

    const raw = localStorage.getItem(
        storageKey(userId),
    );

    if (raw === null) {

        return null;
    }

    const value: unknown = JSON.parse(raw);

    if (
        !value ||
        typeof value !== 'object' ||
        Array.isArray(value)
    ) {

        throw new Error(
            'Invalid remittance recovery record.',
        );
    }

    const record = value as Record<string, unknown>;

    if (
        record.version !== 1 ||
        record.userId !== userId ||
        !isPendingRemittance(record.operation)
    ) {

        throw new Error(
            'Stored remittance recovery data is invalid.',
        );
    }

    return record.operation;
}


export function savePendingRemittance(
    userId: number,
    operation: PendingRemittance,
): void {

    if (!isPendingRemittance(operation)) {

        throw new Error(
            'Invalid remittance recovery operation.',
        );
    }

    const existing = loadPendingRemittance(userId);

    if (
        existing &&
        !sameOperation(existing, operation)
    ) {

        throw new Error(
            'Another remittance operation requires verification.',
        );
    }

    const record = JSON.stringify({
        version: 1,
        userId,
        operation,
    });

    localStorage.setItem(
        storageKey(userId),
        record,
    );

    if (
        localStorage.getItem(storageKey(userId))
        !== record
    ) {

        throw new Error(
            'Remittance recovery data could not be saved.',
        );
    }

    window.dispatchEvent(new Event(RECOVERY_EVENT));
}


export function clearPendingRemittance(
    userId: number,
    operation: PendingRemittance,
): void {

    const existing = loadPendingRemittance(userId);

    if (
        !existing ||
        !sameOperation(existing, operation)
    ) {

        throw new Error(
            'Remittance recovery record has changed.',
        );
    }

    localStorage.removeItem(
        storageKey(userId),
    );

    window.dispatchEvent(new Event(RECOVERY_EVENT));
}


export async function verifyPendingRemittance(
    operation: PendingRemittance,
): Promise<RemittanceRecoveryResult> {

    if (!isPendingRemittance(operation)) {

        throw new Error(
            'Invalid remittance recovery operation.',
        );
    }

    if (operation.action === 'register') {

        const response =
            await remittanceService.getRemittances({

                reference: operation.reference,

                page: 1,

                page_size: 1,
            });

        const match = response.results.find(

            item =>
                item.reference.toLowerCase() ===
                operation.reference.toLowerCase(),
        );

        if (!match) {

            return {
                state: 'unresolved',
                remittance: null,
            };
        }

        const detail =
            await remittanceService.getRemittance(
                match.id,
            );

        return {
            state: 'reference-found',
            remittance: detail,
        };
    }

    const detail =
        await remittanceService.getRemittance(
            operation.remittanceId,
        );

    if (
        operation.action === 'payout' ||
        operation.action === 'cancel'
    ) {

        const match = detail.payments.find(payment => {

            if (
                payment.reference.toLowerCase() !==
                operation.reference.toLowerCase()
            ) {

                return false;
            }

            if (operation.action === 'payout') {

                return payment.operation === 'payout';
            }

            return (
                payment.operation === 'refund' ||
                payment.operation === 'cancellation'
            );
        });

        if (match) {

            return {
                state: 'reference-found',
                remittance: detail,
            };
        }
    }

    if (detail.status !== 'pending') {

        return {
            state: 'finalized',
            remittance: detail,
        };
    }

    return {
        state: 'unresolved',
        remittance: detail,
    };
}


const RECOVERY_EVENT =
    'exchangewise:remittance-recovery-change';


export function subscribePendingRemittance(
    userId: number,
    listener: () => void,
): () => void {

    const key = storageKey(userId);

    function onStorage(event: StorageEvent) {

        if (event.key === key || event.key === null) {
            listener();
        }
    }

    window.addEventListener(RECOVERY_EVENT, listener);
    window.addEventListener('storage', onStorage);

    return () => {

        window.removeEventListener(RECOVERY_EVENT, listener);
        window.removeEventListener('storage', onStorage);
    };
}

import type {
    CashMovementCreate,
    CashTransferCreate,
} from '../types/treasury';


export type PendingMovement =
    | {
        type: 'cash_in' | 'cash_out';
        payload: CashMovementCreate;
    }
    | {
        type: 'transfer';
        payload: CashTransferCreate;
    };


interface RecoveryRecord {
    version: 1;
    userId: number;
    movement: PendingMovement;
}


function storageKey(userId: number): string {

    if (!Number.isSafeInteger(userId) || userId <= 0) {
        throw new Error('Invalid recovery user.');
    }

    return `exchangewise:treasury:pending:v1:${userId}`;
}


function isRecord(
    value: unknown,
): value is Record<string, unknown> {

    return typeof value === 'object' &&
        value !== null &&
        !Array.isArray(value);
}


function isPositiveId(value: unknown): boolean {

    return typeof value === 'number' &&
        Number.isSafeInteger(value) &&
        value > 0;
}


export function isPendingMovement(
    value: unknown,
): value is PendingMovement {

    if (!isRecord(value)) {
        return false;
    }

    const { type, payload } = value;

    if (!isRecord(payload)) {
        return false;
    }

    if (
        typeof payload.reference !== 'string' ||
        !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
            payload.reference,
        ) ||
        typeof payload.amount !== 'string' ||
        !/^\d{1,18}(\.\d{1,6})?$/.test(payload.amount) ||
        !/[1-9]/.test(payload.amount) ||
        typeof payload.description !== 'string' ||
        !payload.description.trim() ||
        payload.description.length > 1000
    ) {
        return false;
    }

    const common = [
        'reference',
        'amount',
        'description',
    ];

    let required: string[];

    if (type === 'transfer') {

        required = [
            'source_session_id',
            'source_register_account_id',
            'destination_session_id',
            'destination_register_account_id',
        ];

        if (
            payload.source_session_id ===
                payload.destination_session_id ||
            payload.source_register_account_id ===
                payload.destination_register_account_id
        ) {
            return false;
        }

    } else if (
        type === 'cash_in' ||
        type === 'cash_out'
    ) {

        required = [
            'session_id',
            'register_account_id',
            'counterpart_account_id',
        ];

    } else {

        return false;
    }

    const allowed = new Set([...common, ...required]);

    return required.every(
        field => isPositiveId(payload[field]),
    ) && Object.keys(payload).every(
        field => allowed.has(field),
    );
}


export function loadPendingMovement(
    userId: number,
): PendingMovement | null {

    const raw = localStorage.getItem(
        storageKey(userId),
    );

    if (raw === null) {
        return null;
    }

    let record: unknown;

    try {
        record = JSON.parse(raw);
    } catch {
        throw new Error(
            'Stored transaction recovery data is invalid.',
        );
    }

    if (
        !isRecord(record) ||
        record.version !== 1 ||
        record.userId !== userId ||
        !isPendingMovement(record.movement)
    ) {
        throw new Error(
            'Stored transaction recovery data could not be verified.',
        );
    }

    return record.movement;
}


export function savePendingMovement(
    userId: number,
    movement: PendingMovement,
): void {

    if (!isPendingMovement(movement)) {
        throw new Error(
            'Invalid transaction recovery payload.',
        );
    }

    const existing = loadPendingMovement(userId);

    if (
        existing &&
        JSON.stringify(existing) !==
            JSON.stringify(movement)
    ) {
        throw new Error(
            'An unresolved transaction already exists.',
        );
    }

    const record: RecoveryRecord = {
        version: 1,
        userId,
        movement,
    };

    const key = storageKey(userId);
    const serialized = JSON.stringify(record);

    localStorage.setItem(key, serialized);

    if (localStorage.getItem(key) !== serialized) {
        throw new Error(
            'Transaction recovery could not be saved.',
        );
    }
}


export function clearPendingMovement(
    userId: number,
    movement: PendingMovement,
): void {

    const existing = loadPendingMovement(userId);

    if (!existing) {
        return;
    }

    if (
        JSON.stringify(existing) !==
            JSON.stringify(movement)
    ) {
        throw new Error(
            'The stored transaction does not match the confirmed transaction.',
        );
    }

    localStorage.removeItem(storageKey(userId));
}

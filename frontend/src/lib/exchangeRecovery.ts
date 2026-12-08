import type { ExchangeCreate } from '../types/exchange';

function storageKey(userId: number): string {
    return `exchangewise:exchange:pending:v1:${userId}`;
}

function validId(value: unknown): boolean {
    return (
        typeof value === 'number' &&
        Number.isSafeInteger(value) &&
        value > 0
    );
}

export function isPendingExchange(
    value: unknown,
): value is ExchangeCreate {

    if (!value || typeof value !== 'object') {
        return false;
    }

    const data = value as Record<string, unknown>;

    return (
        Object.keys(data).length === 6 &&
        typeof data.reference === 'string' &&
        /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
            data.reference,
        ) &&
        (
            data.transaction_type === 'buy' ||
            data.transaction_type === 'sell'
        ) &&
        validId(data.session_id) &&
        validId(data.exchange_rate_id) &&
        typeof data.base_amount === 'string' &&
        /^\d{1,18}(\.\d{1,6})?$/.test(
            data.base_amount,
        ) &&
        /[1-9]/.test(data.base_amount) &&
        typeof data.notes === 'string' &&
        data.notes.length <= 1000 &&
        !data.notes.includes('\0')
    );
}

export function loadPendingExchange(
    userId: number,
): ExchangeCreate | null {

    const raw = localStorage.getItem(
        storageKey(userId),
    );

    if (raw === null) {
        return null;
    }

    const record = JSON.parse(raw);

    if (
        record?.version !== 1 ||
        record?.userId !== userId ||
        !isPendingExchange(record?.payload)
    ) {
        throw new Error(
            'Stored exchange recovery data is invalid.',
        );
    }

    return record.payload;
}

export function savePendingExchange(
    userId: number,
    payload: ExchangeCreate,
): void {

    if (!isPendingExchange(payload)) {
        throw new Error(
            'Invalid exchange recovery payload.',
        );
    }

    const existing = loadPendingExchange(userId);

    if (
        existing &&
        JSON.stringify(existing) !==
        JSON.stringify(payload)
    ) {
        throw new Error(
            'Another exchange requires recovery.',
        );
    }

    const record = JSON.stringify({
        version: 1,
        userId,
        payload,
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
            'Exchange recovery could not be saved.',
        );
    }
}

export function clearPendingExchange(
    userId: number,
    payload: ExchangeCreate,
): void {

    const existing = loadPendingExchange(userId);

    if (
        !existing ||
        JSON.stringify(existing) !==
        JSON.stringify(payload)
    ) {
        throw new Error(
            'Exchange recovery record has changed.',
        );
    }

    localStorage.removeItem(storageKey(userId));
}

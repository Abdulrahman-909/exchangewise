import { customerService } from '../services/customers';

import type {
    CustomerTransaction,
} from '../types/customers';


const RECOVERY_EVENT =
    'exchangewise:customer-recovery-change';


function validUserId(id: number): boolean {

    return Number.isSafeInteger(id) && id > 0;
}


function validReference(value: unknown): value is string {

    return (
        typeof value === 'string' &&
        /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value)
    );
}


function storageKey(userId: number): string {

    if (!validUserId(userId)) {

        throw new Error('Invalid customer recovery user.');
    }

    return `exchangewise:customer:pending:v1:${userId}`;
}


export function loadPendingCustomerTransaction(
    userId: number,
): string | null {

    const raw = localStorage.getItem(
        storageKey(userId),
    );

    if (raw === null) {

        return null;
    }

    const record: unknown = JSON.parse(raw);

    if (
        !record ||
        typeof record !== 'object' ||
        Array.isArray(record)
    ) {

        throw new Error(
            'Invalid customer recovery record.',
        );
    }

    const data = record as Record<string, unknown>;

    if (
        Object.keys(data).length !== 3 ||
        data.version !== 1 ||
        data.userId !== userId ||
        !validReference(data.reference)
    ) {

        throw new Error(
            'Stored customer recovery data is invalid.',
        );
    }

    return data.reference.toLowerCase();
}


export function savePendingCustomerTransaction(
    userId: number,
    reference: string,
): void {

    if (!validReference(reference)) {

        throw new Error(
            'Invalid customer transaction reference.',
        );
    }

    reference = reference.toLowerCase();

    const existing =
        loadPendingCustomerTransaction(userId);

    if (existing && existing !== reference) {

        throw new Error(
            'Another customer transaction requires verification.',
        );
    }

    const record = JSON.stringify({
        version: 1,
        userId,
        reference,
    });

    const key = storageKey(userId);

    localStorage.setItem(key, record);

    if (localStorage.getItem(key) !== record) {

        throw new Error(
            'Customer recovery data could not be saved.',
        );
    }

    window.dispatchEvent(
        new Event(RECOVERY_EVENT),
    );
}


export function clearPendingCustomerTransaction(
    userId: number,
    reference: string,
): void {

    if (
        !validReference(reference) ||
        loadPendingCustomerTransaction(userId) !==
            reference.toLowerCase()
    ) {

        throw new Error(
            'Customer recovery record has changed.',
        );
    }

    localStorage.removeItem(
        storageKey(userId),
    );

    window.dispatchEvent(
        new Event(RECOVERY_EVENT),
    );
}


export async function verifyPendingCustomerTransaction(
    userId: number,
    reference: string,
): Promise<CustomerTransaction | null> {

    if (
        !validUserId(userId) ||
        !validReference(reference)
    ) {

        throw new Error(
            'Invalid customer recovery request.',
        );
    }

    const response =
        await customerService.getTransactions({
            reference,
            page: 1,
            page_size: 1,
        });

    const match = response.results.find(
        transaction =>
            transaction.reference.toLowerCase() ===
                reference.toLowerCase(),
    );

    if (!match) {

        return null;
    }

    const detail =
        await customerService.getTransaction(match.id);

    if (
        detail.reference.toLowerCase() !==
            reference.toLowerCase() ||
        detail.created_by_id !== userId
    ) {

        throw new Error(
            'Customer transaction verification mismatch.',
        );
    }

    return detail;
}


export function subscribePendingCustomerTransaction(
    userId: number,
    listener: () => void,
): () => void {

    const key = storageKey(userId);

    function onStorage(event: StorageEvent) {

        if (
            event.key === key ||
            event.key === null
        ) {

            listener();
        }
    }

    window.addEventListener(
        RECOVERY_EVENT,
        listener,
    );

    window.addEventListener(
        'storage',
        onStorage,
    );

    return () => {

        window.removeEventListener(
            RECOVERY_EVENT,
            listener,
        );

        window.removeEventListener(
            'storage',
            onStorage,
        );
    };
}

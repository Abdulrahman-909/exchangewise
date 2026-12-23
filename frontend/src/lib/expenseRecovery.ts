import { expenseService } from '../services/expenses';

import type {
    ExpenseTransaction,
} from '../types/expenses';


export interface ExpenseRecoveryResult {

    state: 'reference-found' | 'unresolved';

    transaction: ExpenseTransaction | null;
}


const RECOVERY_EVENT =
    'exchangewise:expense-recovery-change';


function validUserId(
    userId: number,
): boolean {

    return (
        Number.isSafeInteger(userId) &&
        userId > 0
    );
}


export function isExpenseReference(
    value: unknown,
): value is string {

    return (

        typeof value === 'string' &&

        /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(
            value,
        )
    );
}


function storageKey(
    userId: number,
): string {

    if (!validUserId(userId)) {

        throw new Error(
            'Invalid expense recovery user.',
        );
    }

    return `exchangewise:expenses:pending:v1:${userId}`;
}


export function loadPendingExpenseTransaction(
    userId: number,
): string | null {

    const raw = localStorage.getItem(
        storageKey(userId),
    );

    if (raw === null) {

        return null;
    }

    const parsed: unknown = JSON.parse(raw);

    if (
        !parsed ||
        typeof parsed !== 'object' ||
        Array.isArray(parsed)
    ) {

        throw new Error(
            'Invalid expense recovery record.',
        );
    }

    const record =
        parsed as Record<string, unknown>;

    if (

        Object.keys(record).length !== 3 ||

        record.version !== 1 ||

        record.userId !== userId ||

        !isExpenseReference(record.reference)

    ) {

        throw new Error(
            'Stored expense recovery data is invalid.',
        );
    }

    return record.reference.toLowerCase();
}


export function savePendingExpenseTransaction(
    userId: number,
    reference: string,
): void {

    if (!isExpenseReference(reference)) {

        throw new Error(
            'Invalid expense transaction reference.',
        );
    }

    const normalized =
        reference.toLowerCase();

    const existing =
        loadPendingExpenseTransaction(userId);

    if (

        existing !== null &&

        existing !== normalized

    ) {

        throw new Error(
            'Another expense transaction requires verification.',
        );
    }

    const key = storageKey(userId);

    const record = JSON.stringify({

        version: 1,

        userId,

        reference: normalized,
    });

    localStorage.setItem(
        key,
        record,
    );

    if (
        localStorage.getItem(key) !== record
    ) {

        throw new Error(
            'Expense recovery data could not be saved.',
        );
    }

    window.dispatchEvent(
        new Event(RECOVERY_EVENT),
    );
}


export function clearPendingExpenseTransaction(
    userId: number,
    reference: string,
): void {

    if (!isExpenseReference(reference)) {

        throw new Error(
            'Invalid expense recovery reference.',
        );
    }

    const existing =
        loadPendingExpenseTransaction(userId);

    if (

        existing === null ||

        existing !== reference.toLowerCase()

    ) {

        throw new Error(
            'Expense recovery record has changed.',
        );
    }

    localStorage.removeItem(
        storageKey(userId),
    );

    window.dispatchEvent(
        new Event(RECOVERY_EVENT),
    );
}


export async function verifyPendingExpenseTransaction(
    userId: number,
    reference: string,
): Promise<ExpenseRecoveryResult> {

    if (

        !validUserId(userId) ||

        !isExpenseReference(reference)

    ) {

        throw new Error(
            'Invalid expense recovery request.',
        );
    }

    const normalized =
        reference.toLowerCase();

    const response =
        await expenseService.getTransactions({

            reference: normalized,

            page: 1,

            page_size: 1,
        });

    const match =
        response.results.find(transaction =>

            transaction.reference.toLowerCase()
                === normalized &&

            transaction.created_by_id === userId,
        );

    if (!match) {

        return {

            state: 'unresolved',

            transaction: null,
        };
    }

    const detail =
        await expenseService.getTransaction(
            match.id,
        );

    if (

        detail.id !== match.id ||

        detail.reference.toLowerCase()
            !== normalized ||

        detail.created_by_id !== userId

    ) {

        return {

            state: 'unresolved',

            transaction: null,
        };
    }

    return {

        state: 'reference-found',

        transaction: detail,
    };
}


export function subscribePendingExpenseTransaction(
    userId: number,
    listener: () => void,
): () => void {

    const key =
        storageKey(userId);

    function onStorage(
        event: StorageEvent,
    ) {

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

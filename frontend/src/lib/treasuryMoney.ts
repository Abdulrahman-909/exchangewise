export function createTransactionReference(): string {

    const bytes = new Uint8Array(16);

    globalThis.crypto.getRandomValues(bytes);

    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;

    const hex = Array.from(
        bytes,
        byte => byte.toString(16).padStart(2, '0'),
    ).join('');

    return [
        hex.slice(0, 8),
        hex.slice(8, 12),
        hex.slice(12, 16),
        hex.slice(16, 20),
        hex.slice(20),
    ].join('-');
}


export function validateMovementAmount(
    value: string,
    decimalPlaces: number,
): string {

    const amount = value.trim();

    if (!/^\d+(\.\d+)?$/.test(amount)) {
        throw new Error('Enter a valid monetary amount.');
    }

    if (!/[1-9]/.test(amount)) {
        throw new Error('Amount must be greater than zero.');
    }

    const [whole, fraction = ''] = amount.split('.');

    if (whole.replace(/^0+/, '').length > 18) {
        throw new Error('Amount exceeds the supported limit.');
    }

    if (fraction.length > Math.min(decimalPlaces, 6)) {
        throw new Error(
            `This currency supports ${decimalPlaces} decimal places.`
        );
    }

    return amount;
}


export function formatMoney(value: string): string {

    const [whole, fraction] = value.split('.');

    const formatted = whole.replace(
        /\B(?=(\d{3})+(?!\d))/g,
        ',',
    );

    return fraction === undefined
        ? formatted
        : `${formatted}.${fraction}`;
}

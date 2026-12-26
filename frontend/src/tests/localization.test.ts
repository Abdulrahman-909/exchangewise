import {
    describe,
    expect,
    it,
} from 'vitest';

import {

    moduleLabels,

    roleLabels,

    getModuleLabel,

    getDariStatusLabel,

    formatBusinessDate,

    formatKabulCalendarDate,

    formatKabulDateTime,

    formatLedgerAmount,

} from '../lib/localization';


describe('Dari localization', () => {

    it('provides labels for all eleven application modules', () => {

        expect(
            Object.keys(moduleLabels),
        ).toHaveLength(11);

        expect(
            getModuleLabel('customers'),
        ).toBe('مشتریان');
    });

    it('uses a safe fallback for unknown modules', () => {

        expect(
            getModuleLabel('unknown'),
        ).toBe('داشبورد');
    });

    it('provides labels for all five user roles', () => {

        expect(
            Object.keys(roleLabels),
        ).toHaveLength(5);

        expect(
            roleLabels.accountant,
        ).toBe('محاسب');
    });

    it('translates known transaction statuses', () => {

        expect(
            getDariStatusLabel('pending'),
        ).toBe('در انتظار');

        expect(
            getDariStatusLabel('cash_in'),
        ).toBe('دریافت نقدی');
    });

    it('preserves unknown status values', () => {

        expect(
            getDariStatusLabel('unknown_status'),
        ).toBe('unknown_status');

        expect(
            getDariStatusLabel('toString'),
        ).toBe('toString');
    });

    it('formats Gregorian business dates using the Afghan Solar Hijri calendar', () => {

        const result = formatBusinessDate(
            '2026-12-25',
        );

        expect(result).toContain('۱۴۰۵');

        expect(result).toContain('جدی');
    });

    it('preserves invalid date values without rolling them into another month', () => {

        expect(
            formatBusinessDate('2026-02-30'),
        ).toBe('2026-02-30');

        expect(
            formatBusinessDate('invalid'),
        ).toBe('invalid');
    });

    it('uses Kabul time when determining the calendar date', () => {

        const beforeMidnight = new Date(
            '2026-12-24T19:29:59Z',
        );

        const afterMidnight = new Date(
            '2026-12-24T19:30:00Z',
        );

        expect(
            formatKabulCalendarDate(beforeMidnight),
        ).not.toBe(
            formatKabulCalendarDate(afterMidnight),
        );

        expect(
            formatKabulCalendarDate(afterMidnight),
        ).toBe(
            formatKabulCalendarDate(
                new Date('2026-12-25T06:00:00Z'),
            ),
        );
    });

    it('handles invalid timestamps safely', () => {

        expect(
            formatKabulDateTime('invalid'),
        ).toBe('invalid');
    });

    it('preserves precision for large financial amounts', () => {

        expect(
            formatLedgerAmount('9007199254740993.123456'),
        ).toBe(
            '9,007,199,254,740,993.123456',
        );
    });

    it('preserves negative balances', () => {

        expect(
            formatLedgerAmount('-1250.250000'),
        ).toBe('-1,250.250000');
    });

    it('preserves monetary decimal places and zero values', () => {

        expect(
            formatLedgerAmount('0.000000'),
        ).toBe('0.000000');

        expect(
            formatLedgerAmount('100.50'),
        ).toBe('100.50');
    });
});

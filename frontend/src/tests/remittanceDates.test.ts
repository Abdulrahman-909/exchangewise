import { describe, expect, it } from 'vitest';

import {
    currentKabulBusinessDate,
} from '../lib/remittanceDates';


describe('Remittance business date', () => {

    it('returns the Kabul business date during daytime', () => {

        expect(
            currentKabulBusinessDate(
                new Date('2026-12-20T08:00:00Z'),
            ),
        ).toBe('2026-12-20');

    });


    it('retains the current date just before Kabul midnight', () => {

        expect(
            currentKabulBusinessDate(
                new Date('2026-12-20T19:29:59Z'),
            ),
        ).toBe('2026-12-20');

    });


    it('changes the date at Kabul midnight', () => {

        expect(
            currentKabulBusinessDate(
                new Date('2026-12-20T19:30:00Z'),
            ),
        ).toBe('2026-12-21');

    });


    it('handles month boundaries correctly', () => {

        expect(
            currentKabulBusinessDate(
                new Date('2026-11-30T20:00:00Z'),
            ),
        ).toBe('2026-12-01');

    });


    it('handles year boundaries correctly', () => {

        expect(
            currentKabulBusinessDate(
                new Date('2026-12-31T20:00:00Z'),
            ),
        ).toBe('2027-01-01');

    });

});

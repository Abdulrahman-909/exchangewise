import {
    afterEach,
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    cleanup,
    render,
    screen,
    within,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import LanguageSwitch from '../components/layout/LanguageSwitch';
import Sidebar from '../components/layout/Sidebar';

import {
    changeAppLanguage,
    getSavedLanguage,
    LANGUAGE_STORAGE_KEY,
} from '../i18n';

import { resources } from '../i18n/resources';

import type { UserRole } from '../types/auth';


function renderNavigation(role: UserRole = 'owner') {

    const onNavigate = vi.fn();

    const view = render(
        <>
            <LanguageSwitch />

            <Sidebar
                role={role}
                collapsed={false}
                activePage="dashboard"
                onToggle={vi.fn()}
                onNavigate={onNavigate}
            />
        </>,
    );

    return {
        ...view,
        onNavigate,
    };
}


beforeEach(async () => {

    localStorage.removeItem(LANGUAGE_STORAGE_KEY);

    await changeAppLanguage('fa');
});


afterEach(async () => {

    cleanup();

    vi.restoreAllMocks();

    await changeAppLanguage('fa');

    localStorage.removeItem(LANGUAGE_STORAGE_KEY);
});


describe('Bilingual localization', () => {

    it('provides Dari and English translations for the same keys', () => {

        expect(
            Object.keys(resources.en.translation).sort(),
        ).toEqual(
            Object.keys(resources.fa.translation).sort(),
        );
    });


    it('defaults to Dari without a saved preference', () => {

        localStorage.removeItem(LANGUAGE_STORAGE_KEY);

        expect(getSavedLanguage()).toBe('fa');
    });


    it('rejects unsupported saved languages', () => {

        localStorage.setItem(
            LANGUAGE_STORAGE_KEY,
            'invalid-language',
        );

        expect(getSavedLanguage()).toBe('fa');
    });


    it('displays Dari navigation by default', () => {

        renderNavigation();

        expect(
            screen.getByRole('button', {
                name: 'داشبورد',
            }),
        ).toBeInTheDocument();

        expect(document.documentElement.lang).toBe('fa-AF');

        expect(document.documentElement.dir).toBe('rtl');

        expect(
            screen.getByRole('button', {
                name: 'دری',
            }),
        ).toHaveAttribute('aria-pressed', 'true');
    });


    it('switches navigation and direction to English', async () => {

        const user = userEvent.setup();

        renderNavigation();

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        expect(
            await screen.findByRole('button', {
                name: 'Dashboard',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'Currency Exchange',
            }),
        ).toBeInTheDocument();

        expect(document.documentElement.lang).toBe('en');

        expect(document.documentElement.dir).toBe('ltr');

        expect(
            screen.getByRole('button', {
                name: 'English',
            }),
        ).toHaveAttribute('aria-pressed', 'true');
    });


    it('switches back to Dari without remounting', async () => {

        const user = userEvent.setup();

        renderNavigation();

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        await user.click(
            screen.getByRole('button', {
                name: 'دری',
            }),
        );

        expect(
            await screen.findByRole('button', {
                name: 'داشبورد',
            }),
        ).toBeInTheDocument();

        expect(document.documentElement.dir).toBe('rtl');

        expect(getSavedLanguage()).toBe('fa');
    });


    it('persists the selected language across component remounts', async () => {

        const user = userEvent.setup();

        const view = renderNavigation();

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        expect(getSavedLanguage()).toBe('en');

        view.unmount();

        renderNavigation();

        expect(
            screen.getByRole('button', {
                name: 'Dashboard',
            }),
        ).toBeInTheDocument();

        expect(document.documentElement.dir).toBe('ltr');
    });


    it('preserves navigation identifiers after translation', async () => {

        const user = userEvent.setup();

        const { onNavigate } = renderNavigation();

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        await user.click(
            await screen.findByRole('button', {
                name: 'Remittances',
            }),
        );

        expect(
            onNavigate,
        ).toHaveBeenCalledWith('remittances');
    });


    it('preserves role permissions in English', async () => {

        const user = userEvent.setup();

        renderNavigation('viewer');

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        const navigation = within(
            await screen.findByRole('navigation', {
                name: 'Main navigation',
            }),
        );

        expect(
            navigation.getAllByRole('button'),
        ).toHaveLength(1);

        expect(
            navigation.getByRole('button', {
                name: 'Dashboard',
            }),
        ).toBeInTheDocument();

        expect(
            navigation.queryByRole('button', {
                name: 'Users',
            }),
        ).not.toBeInTheDocument();
    });


    it('supports language switching when storage is unavailable', async () => {

        const user = userEvent.setup();

        renderNavigation();

        vi.spyOn(
            Storage.prototype,
            'setItem',
        ).mockImplementation(() => {

            throw new Error('Storage unavailable.');
        });

        await user.click(
            screen.getByRole('button', {
                name: 'English',
            }),
        );

        expect(
            await screen.findByRole('button', {
                name: 'Dashboard',
            }),
        ).toBeInTheDocument();

        expect(document.documentElement.dir).toBe('ltr');
    });
});

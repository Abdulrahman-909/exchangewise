import { formatKabulDateTime } from '../lib/localization';

import { changeAppLanguage } from '../i18n';

import {
    afterEach,
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    act,
    fireEvent,
    render,
    screen,
    waitFor,
} from '@testing-library/react';

import {
    QueryClient,
    QueryClientProvider,
} from '@tanstack/react-query';

import { AxiosError } from 'axios';

import SettingsPage from '../features/settings/SettingsPage';

import { settingsService } from '../services/settings';

import { currencyService } from '../services/currency';

import type { SystemSettings } from '../types/settings';

import type { Currency } from '../types/currency';


const mocks = vi.hoisted(() => ({
    auth: vi.fn(),
    outlet: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.auth,
}));


vi.mock('react-router-dom', () => ({
    useOutletContext: mocks.outlet,
}));


vi.mock('../services/settings', () => ({
    settingsService: {
        get: vi.fn(),
        update: vi.fn(),
    },
}));


vi.mock('../services/currency', () => ({
    currencyService: {
        getCurrencies: vi.fn(),
    },
}));


const owner = {
    id: 1,
    username: 'settings-owner',
    role: 'owner',
    is_active: true,
};


const defaultSettings: SystemSettings = {

    initialized: false,

    office_name: 'ExchangeWise',

    office_name_fa: '',

    address: '',

    phone_number: '',

    email: '',

    receipt_footer: '',

    default_currency_id: null,

    default_currency_code: null,

    default_currency_is_active: null,

    revision: '0',

    updated_by_id: null,

    updated_by_username: null,

    created_at: null,

    updated_at: null,
};


const configuredSettings: SystemSettings = {

    ...defaultSettings,

    initialized: true,

    office_name: 'Test Exchange Office',

    address: 'Kabul',

    email: 'office@example.com',

    default_currency_id: 1,

    default_currency_code: 'AFN',

    default_currency_is_active: true,

    revision: '1',

    updated_by_id: 1,

    updated_by_username: 'settings-owner',

    created_at: '2026-12-25T08:00:00Z',

    updated_at: '2026-12-25T08:00:00Z',
};


const afn: Currency = {

    id: 1,

    code: 'AFN',

    name_en: 'Afghan Afghani',

    name_fa: 'Afghani',

    symbol: 'AFN',

    decimal_places: 2,

    is_active: true,

    created_at: '2026-12-25T08:00:00Z',

    updated_at: '2026-12-25T08:00:00Z',
};


const usd: Currency = {

    ...afn,

    id: 2,

    code: 'USD',

    name_en: 'US Dollar',

    name_fa: 'Dollar',

    symbol: '$',
};


function button(name: string) {

    return screen.getByRole('button', {
        name,
    });
}


function fill(label: string, value: string) {

    fireEvent.change(
        screen.getByLabelText(label),
        {
            target: { value },
        },
    );
}


function renderPage() {

    const queryClient = new QueryClient({

        defaultOptions: {

            queries: {
                retry: false,
            },
        },
    });

    return render(

        <QueryClientProvider client={queryClient}>

            <SettingsPage />

        </QueryClientProvider>,
    );
}


async function openSettings() {

    renderPage();

    await screen.findByLabelText(
        'Office name (English)',
    );
}


function apiError(
    status: number,
    data: Record<string, unknown>,
) {

    return Object.assign(
        new AxiosError('Request rejected'),
        {
            response: {
                status,
                data,
            },
        },
    );
}


beforeEach(async () => {

    await changeAppLanguage('en');

    vi.resetAllMocks();

    mocks.auth.mockReturnValue({
        user: owner,
    });

    mocks.outlet.mockReturnValue({
        darkMode: false,
        pageTitle: 'Settings',
    });

    vi.mocked(
        settingsService.get,
    ).mockResolvedValue(configuredSettings);

    vi.mocked(
        settingsService.update,
    ).mockResolvedValue({

        ...configuredSettings,

        office_name: 'Updated Office',

        revision: '2',
    });

    vi.mocked(
        currencyService.getCurrencies,
    ).mockResolvedValue({

        count: 2,

        next: null,

        previous: null,

        results: [afn, usd],
    });

    vi.spyOn(
        window,
        'confirm',
    ).mockReturnValue(true);
});


afterEach(() => {

    vi.restoreAllMocks();
});


describe('System Settings permissions', () => {

    it('blocks unauthenticated users', () => {

        mocks.auth.mockReturnValue({
            user: null,
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to manage system settings.',
        );

        expect(
            settingsService.get,
        ).not.toHaveBeenCalled();
    });


    it.each([
        'manager',
        'accountant',
        'cashier',
        'viewer',
    ])('blocks the %s role', role => {

        mocks.auth.mockReturnValue({

            user: {
                ...owner,
                role,
            },
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toBeInTheDocument();

        expect(
            settingsService.get,
        ).not.toHaveBeenCalled();

        expect(
            currencyService.getCurrencies,
        ).not.toHaveBeenCalled();
    });


    it('blocks inactive owners', () => {

        mocks.auth.mockReturnValue({

            user: {
                ...owner,
                is_active: false,
            },
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toBeInTheDocument();

        expect(
            settingsService.get,
        ).not.toHaveBeenCalled();
    });
});


describe('System Settings configuration', () => {

    it('loads the saved configuration', async () => {

        await openSettings();

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('Test Exchange Office');

        expect(
            screen.getByLabelText('Business address'),
        ).toHaveValue('Kabul');

        expect(
            screen.getByLabelText('Email address'),
        ).toHaveValue('office@example.com');

        expect(
            settingsService.get,
        ).toHaveBeenCalledWith(
            expect.any(AbortSignal),
        );
    });


    it('displays the configuration revision and modifier', async () => {

        await openSettings();

        expect(
            screen.getByText('Configured'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('settings-owner'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Revision'),
        ).toBeInTheDocument();
    });


    it('does not allow saving unchanged initialized settings', async () => {

        await openSettings();

        expect(
            button('Save Settings'),
        ).toBeDisabled();

        expect(
            button('Discard Changes'),
        ).toBeDisabled();

        expect(
            settingsService.update,
        ).not.toHaveBeenCalled();
    });


    it('allows initialization of a fresh configuration', async () => {

        vi.mocked(
            settingsService.get,
        ).mockResolvedValue(defaultSettings);

        vi.mocked(
            settingsService.update,
        ).mockResolvedValue(configuredSettings);

        await openSettings();

        expect(
            screen.getByText('Not configured'),
        ).toBeInTheDocument();

        expect(
            button('Save Settings'),
        ).toBeEnabled();

        fireEvent.click(
            button('Save Settings'),
        );

        await screen.findByText(
            'System settings saved successfully.',
        );

        expect(
            settingsService.update,
        ).toHaveBeenCalledWith(
            expect.objectContaining({

                expected_revision: '0',

                office_name: 'ExchangeWise',
            }),
        );
    });


    it('saves settings using the loaded revision', async () => {

        await openSettings();

        fill(
            'Office name (English)',
            'Updated Office',
        );

        expect(
            screen.getByText('You have unsaved changes.'),
        ).toBeInTheDocument();

        fireEvent.click(
            button('Save Settings'),
        );

        await screen.findByText(
            'System settings saved successfully.',
        );

        expect(
            settingsService.update,
        ).toHaveBeenCalledWith(
            expect.objectContaining({

                office_name: 'Updated Office',

                expected_revision: '1',
            }),
        );

        expect(
            button('Save Settings'),
        ).toBeDisabled();
    });


    it('preserves large revision strings without numeric conversion', async () => {

        const revision = '9007199254740993';

        vi.mocked(
            settingsService.get,
        ).mockResolvedValue({

            ...configuredSettings,

            revision,
        });

        await openSettings();

        fill(
            'Office name (English)',
            'Updated Office',
        );

        fireEvent.click(
            button('Save Settings'),
        );

        await waitFor(() => {

            expect(
                settingsService.update,
            ).toHaveBeenCalledWith(
                expect.objectContaining({
                    expected_revision: revision,
                }),
            );
        });

        await screen.findByText(
            'System settings saved successfully.',
        );
    });


    it('rejects a whitespace-only office name', async () => {

        await openSettings();

        fill(
            'Office name (English)',
            '   ',
        );

        fireEvent.submit(
            button('Save Settings').closest('form')!,
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Office name cannot be empty.',
        );

        expect(
            settingsService.update,
        ).not.toHaveBeenCalled();
    });


    it('submits the Dari name and receipt footer', async () => {

        await openSettings();

        const name = '\u0635\u0631\u0627\u0641\u06cc';

        fill('Office name (Dari)', name);

        fill('Receipt footer', 'Thank you.');

        fireEvent.click(
            button('Save Settings'),
        );

        await waitFor(() => {

            expect(
                settingsService.update,
            ).toHaveBeenCalledWith(
                expect.objectContaining({

                    office_name_fa: name,

                    receipt_footer: 'Thank you.',
                }),
            );
        });

        await screen.findByText(
            'System settings saved successfully.',
        );
    });


    it('supports retry after an initial loading failure', async () => {

        vi.mocked(
            settingsService.get,
        ).mockRejectedValueOnce(
            new Error('Unable to load settings.'),
        );

        renderPage();

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Unable to load settings.',
        );

        fireEvent.click(button('Retry'));

        expect(
            await screen.findByLabelText(
                'Office name (English)',
            ),
        ).toHaveValue('Test Exchange Office');
    });
});


describe('System Settings currency preferences', () => {

    it('loads only active currencies', async () => {

        await openSettings();

        await screen.findByRole('option', {
            name: 'AFN - Afghan Afghani',
        });

        expect(
            currencyService.getCurrencies,
        ).toHaveBeenCalledWith({

            is_active: true,

            ordering: 'code',

            page: 1,
        });
    });


    it('saves a numeric default currency identifier', async () => {

        await openSettings();

        await screen.findByRole('option', {
            name: 'USD - US Dollar',
        });

        fill('Default currency', '2');

        fireEvent.click(
            button('Save Settings'),
        );

        await waitFor(() => {

            expect(
                settingsService.update,
            ).toHaveBeenCalledWith(
                expect.objectContaining({
                    default_currency_id: 2,
                }),
            );
        });

        await screen.findByText(
            'System settings saved successfully.',
        );
    });


    it('clears the default currency using null', async () => {

        await openSettings();

        fill('Default currency', '');

        fireEvent.click(
            button('Save Settings'),
        );

        await waitFor(() => {

            expect(
                settingsService.update,
            ).toHaveBeenCalledWith(
                expect.objectContaining({
                    default_currency_id: null,
                }),
            );
        });

        await screen.findByText(
            'System settings saved successfully.',
        );
    });


    it('preserves currency selection across pages', async () => {

        vi.mocked(
            currencyService.getCurrencies,
        ).mockImplementation(async filters => ({

            count: 2,

            next: filters?.page === 2
                ? null
                : 'page-2',

            previous: filters?.page === 2
                ? 'page-1'
                : null,

            results: filters?.page === 2
                ? [usd]
                : [afn],
        }));

        await openSettings();

        await screen.findByRole('option', {
            name: 'AFN - Afghan Afghani',
        });

        fireEvent.click(
            button('Next currencies'),
        );

        await screen.findByRole('option', {
            name: 'USD - US Dollar',
        });

        expect(
            screen.getByLabelText('Default currency'),
        ).toHaveValue('1');

        expect(
            screen.getByText('Page 2'),
        ).toBeInTheDocument();

        fill('Default currency', '2');

        fireEvent.click(
            button('Previous currencies'),
        );

        await screen.findByRole('option', {
            name: 'AFN - Afghan Afghani',
        });

        expect(
            screen.getByLabelText('Default currency'),
        ).toHaveValue('2');
    });


    it('warns about an inactive saved currency', async () => {

        vi.mocked(
            settingsService.get,
        ).mockResolvedValue({

            ...configuredSettings,

            default_currency_is_active: false,
        });

        vi.mocked(
            currencyService.getCurrencies,
        ).mockResolvedValue({

            count: 1,

            next: null,

            previous: null,

            results: [usd],
        });

        await openSettings();

        expect(
            screen.getByText(
                /The saved default currency is inactive/,
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Default currency'),
        ).toHaveValue('1');
    });


    it('allows other settings to be edited when currency loading fails', async () => {

        vi.mocked(
            currencyService.getCurrencies,
        ).mockRejectedValue(
            new Error('Currency service unavailable.'),
        );

        await openSettings();

        await screen.findByText(
            'Unable to load available currencies.',
        );

        fill(
            'Office name (English)',
            'Updated Office',
        );

        fireEvent.click(
            button('Save Settings'),
        );

        await waitFor(() => {

            expect(
                settingsService.update,
            ).toHaveBeenCalledWith(
                expect.objectContaining({
                    default_currency_id: 1,
                    office_name: 'Updated Office',
                }),
            );
        });

        await screen.findByText(
            'System settings saved successfully.',
        );
    });
});


describe('Unsaved changes and conflict recovery', () => {

    it('discards changes only after confirmation', async () => {

        await openSettings();

        fill(
            'Office name (English)',
            'Unsaved Office',
        );

        fireEvent.click(
            button('Discard Changes'),
        );

        expect(
            window.confirm,
        ).toHaveBeenCalledTimes(1);

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('Test Exchange Office');

        expect(
            screen.getByText('Unsaved changes discarded.'),
        ).toBeInTheDocument();

        expect(
            settingsService.update,
        ).not.toHaveBeenCalled();
    });


    it('preserves edits if discard is cancelled', async () => {

        vi.mocked(
            window.confirm,
        ).mockReturnValue(false);

        await openSettings();

        fill(
            'Office name (English)',
            'Unsaved Office',
        );

        fireEvent.click(
            button('Discard Changes'),
        );

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('Unsaved Office');
    });


    it('reloads current configuration from the server', async () => {

        await openSettings();

        vi.mocked(
            settingsService.get,
        ).mockResolvedValue({

            ...configuredSettings,

            office_name: 'Latest Office',

            revision: '2',
        });

        fireEvent.click(
            button('Reload Settings'),
        );

        await screen.findByText(
            'Latest system settings loaded.',
        );

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('Latest Office');
    });


    it('does not reload if discarding edits is declined', async () => {

        vi.mocked(
            window.confirm,
        ).mockReturnValue(false);

        await openSettings();

        const previousCalls =
            vi.mocked(settingsService.get).mock.calls.length;

        fill(
            'Office name (English)',
            'Unsaved Office',
        );

        fireEvent.click(
            button('Reload Settings'),
        );

        expect(
            settingsService.get,
        ).toHaveBeenCalledTimes(previousCalls);

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('Unsaved Office');
    });


    it('preserves edits when another owner saves first', async () => {

        vi.mocked(
            settingsService.update,
        ).mockRejectedValueOnce(
            apiError(409, {
                code: 'settings_conflict',
                current_revision: '2',
            }),
        );

        await openSettings();

        fill(
            'Office name (English)',
            'My Unsaved Office',
        );

        fireEvent.click(
            button('Save Settings'),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Another administrator changed the settings.',
        );

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('My Unsaved Office');

        expect(
            button('Save Settings'),
        ).toBeDisabled();

        expect(
            settingsService.update,
        ).toHaveBeenCalledTimes(1);
    });


    it('uses the newest revision after resolving a conflict', async () => {

        vi.mocked(
            settingsService.update,
        ).mockRejectedValueOnce(
            apiError(409, {
                code: 'settings_conflict',
                current_revision: '2',
            }),
        );

        await openSettings();

        fill(
            'Office name (English)',
            'Conflicting Office',
        );

        fireEvent.click(
            button('Save Settings'),
        );

        await screen.findByRole('alert');

        vi.mocked(
            settingsService.get,
        ).mockResolvedValue({

            ...configuredSettings,

            office_name: 'Latest Office',

            revision: '2',
        });

        fireEvent.click(
            button('Reload Settings'),
        );

        await screen.findByText(
            'Latest system settings loaded.',
        );

        fill(
            'Office name (English)',
            'Updated Office',
        );

        fireEvent.click(
            button('Save Settings'),
        );

        await waitFor(() => {

            expect(
                settingsService.update,
            ).toHaveBeenLastCalledWith(
                expect.objectContaining({

                    expected_revision: '2',

                    office_name: 'Updated Office',
                }),
            );
        });

        await screen.findByText(
            'System settings saved successfully.',
        );
    });


    it('requires verification after an uncertain network failure', async () => {

        vi.mocked(
            settingsService.update,
        ).mockRejectedValueOnce(
            new AxiosError(
                'Network Error',
                'ERR_NETWORK',
            ),
        );

        await openSettings();

        fill(
            'Office name (English)',
            'Potentially Saved Office',
        );

        fireEvent.click(
            button('Save Settings'),
        );

        await screen.findByRole('alert');

        expect(
            button('Save Settings'),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('Potentially Saved Office');

        expect(
            settingsService.update,
        ).toHaveBeenCalledTimes(1);
    });


    it('allows correction after a server validation error', async () => {

        vi.mocked(
            settingsService.update,
        ).mockRejectedValueOnce(
            apiError(400, {
                office_name: [
                    'Invalid office name.',
                ],
            }),
        );

        await openSettings();

        fill(
            'Office name (English)',
            'Invalid Office',
        );

        fireEvent.click(
            button('Save Settings'),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent(
            'Invalid office name.',
        );

        expect(
            button('Save Settings'),
        ).toBeEnabled();

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('Invalid Office');
    });


    it('prevents duplicate submissions while saving', async () => {

        let finish!: (
            configuration: SystemSettings,
        ) => void;

        vi.mocked(
            settingsService.update,
        ).mockReturnValueOnce(
            new Promise(resolve => {
                finish = resolve;
            }),
        );

        await openSettings();

        fill(
            'Office name (English)',
            'Updated Office',
        );

        const form =
            button('Save Settings').closest('form')!;

        fireEvent.submit(form);

        fireEvent.submit(form);

        expect(
            settingsService.update,
        ).toHaveBeenCalledTimes(1);

        expect(
            button('Reload Settings'),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toBeDisabled();

        await act(async () => {

            finish({

                ...configuredSettings,

                office_name: 'Updated Office',

                revision: '2',
            });
        });

        expect(
            await screen.findByText(
                'System settings saved successfully.',
            ),
        ).toBeInTheDocument();
    });


    it('preserves unsaved changes when reloading fails', async () => {

        await openSettings();

        fill(
            'Office name (English)',
            'Unsaved Office',
        );

        vi.mocked(
            settingsService.get,
        ).mockRejectedValueOnce(
            new Error('Reload failed.'),
        );

        fireEvent.click(
            button('Reload Settings'),
        );

        expect(
            await screen.findByRole('alert'),
        ).toHaveTextContent('Reload failed.');

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveValue('Unsaved Office');
    });


    it('supports dark mode', async () => {

        mocks.outlet.mockReturnValue({

            darkMode: true,

            pageTitle: 'Settings',
        });

        await openSettings();

        expect(
            screen.getByLabelText('Office name (English)'),
        ).toHaveClass('bg-slate-800');
    });
});

describe('Bilingual system settings', () => {

    it('preserves configuration fields, currency IDs and exact revision strings during language switching', async () => {

        const revision = '9007199254740993';

        vi.mocked(settingsService.get)
            .mockResolvedValue({
                ...configuredSettings,
                revision,
            });

        await openSettings();

        await screen.findByRole('option', {
            name: 'USD - US Dollar',
        });

        fill(
            'Office name (English)',
            'Updated Office',
        );

        fill(
            'Office name (Dari)',
            'صرافی کابل',
        );

        fill('Business address', 'Kabul, Afghanistan');

        fill('Phone number', '0700123456');

        fill('Email address', 'updated@example.com');

        fill('Receipt footer', 'تشکر از اعتماد شما');

        fill('Default currency', '2');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('heading', {
                name: 'تنظیمات سیستم',
            }).closest('[dir]'),
        ).toHaveAttribute('dir', 'rtl');

        expect(
            screen.getByLabelText('نام صرافی (انگلیسی)'),
        ).toHaveValue('Updated Office');

        expect(
            screen.getByLabelText('نام صرافی (دری)'),
        ).toHaveValue('صرافی کابل');

        expect(
            screen.getByLabelText('آدرس صرافی'),
        ).toHaveValue('Kabul, Afghanistan');

        expect(
            screen.getByLabelText('شماره تماس'),
        ).toHaveValue('0700123456');

        expect(
            screen.getByLabelText('آدرس ایمیل'),
        ).toHaveValue('updated@example.com');

        expect(
            screen.getByLabelText('متن پایانی رسید'),
        ).toHaveValue('تشکر از اعتماد شما');

        expect(
            screen.getByLabelText('اسعار پیش‌فرض'),
        ).toHaveValue('2');

        expect(
            screen.getByRole('option', {
                name: 'USD - دالر امریکایی',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText(revision),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                formatKabulDateTime(configuredSettings.updated_at!),
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText('تغییرات ذخیره‌نشده دارید.'),
        ).toBeInTheDocument();

        expect(settingsService.update)
            .not.toHaveBeenCalled();

        fireEvent.click(button('ذخیره تنظیمات'));

        await screen.findByText(
            'تنظیمات سیستم موفقانه ذخیره شد.',
        );

        expect(settingsService.update)
            .toHaveBeenCalledWith({
                office_name: 'Updated Office',
                office_name_fa: 'صرافی کابل',
                address: 'Kabul, Afghanistan',
                phone_number: '0700123456',
                email: 'updated@example.com',
                receipt_footer: 'تشکر از اعتماد شما',
                default_currency_id: 2,
                expected_revision: revision,
            });

        await act(async () => {
            await changeAppLanguage('en');
        });

        expect(
            screen.getByText(
                'System settings saved successfully.',
            ),
        ).toBeInTheDocument();

        expect(settingsService.update)
            .toHaveBeenCalledTimes(1);
    });


    it('preserves currency pagination and selected currency identifiers', async () => {

        vi.mocked(currencyService.getCurrencies)
            .mockImplementation(async filters => ({
                count: 2,
                next: filters?.page === 2
                    ? null
                    : 'page-2',
                previous: filters?.page === 2
                    ? 'page-1'
                    : null,
                results: filters?.page === 2
                    ? [usd]
                    : [afn],
            }));

        await openSettings();

        await screen.findByRole('option', {
            name: 'AFN - Afghan Afghani',
        });

        fireEvent.click(button('Next currencies'));

        await screen.findByRole('option', {
            name: 'USD - US Dollar',
        });

        fill('Default currency', '2');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText('صفحه 2'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('اسعار پیش‌فرض'),
        ).toHaveValue('2');

        fireEvent.click(button('اسعار قبلی'));

        await screen.findByRole('option', {
            name: 'AFN - افغانی',
        });

        expect(
            screen.getByLabelText('اسعار پیش‌فرض'),
        ).toHaveValue('2');

        expect(
            screen.getByText('صفحه 1'),
        ).toBeInTheDocument();

        expect(settingsService.update)
            .not.toHaveBeenCalled();
    });


    it('localizes inactive currency warnings without replacing the saved preference', async () => {

        vi.mocked(settingsService.get)
            .mockResolvedValue({
                ...configuredSettings,
                default_currency_is_active: false,
            });

        vi.mocked(currencyService.getCurrencies)
            .mockResolvedValue({
                count: 1,
                next: null,
                previous: null,
                results: [usd],
            });

        await openSettings();

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByText(
                /اسعار پیش‌فرض ذخیره‌شده غیرفعال است/,
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('اسعار پیش‌فرض'),
        ).toHaveValue('1');

        expect(
            screen.getByRole('option', {
                name: 'AFN (غیرفعال)',
            }),
        ).toBeInTheDocument();

        expect(settingsService.update)
            .not.toHaveBeenCalled();
    });


    it('preserves unsaved changes when localized discard confirmation is declined', async () => {

        await openSettings();

        fill(
            'Office name (English)',
            'Unsaved Office',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        vi.mocked(window.confirm)
            .mockReturnValueOnce(false);

        fireEvent.click(button('لغو تغییرات'));

        expect(window.confirm)
            .toHaveBeenCalledWith(
                'آیا تغییرات ذخیره‌نشده تنظیمات را لغو می‌کنید؟',
            );

        expect(
            screen.getByLabelText('نام صرافی (انگلیسی)'),
        ).toHaveValue('Unsaved Office');

        fireEvent.click(button('لغو تغییرات'));

        expect(
            screen.getByLabelText('نام صرافی (انگلیسی)'),
        ).toHaveValue('Test Exchange Office');

        expect(
            screen.getByText('تغییرات ذخیره‌نشده لغو شد.'),
        ).toBeInTheDocument();

        expect(settingsService.update)
            .not.toHaveBeenCalled();
    });


    it('preserves revision conflict protections and reloads using the newest revision in Dari', async () => {

        vi.mocked(settingsService.update)
            .mockRejectedValueOnce(
                apiError(409, {
                    code: 'settings_conflict',
                    current_revision: '2',
                }),
            );

        await openSettings();

        fill(
            'Office name (English)',
            'Conflicting Office',
        );

        fireEvent.click(button('Save Settings'));

        await screen.findByRole('alert');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'مدیر دیگری تنظیمات را تغییر داده است.',
        );

        expect(
            screen.getByLabelText('نام صرافی (انگلیسی)'),
        ).toHaveValue('Conflicting Office');

        expect(
            button('ذخیره تنظیمات'),
        ).toBeDisabled();

        vi.mocked(settingsService.get)
            .mockResolvedValue({
                ...configuredSettings,
                office_name: 'Latest Office',
                revision: '2',
            });

        fireEvent.click(
            button('بارگذاری مجدد تنظیمات'),
        );

        expect(window.confirm)
            .toHaveBeenCalledWith(
                'بارگذاری مجدد باعث لغو تغییرات ذخیره‌نشده می‌شود. ادامه می‌دهید؟',
            );

        await screen.findByText(
            'آخرین تنظیمات سیستم بارگذاری شد.',
        );

        expect(
            screen.getByLabelText('نام صرافی (انگلیسی)'),
        ).toHaveValue('Latest Office');

        fill(
            'نام صرافی (انگلیسی)',
            'Updated Office',
        );

        fireEvent.click(button('ذخیره تنظیمات'));

        await screen.findByText(
            'تنظیمات سیستم موفقانه ذخیره شد.',
        );

        expect(settingsService.update)
            .toHaveBeenLastCalledWith(
                expect.objectContaining({
                    expected_revision: '2',
                    office_name: 'Updated Office',
                }),
            );

        expect(settingsService.update)
            .toHaveBeenCalledTimes(2);
    });


    it('preserves verification requirements after uncertain network failures', async () => {

        vi.mocked(settingsService.update)
            .mockRejectedValueOnce(
                new AxiosError(
                    'Network Error',
                    'ERR_NETWORK',
                ),
            );

        await openSettings();

        fill(
            'Office name (English)',
            'Potentially Saved Office',
        );

        fireEvent.click(button('Save Settings'));

        await screen.findByRole('alert');

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'ارتباط قطع شد. تازه‌سازی کنید و تکمیل عملیات را بررسی نمایید.',
        );

        expect(
            screen.getByLabelText('نام صرافی (انگلیسی)'),
        ).toHaveValue('Potentially Saved Office');

        expect(
            button('ذخیره تنظیمات'),
        ).toBeDisabled();

        expect(settingsService.update)
            .toHaveBeenCalledTimes(1);
    });


    it('localizes validation errors without changing unsaved form data', async () => {

        await openSettings();

        fill('Office name (English)', '   ');

        fireEvent.submit(
            button('Save Settings').closest('form')!,
        );

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Office name cannot be empty.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'نام صرافی نمی‌تواند خالی باشد.',
        );

        expect(
            screen.getByLabelText('نام صرافی (انگلیسی)'),
        ).toHaveValue('   ');

        expect(settingsService.update)
            .not.toHaveBeenCalled();
    });


    it('prevents duplicate settings submissions during language switching', async () => {

        let finish!: (
            configuration: SystemSettings,
        ) => void;

        vi.mocked(settingsService.update)
            .mockReturnValueOnce(
                new Promise(resolve => {
                    finish = resolve;
                }),
            );

        await openSettings();

        fill(
            'Office name (English)',
            'Updated Office',
        );

        const form =
            button('Save Settings').closest('form')!;

        fireEvent.submit(form);

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            button('لطفاً منتظر باشید...'),
        ).toBeDisabled();

        expect(
            button('بارگذاری مجدد تنظیمات'),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('نام صرافی (انگلیسی)'),
        ).toBeDisabled();

        fireEvent.submit(form);

        expect(settingsService.update)
            .toHaveBeenCalledTimes(1);

        await act(async () => {
            finish({
                ...configuredSettings,
                office_name: 'Updated Office',
                revision: '2',
            });
        });

        expect(
            await screen.findByText(
                'تنظیمات سیستم موفقانه ذخیره شد.',
            ),
        ).toBeInTheDocument();
    });


    it('preserves settings access restrictions in English and Dari', async () => {

        mocks.auth.mockReturnValue({
            user: {
                ...owner,
                role: 'cashier',
            },
        });

        renderPage();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to manage system settings.',
        );

        await act(async () => {
            await changeAppLanguage('fa');
        });

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'شما صلاحیت مدیریت تنظیمات سیستم را ندارید.',
        );

        expect(
            screen.queryByRole('button', {
                name: 'ذخیره تنظیمات',
            }),
        ).not.toBeInTheDocument();

        expect(settingsService.get)
            .not.toHaveBeenCalled();

        expect(settingsService.update)
            .not.toHaveBeenCalled();

        expect(currencyService.getCurrencies)
            .not.toHaveBeenCalled();
    });

});

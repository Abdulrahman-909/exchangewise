import {
    useEffect,
    useRef,
    useState,
} from 'react';

import type { FormEvent } from 'react';

import { useOutletContext } from 'react-router-dom';

import { useQueryClient } from '@tanstack/react-query';

import {
    Settings,
    Building2,
    Wallet,
    ReceiptText,
    Save,
    RefreshCw,
} from 'lucide-react';

import axios from 'axios';

import { useAuth } from '../../hooks/useAuth';

import {
    settingsKeys,
    useSettingsPermissions,
    useSystemSettings,
} from '../../hooks/useSettings';

import { useCurrencies } from '../../hooks/useCurrencies';

import { settingsService } from '../../services/settings';

import { getApiErrorMessage } from '../../lib/apiErrors';

import type {
    SystemSettings,
    SystemSettingsFields,
} from '../../types/settings';


interface LayoutContext {

    darkMode: boolean;

    pageTitle: string;
}


function editableFields(
    configuration: SystemSettings,
): SystemSettingsFields {

    return {

        office_name: configuration.office_name,

        office_name_fa: configuration.office_name_fa,

        address: configuration.address,

        phone_number: configuration.phone_number,

        email: configuration.email,

        receipt_footer: configuration.receipt_footer,

        default_currency_id: configuration.default_currency_id,
    };
}


function formatDate(value: string | null): string {

    if (!value) return 'Not recorded';

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return '-';

    return new Intl.DateTimeFormat('en-GB', {

        dateStyle: 'medium',

        timeStyle: 'short',

        timeZone: 'Asia/Kabul',

    }).format(date);
}


export default function SettingsPage() {

    const { user } = useAuth();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { canManage } =
        useSettingsPermissions();

    if (!user || !canManage) {

        return (

            <p role="alert">

                You do not have permission to manage system settings.

            </p>

        );
    }

    return (

        <SettingsContent
            key={user.id}
            actorId={user.id}
            darkMode={darkMode}
        />

    );
}


function SettingsContent({
    actorId,
    darkMode,
}: {
    actorId: number;
    darkMode: boolean;
}) {

    const query = useSystemSettings();

    const queryClient = useQueryClient();

    const panel = darkMode

        ? 'border-slate-700 bg-slate-900'

        : 'border-slate-200 bg-white';

    async function reload(): Promise<SystemSettings> {

        const result = await query.refetch({
            throwOnError: true,
        });

        if (!result.data) {

            throw new Error(
                'Unable to retrieve system settings.',
            );
        }

        return result.data;
    }


    return (

        <div className="space-y-6" dir="ltr">

            <section className={`rounded-2xl border p-6 ${panel}`}>

                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">

                        <Settings size={28} />

                    </div>

                    <div>

                        <h1 className="text-2xl font-bold">

                            System Settings

                        </h1>

                        <p className="mt-2 opacity-70">

                            Manage exchange office information
                            and shared business preferences.

                        </p>

                    </div>

                </div>

            </section>


            {query.data ? (

                <SettingsEditor

                    initial={query.data}

                    darkMode={darkMode}

                    reload={reload}

                    onSaved={configuration => {

                        queryClient.setQueryData(
                            settingsKeys.configuration(actorId),
                            configuration,
                        );
                    }}

                />

            ) : query.isError ? (

                <section className={`space-y-4 rounded-2xl border p-6 ${panel}`}>

                    <p role="alert" className="text-red-500">

                        {getApiErrorMessage(query.error)}

                    </p>

                    <button
                        type="button"
                        onClick={() => void query.refetch()}
                        className="rounded-lg border border-slate-500/40 px-4 py-2"
                    >

                        Retry

                    </button>

                </section>

            ) : (

                <p role="status">

                    Loading system settings...

                </p>

            )}

        </div>

    );
}


function SettingsEditor({
    initial,
    darkMode,
    reload,
    onSaved,
}: {
    initial: SystemSettings;
    darkMode: boolean;
    reload: () => Promise<SystemSettings>;
    onSaved: (configuration: SystemSettings) => void;
}) {

    const busy = useRef(false);

    const mounted = useRef(false);

    const [saved, setSaved] =
        useState(initial);

    const [draft, setDraft] =
        useState(() => editableFields(initial));

    const [selectedCurrencyLabel, setSelectedCurrencyLabel] =
        useState(initial.default_currency_code ?? '');

    const [currencyPage, setCurrencyPage] =
        useState(1);

    const [pending, setPending] =
        useState(false);

    const [needsReload, setNeedsReload] =
        useState(false);

    const [error, setError] =
        useState('');

    const [notice, setNotice] =
        useState('');


    const currencyQuery = useCurrencies({

        is_active: true,

        ordering: 'code',

        page: currencyPage,
    });

    const currencies =
        currencyQuery.data?.results ?? [];

    const dirty =
        JSON.stringify(draft) !== JSON.stringify(
            editableFields(saved),
        );


    useEffect(() => {

        mounted.current = true;

        return () => {

            mounted.current = false;
        };

    }, []);


    useEffect(() => {

        if (!dirty && !pending) return;

        function preventAccidentalExit(
            event: BeforeUnloadEvent,
        ) {

            event.preventDefault();

            event.returnValue = '';
        }

        window.addEventListener(
            'beforeunload',
            preventAccidentalExit,
        );

        return () => {

            window.removeEventListener(
                'beforeunload',
                preventAccidentalExit,
            );
        };

    }, [dirty, pending]);


    const panel = darkMode

        ? 'border-slate-700 bg-slate-900'

        : 'border-slate-200 bg-white';

    const inputClass = `
        w-full rounded-lg border px-3 py-2.5
        outline-none focus:ring-2 focus:ring-blue-500
        ${
            darkMode
                ? 'border-slate-700 bg-slate-800 text-white'
                : 'border-slate-300 bg-white text-slate-900'
        }
        disabled:opacity-50
    `;

    const buttonClass =
        'rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-40';


    function changeField<
        K extends keyof SystemSettingsFields,
    >(
        field: K,
        value: SystemSettingsFields[K],
    ) {

        if (busy.current) return;

        setDraft(previous => ({

            ...previous,

            [field]: value,
        }));

        setNotice('');
    }


    function applySnapshot(
        configuration: SystemSettings,
    ) {

        setSaved(configuration);

        setDraft(editableFields(configuration));

        setSelectedCurrencyLabel(
            configuration.default_currency_code ?? '',
        );

        setNeedsReload(false);

        setError('');

        onSaved(configuration);
    }


    function discardChanges() {

        if (busy.current || !dirty) return;

        if (!window.confirm(
            'Discard your unsaved settings changes?',
        )) return;

        setDraft(editableFields(saved));

        setSelectedCurrencyLabel(
            saved.default_currency_code ?? '',
        );

        setNotice('Unsaved changes discarded.');

        if (!needsReload) {

            setError('');
        }
    }


    async function reloadSettings() {

        if (busy.current) return;

        if (
            dirty
            && !window.confirm(
                'Reloading will discard your unsaved changes. Continue?',
            )
        ) return;

        busy.current = true;

        setPending(true);

        setError('');

        setNotice('');

        try {

            const configuration = await reload();

            if (!mounted.current) return;

            applySnapshot(configuration);

            setNotice('Latest system settings loaded.');

        } catch (requestError) {

            if (mounted.current) {

                setError(
                    getApiErrorMessage(requestError),
                );
            }

        } finally {

            busy.current = false;

            if (mounted.current) {

                setPending(false);
            }
        }
    }


    async function saveSettings(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (
            busy.current
            || needsReload
            || (!dirty && saved.initialized)
        ) return;

        setError('');

        setNotice('');

        if (!draft.office_name.trim()) {

            setError(
                'Office name cannot be empty.',
            );

            return;
        }

        busy.current = true;

        setPending(true);

        try {

            const configuration =
                await settingsService.update({

                    ...draft,

                    expected_revision: saved.revision,
                });

            if (!mounted.current) return;

            applySnapshot(configuration);

            setNotice(
                'System settings saved successfully.',
            );

        } catch (requestError) {

            if (!mounted.current) return;

            const status =
                axios.isAxiosError(requestError)

                    ? requestError.response?.status

                    : undefined;

            if (status === 409) {

                setNeedsReload(true);

                setError(
                    'Another administrator changed the settings. '
                    + 'Your unsaved changes have been preserved. '
                    + 'Reload settings before saving again.',
                );

            } else {

                if (
                    status === undefined
                    || status === 401
                    || status === 403
                    || status >= 500
                ) {

                    setNeedsReload(true);
                }

                setError(
                    getApiErrorMessage(requestError),
                );
            }

        } finally {

            busy.current = false;

            if (mounted.current) {

                setPending(false);
            }
        }
    }


    const selectedCurrencyMissingFromPage =
        draft.default_currency_id !== null
        && !currencies.some(
            currency =>
                currency.id === draft.default_currency_id,
        );

    const selectedSavedCurrencyIsInactive =
        draft.default_currency_id !== null
        && draft.default_currency_id === saved.default_currency_id
        && saved.default_currency_is_active === false;


    return (

        <form
            onSubmit={event => void saveSettings(event)}
            className="space-y-6"
        >

            {notice && (

                <p
                    role="status"
                    className="rounded-xl border border-emerald-500/40 p-4 text-emerald-500"
                >

                    {notice}

                </p>

            )}


            {error && (

                <div
                    role="alert"
                    className="rounded-xl border border-red-500/40 p-4 text-red-500"
                >

                    {error}

                </div>

            )}


            {needsReload && (

                <p className="rounded-xl border border-amber-500/40 p-4 text-amber-500">

                    Reload the configuration to verify its current
                    state before attempting another save.

                </p>

            )}


            <fieldset disabled={pending} className="space-y-6">

                <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                    <div className="flex items-center gap-3">

                        <Building2 size={23} className="text-primary" />

                        <h2 className="text-xl font-bold">

                            Business Information

                        </h2>

                    </div>

                    <div className="grid gap-5 md:grid-cols-2">

                        {([
                            ['office_name', 'Office name (English)', 150],
                            ['office_name_fa', 'Office name (Dari)', 150],
                            ['phone_number', 'Phone number', 50],
                            ['email', 'Email address', 254],
                        ] as const).map(([field, label, maxLength]) => (

                            <label key={field} className="space-y-2">

                                <span className="text-sm font-medium">

                                    {label}

                                </span>

                                <input

                                    type={field === 'email'
                                        ? 'email'
                                        : field === 'phone_number'
                                            ? 'tel'
                                            : 'text'}

                                    dir={field === 'office_name_fa'
                                        ? 'rtl'
                                        : 'ltr'}

                                    required={field === 'office_name'}

                                    value={draft[field]}

                                    maxLength={maxLength}

                                    onChange={event =>
                                        changeField(
                                            field,
                                            event.target.value,
                                        )}

                                    className={inputClass}
                                />

                            </label>

                        ))}

                        <label className="space-y-2 md:col-span-2">

                            <span className="text-sm font-medium">

                                Business address

                            </span>

                            <textarea

                                dir="auto"

                                rows={3}

                                maxLength={500}

                                value={draft.address}

                                onChange={event =>
                                    changeField(
                                        'address',
                                        event.target.value,
                                    )}

                                className={inputClass}
                            />

                        </label>

                    </div>

                </section>


                <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                    <div className="flex items-center gap-3">

                        <Wallet size={23} className="text-primary" />

                        <h2 className="text-xl font-bold">

                            Currency Preferences

                        </h2>

                    </div>

                    <label className="block max-w-lg space-y-2">

                        <span className="text-sm font-medium">

                            Default currency

                        </span>

                        <select

                            value={draft.default_currency_id ?? ''}

                            onChange={event => {

                                const value = event.target.value;

                                const id = value === ''
                                    ? null
                                    : Number(value);

                                changeField(
                                    'default_currency_id',
                                    id,
                                );

                                setSelectedCurrencyLabel(
                                    currencies.find(
                                        currency => currency.id === id,
                                    )?.code
                                    ?? (
                                        id === saved.default_currency_id
                                            ? saved.default_currency_code ?? ''
                                            : ''
                                    ),
                                );
                            }}

                            className={inputClass}
                        >

                            <option value="">

                                No default currency

                            </option>

                            {selectedCurrencyMissingFromPage && (

                                <option value={draft.default_currency_id!}>

                                    {selectedCurrencyLabel
                                        || `Selected currency #${draft.default_currency_id}`}

                                    {selectedSavedCurrencyIsInactive
                                        ? ' (Inactive)'
                                        : ''}

                                </option>

                            )}

                            {currencies.map(currency => (

                                <option
                                    key={currency.id}
                                    value={currency.id}
                                >

                                    {currency.code} - {currency.name_en}

                                </option>

                            ))}

                        </select>

                    </label>


                    <div className="flex flex-wrap items-center gap-3">

                        <button
                            type="button"
                            disabled={
                                currencyPage <= 1
                                || currencyQuery.isFetching
                            }
                            onClick={() =>
                                setCurrencyPage(previous =>
                                    Math.max(1, previous - 1),
                                )}
                            className={buttonClass}
                        >

                            Previous currencies

                        </button>

                        <span className="text-sm">

                            Page {currencyPage}

                        </span>

                        <button
                            type="button"
                            disabled={
                                !currencyQuery.data?.next
                                || currencyQuery.isFetching
                            }
                            onClick={() =>
                                setCurrencyPage(previous => previous + 1)}
                            className={buttonClass}
                        >

                            Next currencies

                        </button>

                    </div>


                    {currencyQuery.isPending && (

                        <p role="status">

                            Loading currencies...

                        </p>

                    )}


                    {currencyQuery.isError && (

                        <div className="space-y-2">

                            <p role="alert" className="text-red-500">

                                Unable to load available currencies.

                            </p>

                            <button
                                type="button"
                                onClick={() =>
                                    void currencyQuery.refetch()}
                                className={buttonClass}
                            >

                                Retry currencies

                            </button>

                        </div>

                    )}


                    {selectedSavedCurrencyIsInactive && (

                        <p className="rounded-lg border border-amber-500/40 p-3 text-sm text-amber-500">

                            The saved default currency is inactive.
                            Select another active currency or clear
                            the preference.

                        </p>

                    )}


                    <p className="text-sm opacity-70">

                        This is a business preference only.
                        Changing it does not convert currency
                        balances or modify accounting records.

                    </p>

                </section>


                <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                    <div className="flex items-center gap-3">

                        <ReceiptText size={23} className="text-primary" />

                        <h2 className="text-xl font-bold">

                            Receipt Preferences

                        </h2>

                    </div>

                    <label className="block space-y-2">

                        <span className="text-sm font-medium">

                            Receipt footer

                        </span>

                        <textarea
                            dir="auto"
                            value={draft.receipt_footer}
                            maxLength={500}
                            rows={4}
                            onChange={event =>
                                changeField(
                                    'receipt_footer',
                                    event.target.value,
                                )}
                            className={inputClass}
                            placeholder="Thank you for your business."
                        />

                    </label>

                    <p className="text-sm opacity-70">

                        {draft.receipt_footer.length}/500 characters

                    </p>

                </section>

            </fieldset>


            <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                <h2 className="text-xl font-bold">

                    Configuration Information

                </h2>

                <dl className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">

                    {[
                        ['Status', saved.initialized ? 'Configured' : 'Not configured'],
                        ['Revision', saved.revision],
                        ['Last updated by', saved.updated_by_username ?? 'Not recorded'],
                        ['Last updated (Kabul)', formatDate(saved.updated_at)],
                    ].map(([label, value]) => (

                        <div
                            key={label}
                            className="rounded-xl border border-slate-500/30 p-4"
                        >

                            <dt className="text-sm opacity-70">

                                {label}

                            </dt>

                            <dd className="mt-2 break-words font-semibold">

                                {value}

                            </dd>

                        </div>

                    ))}

                </dl>


                {dirty && (

                    <p className="text-sm text-amber-500">

                        You have unsaved changes.

                    </p>

                )}


                <div className="flex flex-wrap gap-3 border-t border-slate-500/30 pt-5">

                    <button
                        type="submit"
                        disabled={
                            pending
                            || needsReload
                            || (!dirty && saved.initialized)
                        }
                        className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-3 font-medium text-white disabled:opacity-50"
                    >

                        <Save size={18} />

                        {pending
                            ? 'Please wait...'
                            : 'Save Settings'}

                    </button>


                    <button
                        type="button"
                        disabled={pending || !dirty}
                        onClick={discardChanges}
                        className={buttonClass}
                    >

                        Discard Changes

                    </button>


                    <button
                        type="button"
                        disabled={pending}
                        onClick={() => void reloadSettings()}
                        className={`flex items-center gap-2 ${buttonClass}`}
                    >

                        <RefreshCw size={18} />

                        Reload Settings

                    </button>

                </div>

            </section>

        </form>

    );
}

import { useAppLanguage } from '../../i18n';

import type { AppLanguage } from '../../i18n';

import {
    formatKabulDateTime,
    getDariCurrencyName,
} from '../../lib/localization';

import { settingsMessageKeys } from '../../i18n/settingsResources';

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


function formatDate(
    value: string | null,
    language: AppLanguage,
    notRecorded: string,
): string {

    if (!value) return notRecorded;

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return '-';

    if (language === 'fa') {
        return formatKabulDateTime(value);
    }

    return new Intl.DateTimeFormat('en-GB', {

        dateStyle: 'medium',

        timeStyle: 'short',

        timeZone: 'Asia/Kabul',

    }).format(date);
}


export default function SettingsPage() {

    const { t } = useAppLanguage();

    const { user } = useAuth();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { canManage } =
        useSettingsPermissions();

    if (!user || !canManage) {

        return (

            <p role="alert">

                {t('settings.denied')}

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

    const { t, direction } = useAppLanguage();

    const query = useSystemSettings();

    function localizedError(error: unknown): string {

        const message = getApiErrorMessage(error);

        const key = settingsMessageKeys[message];

        return typeof key === 'string'
            ? t(key)
            : message;
    }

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

        <div className="space-y-6" dir={direction}>

            <section className={`rounded-2xl border p-6 ${panel}`}>

                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">

                        <Settings size={28} />

                    </div>

                    <div>

                        <h1 className="text-2xl font-bold">

                            {t('settings.title')}

                        </h1>

                        <p className="mt-2 opacity-70">

                            {t('settings.description')}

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

                        {localizedError(query.error)}

                    </p>

                    <button
                        type="button"
                        onClick={() => void query.refetch()}
                        className="rounded-lg border border-slate-500/40 px-4 py-2"
                    >

                        {t('settings.retry')}

                    </button>

                </section>

            ) : (

                <p role="status">

                    {t('settings.loading')}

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

    const { t, language } = useAppLanguage();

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

    function localizedMessage(message: string): string {

        const key = settingsMessageKeys[message];

        return typeof key === 'string'
            ? t(key)
            : message;
    }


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
            t('settings.confirmDiscard'),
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
                t('settings.confirmReload'),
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

                    {localizedMessage(notice)}

                </p>

            )}


            {error && (

                <div
                    role="alert"
                    className="rounded-xl border border-red-500/40 p-4 text-red-500"
                >

                    {localizedMessage(error)}

                </div>

            )}


            {needsReload && (

                <p className="rounded-xl border border-amber-500/40 p-4 text-amber-500">

                    {t('settings.reloadWarning')}

                </p>

            )}


            <fieldset disabled={pending} className="space-y-6">

                <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                    <div className="flex items-center gap-3">

                        <Building2 size={23} className="text-primary" />

                        <h2 className="text-xl font-bold">

                            {t('settings.businessInformation')}

                        </h2>

                    </div>

                    <div className="grid gap-5 md:grid-cols-2">

                        {([
                            ['office_name', t('settings.officeNameEnglish'), 150],
                            ['office_name_fa', t('settings.officeNameDari'), 150],
                            ['phone_number', t('settings.phone'), 50],
                            ['email', t('settings.email'), 254],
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

                                {t('settings.address')}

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

                            {t('settings.currencyPreferences')}

                        </h2>

                    </div>

                    <label className="block max-w-lg space-y-2">

                        <span className="text-sm font-medium">

                            {t('settings.defaultCurrency')}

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

                                {t('settings.noDefaultCurrency')}

                            </option>

                            {selectedCurrencyMissingFromPage && (

                                <option value={draft.default_currency_id!}>

                                    {selectedCurrencyLabel
                                        || t('settings.selectedCurrency', { id: draft.default_currency_id })}

                                    {selectedSavedCurrencyIsInactive
                                        ? t('settings.inactiveSuffix')
                                        : ''}

                                </option>

                            )}

                            {currencies.map(currency => (

                                <option
                                    key={currency.id}
                                    value={currency.id}
                                >

                                    {currency.code} - {
                                        language === 'fa'
                                            ? getDariCurrencyName(
                                                currency.code,
                                                currency.name_fa || currency.name_en,
                                            )
                                            : currency.name_en
                                    }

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

                            {t('settings.previousCurrencies')}

                        </button>

                        <span className="text-sm">

                            {t('settings.currencyPage', { page: currencyPage })}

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

                            {t('settings.nextCurrencies')}

                        </button>

                    </div>


                    {currencyQuery.isPending && (

                        <p role="status">

                            {t('settings.loadingCurrencies')}

                        </p>

                    )}


                    {currencyQuery.isError && (

                        <div className="space-y-2">

                            <p role="alert" className="text-red-500">

                                {t('settings.currencyLoadError')}

                            </p>

                            <button
                                type="button"
                                onClick={() =>
                                    void currencyQuery.refetch()}
                                className={buttonClass}
                            >

                                {t('settings.retryCurrencies')}

                            </button>

                        </div>

                    )}


                    {selectedSavedCurrencyIsInactive && (

                        <p className="rounded-lg border border-amber-500/40 p-3 text-sm text-amber-500">

                            {t('settings.inactiveCurrencyWarning')}

                        </p>

                    )}


                    <p className="text-sm opacity-70">

                        {t('settings.currencyExplanation')}

                    </p>

                </section>


                <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                    <div className="flex items-center gap-3">

                        <ReceiptText size={23} className="text-primary" />

                        <h2 className="text-xl font-bold">

                            {t('settings.receiptPreferences')}

                        </h2>

                    </div>

                    <label className="block space-y-2">

                        <span className="text-sm font-medium">

                            {t('settings.receiptFooter')}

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
                            placeholder={t('settings.receiptPlaceholder')}
                        />

                    </label>

                    <p className="text-sm opacity-70">

                        {t('settings.receiptCharacters', { count: draft.receipt_footer.length })}

                    </p>

                </section>

            </fieldset>


            <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                <h2 className="text-xl font-bold">

                    {t('settings.configurationInformation')}

                </h2>

                <dl className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">

                    {[
                        [t('settings.status'), saved.initialized ? t('settings.configured') : t('settings.notConfigured')],
                        [t('settings.revision'), saved.revision],
                        [t('settings.updatedBy'), saved.updated_by_username ?? t('settings.notRecorded')],
                        [t('settings.updatedAt'), formatDate(saved.updated_at, language, t('settings.notRecorded'))],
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

                        {t('settings.unsavedChanges')}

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
                            ? t('settings.waiting')
                            : t('settings.save')}

                    </button>


                    <button
                        type="button"
                        disabled={pending || !dirty}
                        onClick={discardChanges}
                        className={buttonClass}
                    >

                        {t('settings.discard')}

                    </button>


                    <button
                        type="button"
                        disabled={pending}
                        onClick={() => void reloadSettings()}
                        className={`flex items-center gap-2 ${buttonClass}`}
                    >

                        <RefreshCw size={18} />

                        {t('settings.reload')}

                    </button>

                </div>

            </section>

        </form>

    );
}

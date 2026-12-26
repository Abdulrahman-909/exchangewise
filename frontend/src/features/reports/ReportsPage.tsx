import { useExchangeLocalization } from '../../i18n/useExchangeLocalization';
import { reportPageErrorKeys } from '../../i18n/reportPageResources';
import { useState } from 'react';

import { useOutletContext } from 'react-router-dom';

import { FileBarChart } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';

import { useCurrencies } from '../../hooks/useCurrencies';

import {
    useFinancialReport,
    useReportPermissions,
} from '../../hooks/useReports';

import { getApiErrorMessage } from '../../lib/apiErrors';

import type {
    ReportType,
    ReportRequest,
} from '../../types/reports';

import ReportDocument from './components/ReportDocument';

import { reportTitles } from './reportTitles';

import {
    downloadFinancialReportCsv,
    printFinancialReport,
} from './components/reportExport';


const reportTypes: ReportType[] = [
    'trial_balance',
    'profit_and_loss',
    'balance_sheet',
    'daily_financial_report',
];


function kabulToday(): string {

    const parts = new Intl.DateTimeFormat('en-CA', {
        timeZone: 'Asia/Kabul',
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
    }).formatToParts(new Date());

    const value = (type: string) =>
        parts.find(part => part.type === type)?.value ?? '';

    return `${value('year')}-${value('month')}-${value('day')}`;
}


interface LayoutContext {
    darkMode: boolean;
    pageTitle: string;
}


export default function ReportsPage() {

    const { t } = useExchangeLocalization();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { user } = useAuth();

    const { canView } =
        useReportPermissions();

    if (!user || !canView) {

        return (

            <p role="alert">
                {t('reports.page.permissionDenied')}
            </p>

        );
    }

    return (

        <ReportsContent
            key={user.id}
            darkMode={darkMode}
        />

    );
}


function ReportsContent({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const {
        t,
        currencyName,
        errorText,
    } = useExchangeLocalization();

    function reportErrorText(message: string): string {

        if (
            Object.prototype.hasOwnProperty.call(
                reportPageErrorKeys,
                message,
            )
        ) {

            return t(reportPageErrorKeys[message], {
                defaultValue: message,
            });
        }

        return errorText(message);
    }

    const [reportType, setReportType] =
        useState<ReportType>('trial_balance');

    const [currencyCode, setCurrencyCode] =
        useState('');

    const [currencyPage, setCurrencyPage] =
        useState(1);

    const [asOf, setAsOf] =
        useState(kabulToday);

    const [dateFrom, setDateFrom] =
        useState(kabulToday);

    const [dateTo, setDateTo] =
        useState(kabulToday);

    const [reportDate, setReportDate] =
        useState(kabulToday);

    const [includeEmpty, setIncludeEmpty] =
        useState(false);

    const [request, setRequest] =
        useState<ReportRequest | null>(null);

    const [exportError, setExportError] =
        useState('');

    const [validationError, setValidationError] =
        useState('');

    const currenciesQuery = useCurrencies({
        page: currencyPage,
    });

    const currencies =
        currenciesQuery.data?.results ?? [];

    const reportQuery = useFinancialReport(request);

    const panel = darkMode

        ? 'border-slate-700 bg-slate-900'

        : 'border-slate-200 bg-white';

    const inputClass = darkMode

        ? 'border-slate-700 bg-slate-800'

        : 'border-slate-300 bg-white';

    const buttonClass =
        'rounded-lg border border-slate-500/40 px-4 py-2 text-sm disabled:opacity-40';


    function selectReport(type: ReportType) {

        if (type === reportType) {
            return;
        }

        setExportError('');
        setReportType(type);
        setRequest(null);
        setValidationError('');
    }


    function generateReport() {

        setExportError('');
        setValidationError('');

        const commonFilters = {

            currency_code:
                currencyCode || undefined,

            include_empty: includeEmpty,
        };

        let nextRequest: ReportRequest;

        if (reportType === 'profit_and_loss') {

            if (!dateFrom || !dateTo) {

                setValidationError(
                    'reports.page.bothDatesRequired',
                );

                return;
            }

            if (dateFrom > dateTo) {

                setValidationError(
                    'reports.page.invalidDates',
                );

                return;
            }

            nextRequest = {

                type: reportType,

                filters: {

                    ...commonFilters,

                    date_from: dateFrom,

                    date_to: dateTo,
                },
            };

        } else if (
            reportType === 'daily_financial_report'
        ) {

            if (!reportDate) {

                setValidationError(
                    'reports.page.reportDateRequired',
                );

                return;
            }

            nextRequest = {

                type: reportType,

                filters: {

                    ...commonFilters,

                    report_date: reportDate,
                },
            };

        } else {

            if (!asOf) {

                setValidationError(
                    'reports.page.asOfRequired',
                );

                return;
            }

            nextRequest = {

                type: reportType,

                filters: {

                    ...commonFilters,

                    as_of: asOf,
                },
            };
        }

        if (
            JSON.stringify(request) ===
            JSON.stringify(nextRequest)
        ) {

            void reportQuery.refetch();

            return;
        }

        setRequest(nextRequest);
    }


    function exportReport(
        action: 'print' | 'csv',
    ) {

        setExportError('');

        const report = reportQuery.data;

        if (
            !request ||
            !report ||
            reportQuery.isFetching ||
            reportQuery.isError
        ) {

            return;
        }

        try {

            if (action === 'print') {

                printFinancialReport(report);

            } else {

                downloadFinancialReportCsv(report);
            }

        } catch (error) {

            setExportError(
                error instanceof Error
                    ? error.message
                    : 'Unable to export financial report.',
            );
        }
    }


    function resetFilters() {

        setExportError('');

        const today = kabulToday();

        setCurrencyCode('');
        setCurrencyPage(1);

        setAsOf(today);
        setDateFrom(today);
        setDateTo(today);
        setReportDate(today);

        setIncludeEmpty(false);
        setValidationError('');
        setRequest(null);
    }


    return (

        <div className="space-y-6">

            <section className={`rounded-2xl border p-6 ${panel}`}>

                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">

                        <FileBarChart size={28} />

                    </div>

                    <div>

                        <h1 className="text-2xl font-bold">
                            {t('reports.page.title')}
                        </h1>

                        <p className="mt-1 text-sm opacity-70">
                            {t('reports.page.description')}
                        </p>

                    </div>

                </div>

            </section>

            <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                <div className="flex flex-wrap gap-2">

                    {reportTypes.map(type => (

                        <button
                            key={type}
                            type="button"
                            aria-pressed={reportType === type}
                            onClick={() => selectReport(type)}
                            className={`rounded-lg px-4 py-2 text-sm font-medium ${
                                reportType === type
                                    ? 'bg-blue-600 text-white'
                                    : 'border border-slate-500/40'
                            }`}
                        >

                            {t('reports.type.' + type, {
                                defaultValue: reportTitles[type],
                            })}

                        </button>

                    ))}

                </div>

                <form
                    className="space-y-5 border-t border-slate-500/30 pt-5"
                    onSubmit={event => {

                        event.preventDefault();

                        generateReport();
                    }}
                >

                    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">

                        <div className="space-y-2">

                            <label className="block space-y-1">

                                <span className="text-sm font-medium">
                                    {t('reports.page.currency')}
                                </span>

                                <select
                                    value={currencyCode}
                                    onChange={event =>
                                        setCurrencyCode(event.target.value)
                                    }
                                    className={`w-full rounded-lg border p-3 ${inputClass}`}
                                >

                                    <option value="">
                                        {t('reports.page.allCurrencies')}
                                    </option>

                                    {currencyCode &&
                                        !currencies.some(
                                            currency => currency.code === currencyCode,
                                        ) && (

                                        <option value={currencyCode}>
                                            {currencyCode}
                                        </option>

                                    )}

                                    {currencies.map(currency => (

                                        <option
                                            key={currency.id}
                                            value={currency.code}
                                        >

                                            {currency.code} - {currencyName(currency.code, currency.name_en)}

                                            {!currency.is_active ? ' (' + t('reports.page.inactive') + ')' : ''}

                                        </option>

                                    ))}

                                </select>

                            </label>

                            <div className="flex items-center gap-2">

                                <button
                                    type="button"
                                    disabled={
                                        !currenciesQuery.data?.previous ||
                                        currenciesQuery.isFetching
                                    }
                                    onClick={() =>
                                        setCurrencyPage(page =>
                                            Math.max(1, page - 1),
                                        )
                                    }
                                    className={buttonClass}
                                >
                                    {t('reports.page.previousCurrencies')}
                                </button>

                                <span className="text-sm">
                                    {t('reports.page.currencyPage', { page: currencyPage })}
                                </span>

                                <button
                                    type="button"
                                    disabled={
                                        !currenciesQuery.data?.next ||
                                        currenciesQuery.isFetching
                                    }
                                    onClick={() =>
                                        setCurrencyPage(page => page + 1)
                                    }
                                    className={buttonClass}
                                >
                                    {t('reports.page.nextCurrencies')}
                                </button>

                            </div>

                            {currenciesQuery.isError && (

                                <p className="text-sm text-red-500">
                                    {t('reports.page.currencyError')}
                                </p>

                            )}

                        </div>

                        {reportType === 'profit_and_loss' ? (

                            <>

                                <label className="space-y-1">

                                    <span className="block text-sm font-medium">
                                        {t('reports.page.fromDate')}
                                    </span>

                                    <input
                                        type="date"
                                        dir="ltr"
                                        value={dateFrom}
                                        onChange={event =>
                                            setDateFrom(event.target.value)
                                        }
                                        className={`w-full rounded-lg border p-3 ${inputClass}`}
                                    />

                                </label>

                                <label className="space-y-1">

                                    <span className="block text-sm font-medium">
                                        {t('reports.page.toDate')}
                                    </span>

                                    <input
                                        type="date"
                                        dir="ltr"
                                        value={dateTo}
                                        onChange={event =>
                                            setDateTo(event.target.value)
                                        }
                                        className={`w-full rounded-lg border p-3 ${inputClass}`}
                                    />

                                </label>

                            </>

                        ) : reportType === 'daily_financial_report' ? (

                            <label className="space-y-1">

                                <span className="block text-sm font-medium">
                                    {t('reports.page.reportDate')}
                                </span>

                                <input
                                    type="date"
                                    dir="ltr"
                                    value={reportDate}
                                    onChange={event =>
                                        setReportDate(event.target.value)
                                    }
                                    className={`w-full rounded-lg border p-3 ${inputClass}`}
                                />

                            </label>

                        ) : (

                            <label className="space-y-1">

                                <span className="block text-sm font-medium">
                                    {t('reports.page.asOfDate')}
                                </span>

                                <input
                                    type="date"
                                    dir="ltr"
                                    value={asOf}
                                    onChange={event =>
                                        setAsOf(event.target.value)
                                    }
                                    className={`w-full rounded-lg border p-3 ${inputClass}`}
                                />

                            </label>

                        )}

                    </div>

                    <label className="flex items-center gap-2 text-sm">

                        <input
                            type="checkbox"
                            checked={includeEmpty}
                            onChange={event =>
                                setIncludeEmpty(event.target.checked)
                            }
                        />

                        {t('reports.page.includeEmpty')}

                    </label>

                    {validationError && (

                        <p
                            role="alert"
                            className="text-sm text-red-500"
                        >
                            {t(validationError)}
                        </p>

                    )}

                    <div className="flex flex-wrap gap-3">

                        <button
                            type="submit"
                            disabled={reportQuery.isFetching}
                            className="rounded-lg bg-blue-600 px-5 py-3 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-40"
                        >

                            {reportQuery.isFetching
                                ? t('reports.page.generating')
                                : t('reports.page.generate')}

                        </button>

                        <button
                            type="button"
                            className={buttonClass}
                            onClick={resetFilters}
                        >
                            {t('reports.page.reset')}
                        </button>

                    </div>

                </form>

            </section>

            {!request && (

                <div className={`rounded-2xl border p-8 text-center ${panel}`}>

                    <p className="opacity-70">
                        {t('reports.page.instruction')}
                    </p>

                </div>

            )}

            {request && reportQuery.isFetching && (

                <div
                    role="status"
                    className={`rounded-2xl border p-6 ${panel}`}
                >
                    {t('reports.page.loading')}
                </div>

            )}

            {request && reportQuery.isError &&
                !reportQuery.isFetching && (

                <div className={`space-y-3 rounded-2xl border p-6 ${panel}`}>

                    <p role="alert" className="text-red-500">

                        {reportErrorText(getApiErrorMessage(reportQuery.error))}

                    </p>

                    <button
                        type="button"
                        className={buttonClass}
                        onClick={() => {
                            void reportQuery.refetch();
                        }}
                    >
                        {t('reports.page.retry')}
                    </button>

                </div>

            )}

            {request &&
                reportQuery.data &&
                !reportQuery.isError &&
                !reportQuery.isFetching && (

                <section className={`rounded-2xl border p-6 ${panel}`}>

                    <div className="mb-5 flex flex-wrap gap-3">

                        <button
                            type="button"
                            className={buttonClass}
                            onClick={() => exportReport('print')}
                        >
                            {t('reports.page.print')}
                        </button>

                        <button
                            type="button"
                            className={buttonClass}
                            onClick={() => exportReport('csv')}
                        >
                            {t('reports.page.csv')}
                        </button>

                    </div>

                    {exportError && (

                        <p
                            role="alert"
                            className="mb-4 text-sm text-red-500"
                        >
                            {reportErrorText(exportError)}
                        </p>

                    )}

                    <ReportDocument report={reportQuery.data} />

                </section>

            )}

        </div>

    );
}

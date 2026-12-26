import { useLocalizedFormatting } from '../../../i18n/useLocalizedFormatting';

import { useState } from 'react';

import type {
    DashboardFinancialTrend,
    DashboardTrendDay,
} from '../../../types/dashboard';

import {
    formatDashboardMoney,
} from '../dashboardFormat';


interface Props {
    report: DashboardFinancialTrend;
    darkMode: boolean;
}


const series = [
    {
        key: 'total_revenue',
        label: 'dashboard.revenue',
        color: 'bg-emerald-500',
    },
    {
        key: 'total_expenses',
        label: 'dashboard.expenses',
        color: 'bg-amber-500',
    },
    {
        key: 'net_profit',
        label: 'dashboard.netProfit',
        color: 'bg-blue-500',
    },
] as const;


function toUnits(value: string): bigint {

    return BigInt(
        value.replace('.', ''),
    );
}


function absolute(value: bigint): bigint {

    return value < BigInt(0)
        ? -value
        : value;
}


function getScale(days: DashboardTrendDay[]): bigint {

    let maximum = BigInt(0);

    for (const day of days) {

        for (const item of series) {

            const value = absolute(
                toUnits(day[item.key]),
            );

            if (value > maximum) {

                maximum = value;
            }
        }
    }

    return maximum || BigInt(1);
}


function getHeight(
    value: bigint,
    scale: bigint,
): string {

    const percentage = Number(
        absolute(value) * BigInt(10000) / scale,
    ) / 100;

    return `${percentage}%`;
}


export default function FinancialTrendChart({
    report,
    darkMode,
}: Props) {

    const { t, date, shortDate, currencyName } = useLocalizedFormatting();

    const [currency, setCurrency] = useState('');

    const selected = (
        report.currencies.find(
            item => item.currency === currency,
        )
        ?? report.currencies[0]
    );

    if (!selected) {

        return (
            <p className="py-8 text-center opacity-70">
                {t('dashboard.noTrend')}
            </p>
        );
    }

    const scale = getScale(selected.days);

    const selectClass = darkMode
        ? 'border-slate-700 bg-slate-800'
        : 'border-slate-200 bg-white';

    return (

        <div className="space-y-5">

            <div className="flex flex-wrap items-center justify-between gap-4">

                <p className="text-sm opacity-70">
                    {t('dashboard.dateRange', { from: date(report.date_from), to: date(report.date_to) })}
                </p>

                <label className="flex items-center gap-2 text-sm">

                    {t('dashboard.currency')}

                    <select
                        aria-label={t('dashboard.trendCurrency')}
                        value={selected.currency}
                        onChange={event =>
                            setCurrency(event.target.value)
                        }
                        className={`rounded-lg border px-3 py-2 ${selectClass}`}
                    >

                        {report.currencies.map(item => (

                            <option
                                key={item.currency}
                                value={item.currency}
                            >
                                {item.currency} - {currencyName(item.currency, item.currency_name)}
                            </option>

                        ))}

                    </select>

                </label>

            </div>

            <div className="flex flex-wrap gap-4 text-sm">

                {series.map(item => (

                    <span
                        key={item.key}
                        className="flex items-center gap-2"
                    >

                        <span
                            className={`h-3 w-3 rounded-sm ${item.color}`}
                        />

                        {t(item.label)}

                    </span>

                ))}

            </div>

            <div
                aria-hidden="true"
                className="rounded-xl border border-slate-500/20 p-3"
            >

                <div className="flex gap-2">

                    {selected.days.map(day => (

                        <div
                            key={day.date}
                            className="min-w-0 flex-1"
                        >

                            <div className="flex h-28 items-end justify-center gap-1">

                                {series.map(item => {

                                    const value = toUnits(
                                        day[item.key],
                                    );

                                    return (

                                        <div
                                            key={item.key}
                                            title={`${t(item.label)}: ${formatDashboardMoney(day[item.key])} ${selected.currency}`}
                                            className={`w-2 rounded-t sm:w-4 ${item.color}`}
                                            style={{
                                                height: value > BigInt(0)
                                                    ? getHeight(value, scale)
                                                    : '0%',
                                            }}
                                        />

                                    );
                                })}

                            </div>

                            <div className="border-t border-slate-500/50" />

                            <div className="flex h-28 items-start justify-center gap-1">

                                {series.map(item => {

                                    const value = toUnits(
                                        day[item.key],
                                    );

                                    return (

                                        <div
                                            key={item.key}
                                            title={`${t(item.label)}: ${formatDashboardMoney(day[item.key])} ${selected.currency}`}
                                            className={`w-2 rounded-b sm:w-4 ${item.color}`}
                                            style={{
                                                height: value < BigInt(0)
                                                    ? getHeight(value, scale)
                                                    : '0%',
                                            }}
                                        />

                                    );
                                })}

                            </div>

                            <div className="mt-2 text-center text-xs opacity-70">
                                {shortDate(day.date)}
                            </div>

                        </div>

                    ))}

                </div>

            </div>

            <div className="overflow-x-auto">

                <table
                    aria-label={t('dashboard.trendTable')}
                    className="w-full text-start text-sm"
                >

                    <thead>

                        <tr className="border-b border-slate-500/20">

                            <th className="p-3">{t('dashboard.date')}</th>

                            {series.map(item => (

                                <th
                                    key={item.key}
                                    className="p-3 text-start"
                                >
                                    {t(item.label)}
                                </th>

                            ))}

                        </tr>

                    </thead>

                    <tbody>

                        {selected.days.map(day => (

                            <tr
                                key={day.date}
                                className="border-b border-slate-500/10"
                            >

                                <td className="whitespace-nowrap p-3">
                                    {date(day.date)}
                                </td>

                                {series.map(item => (

                                    <td
                                        key={item.key}
                                        dir="ltr" className="whitespace-nowrap p-3 text-start tabular-nums"
                                    >
                                        {formatDashboardMoney(day[item.key])}
                                    </td>

                                ))}

                            </tr>

                        ))}

                    </tbody>

                </table>

            </div>

        </div>

    );
}

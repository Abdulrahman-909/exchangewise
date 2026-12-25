import { useAppLanguage } from './index';

import {
    formatBusinessDate,
    formatBusinessDateShort,
    formatKabulDateTime,
    getDariCurrencyName,
    getDariStatusLabel,
} from '../lib/localization';


const englishDateTimeFormatter = new Intl.DateTimeFormat(
    'en-GB',
    {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hourCycle: 'h23',
        timeZone: 'Asia/Kabul',
    },
);


export function useLocalizedFormatting() {

    const {
        t,
        language,
        direction,
    } = useAppLanguage();


    function date(value: string): string {

        return language === 'fa'
            ? formatBusinessDate(value)
            : value;
    }


    function shortDate(value: string): string {

        if (language === 'fa') {

            return formatBusinessDateShort(value);
        }

        return /^\d{4}-\d{2}-\d{2}$/.test(value)
            ? value.slice(5)
            : value;
    }


    function dateTime(value: string): string {

        if (language === 'fa') {

            return formatKabulDateTime(value);
        }

        const parsed = new Date(value);

        return Number.isNaN(parsed.getTime())
            ? value
            : englishDateTimeFormatter.format(parsed);
    }


    function status(value: string): string {

        return t(`status.${value}`, {
            defaultValue: language === 'fa'
                ? getDariStatusLabel(value)
                : value,
        });
    }


    function currencyName(
        code: string,
        fallback: string,
    ): string {

        return language === 'fa'
            ? getDariCurrencyName(code, fallback)
            : fallback;
    }


    return {
        t,
        language,
        direction,
        date,
        shortDate,
        dateTime,
        status,
        currencyName,
    };
}

import type { ModuleId } from './permissions';

import type { UserRole } from '../types/auth';


export const moduleLabels: Record<ModuleId, string> = {

    dashboard: 'داشبورد',

    exchange: 'تبادله اسعار',

    remittances: 'حواله‌ها',

    treasury: 'خزانه',

    partners: 'صرافان همکار',

    customers: 'مشتریان',

    expenses: 'مصارف',

    journal: 'دفتر روزنامه',

    reports: 'گزارشات',

    users: 'کاربران',

    settings: 'تنظیمات',
};


export const roleLabels: Record<UserRole, string> = {

    owner: 'مدیر سیستم',

    manager: 'مدیر اجرایی',

    accountant: 'محاسب',

    cashier: 'صندوق‌دار',

    viewer: 'مشاهده‌کننده',
};


const statusLabels: Record<string, string> = {

    active: 'فعال',

    inactive: 'غیرفعال',

    open: 'باز',

    closed: 'بسته',

    pending: 'در انتظار',

    paid: 'پرداخت‌شده',

    cancelled: 'لغوشده',

    posted: 'ثبت‌شده',

    draft: 'پیش‌نویس',

    reversed: 'برگشت‌شده',

    balanced: 'متوازن',

    unbalanced: 'نامتوازن',

    buy: 'خرید',

    sell: 'فروش',

    incoming: 'وارده',

    outgoing: 'صادره',

    cash_in: 'دریافت نقدی',

    cash_out: 'پرداخت نقدی',

    transfer: 'انتقال',

    deposit: 'سپرده',

    withdrawal: 'برداشت',

    loan: 'قرضه',

    repayment: 'بازپرداخت',

    reversal: 'برگشت معامله',

    income: 'عواید',

    expense: 'مصرف',

    asset: 'دارایی',

    liability: 'بدهی',

    equity: 'سرمایه',

    revenue: 'عواید',

    debit: 'بدهکار',

    credit: 'بستانکار',
};


export function getModuleLabel(module: string): string {

    if (
        Object.prototype.hasOwnProperty.call(
            moduleLabels,
            module,
        )
    ) {

        return moduleLabels[module as ModuleId];
    }

    return moduleLabels.dashboard;
}


export function getDariStatusLabel(value: string): string {

    return Object.prototype.hasOwnProperty.call(
        statusLabels,
        value,
    )
        ? statusLabels[value]
        : value;
}


const dariLocale = 'fa-AF-u-ca-persian-nu-arabext';


const businessDateFormatter = new Intl.DateTimeFormat(
    dariLocale,
    {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        timeZone: 'UTC',
    },
);


const kabulDateFormatter = new Intl.DateTimeFormat(
    dariLocale,
    {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        weekday: 'long',
        timeZone: 'Asia/Kabul',
    },
);


const kabulDateTimeFormatter = new Intl.DateTimeFormat(
    dariLocale,
    {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hourCycle: 'h23',
        timeZone: 'Asia/Kabul',
    },
);


export function formatBusinessDate(value: string): string {

    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) {

        return value;
    }

    const parsed = new Date(
        `${value}T00:00:00.000Z`,
    );

    if (
        Number.isNaN(parsed.getTime())
        || parsed.toISOString().slice(0, 10) !== value
    ) {

        return value;
    }

    return businessDateFormatter.format(parsed);
}


export function formatKabulCalendarDate(
    value: Date = new Date(),
): string {

    if (Number.isNaN(value.getTime())) {

        return '-';
    }

    return kabulDateFormatter.format(value);
}


export function formatKabulDateTime(
    value: string,
): string {

    const parsed = new Date(value);

    if (Number.isNaN(parsed.getTime())) {

        return value;
    }

    return kabulDateTimeFormatter.format(parsed);
}


export function formatLedgerAmount(
    value: string,
): string {

    return value.replace(
        /^(-?)(\d+)(\.\d+)?$/,
        (
            _,
            sign: string,
            whole: string,
            fraction: string | undefined,
        ) => (
            sign
            + whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
            + (fraction ?? '')
        ),
    );
}

export function getDariCurrencyName(
    code: string,
    fallback: string,
): string {

    const names: Record<string, string> = {

        AFN: 'افغانی',

        USD: 'دالر امریکایی',

        EUR: 'یورو',

        PKR: 'روپیه پاکستانی',
    };

    return Object.prototype.hasOwnProperty.call(
        names,
        code,
    )
        ? names[code]
        : fallback;
}


export function formatBusinessDateShort(
    value: string,
): string {

    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) {

        return value;
    }

    const parsed = new Date(
        `${value}T00:00:00.000Z`,
    );

    if (
        Number.isNaN(parsed.getTime())
        || parsed.toISOString().slice(0, 10) !== value
    ) {

        return value;
    }

    return new Intl.DateTimeFormat(
        dariLocale,
        {
            month: 'short',
            day: 'numeric',
            timeZone: 'UTC',
        },
    ).format(parsed);
}

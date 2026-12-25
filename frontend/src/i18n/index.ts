import i18n from 'i18next';

import {
    initReactI18next,
    useTranslation,
} from 'react-i18next';

import { resources } from './resources';


export type AppLanguage = 'fa' | 'en';

export const LANGUAGE_STORAGE_KEY = 'exchangewise-language';


export function getSavedLanguage(): AppLanguage {

    try {

        const saved = localStorage.getItem(
            LANGUAGE_STORAGE_KEY,
        );

        return saved === 'en' ? 'en' : 'fa';

    } catch {

        return 'fa';
    }
}


export function getLanguageDirection(
    language: AppLanguage,
): 'rtl' | 'ltr' {

    return language === 'fa' ? 'rtl' : 'ltr';
}


function applyLanguage(language: string): void {

    const selected: AppLanguage =
        language === 'en' ? 'en' : 'fa';

    if (typeof document !== 'undefined') {

        document.documentElement.lang =
            selected === 'fa' ? 'fa-AF' : 'en';

        document.documentElement.dir =
            getLanguageDirection(selected);
    }

    try {

        localStorage.setItem(
            LANGUAGE_STORAGE_KEY,
            selected,
        );

    } catch {

        // Language switching remains available without storage.
    }
}


i18n.on('languageChanged', applyLanguage);


void i18n
    .use(initReactI18next)
    .init({

        resources,

        lng: getSavedLanguage(),

        fallbackLng: 'fa',

        supportedLngs: ['fa', 'en'],

        keySeparator: false,

        initAsync: false,

        interpolation: {
            escapeValue: false,
        },

        react: {
            useSuspense: false,
        },
    });


export function useAppLanguage() {

    const { t, i18n: instance } = useTranslation();

    const language: AppLanguage =
        instance.resolvedLanguage === 'en'
            ? 'en'
            : 'fa';

    return {
        t,
        language,
        direction: getLanguageDirection(language),
    };
}


export async function changeAppLanguage(
    language: AppLanguage,
): Promise<void> {

    if (language !== 'fa' && language !== 'en') {

        return;
    }

    await i18n.changeLanguage(language);
}


export default i18n;

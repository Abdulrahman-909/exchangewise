import { Globe } from 'lucide-react';

import {
    changeAppLanguage,
    useAppLanguage,
} from '../../i18n';

import type { AppLanguage } from '../../i18n';


interface LanguageSwitchProps {
    darkMode?: boolean;
}


export default function LanguageSwitch({
    darkMode = false,
}: LanguageSwitchProps) {

    const { language, t } = useAppLanguage();

    const languages: {
        code: AppLanguage;
        label: string;
        locale: string;
    }[] = [
        {
            code: 'fa',
            label: 'دری',
            locale: 'fa-AF',
        },
        {
            code: 'en',
            label: 'English',
            locale: 'en',
        },
    ];


    return (

        <div
            role="group"
            aria-label={t('common.language')}
            className={`
                inline-flex items-center gap-1
                rounded-lg border p-1
                ${
                    darkMode
                        ? 'border-slate-700 bg-slate-800'
                        : 'border-slate-200 bg-slate-50'
                }
            `}
            dir="ltr"
        >

            <Globe
                size={17}
                className="mx-1 text-slate-500"
                aria-hidden="true"
            />

            {languages.map((option) => (

                <button
                    key={option.code}
                    type="button"
                    lang={option.locale}
                    aria-pressed={language === option.code}
                    onClick={() => {

                        if (language !== option.code) {

                            void changeAppLanguage(
                                option.code,
                            );
                        }
                    }}
                    className={`
                        rounded-md px-3 py-1.5
                        text-xs font-semibold transition
                        ${
                            language === option.code
                                ? 'bg-teal-600 text-white'
                                : darkMode
                                    ? 'text-slate-300 hover:bg-slate-700'
                                    : 'text-slate-600 hover:bg-slate-200'
                        }
                    `}
                >
                    {option.label}
                </button>

            ))}

        </div>
    );
}

import { useAppLanguage } from '../../i18n';
import CommissionRuleManagement from './components/CommissionRuleManagement';
import RemittanceRegistrationForm from './components/RemittanceRegistrationForm';
import { ArrowLeftRight } from 'lucide-react';

import { useOutletContext } from 'react-router-dom';

import { useAuth } from '../../hooks/useAuth';

import {
    useRemittancePermissions,
} from '../../hooks/useRemittances';

import RemittanceHistory from './components/RemittanceHistory';


interface LayoutContext {
    darkMode: boolean;
    pageTitle: string;
}


export default function RemittancesPage() {

    const { t } = useAppLanguage();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { user } = useAuth();

    const { canView } =
        useRemittancePermissions();

    if (!user || !canView) {

        return (
            <p role="alert">
                {t('remittance.read.denied')}
            </p>
        );
    }

    return (
        <RemittancesContent
            key={user.id}
            darkMode={darkMode}
        />
    );
}


function RemittancesContent({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const { t, direction } = useAppLanguage();

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const mutedClass = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    return (
        <div className="space-y-6" dir={direction}>

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">

                        <ArrowLeftRight size={28} />

                    </div>

                    <div>

                        <h1 className="text-2xl font-bold">
                            {t('remittance.read.management')}
                        </h1>

                        <p className={`mt-2 ${mutedClass}`}>
                            {t('remittance.read.description')}
                        </p>

                    </div>

                </div>

            </section>

            <RemittanceRegistrationForm darkMode={darkMode} />

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <RemittanceHistory darkMode={darkMode} />

            </section>

            <CommissionRuleManagement darkMode={darkMode} />

        </div>
    );
}

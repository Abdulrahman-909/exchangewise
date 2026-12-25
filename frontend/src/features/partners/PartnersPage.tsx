import { useState } from 'react';
import { useExchangeLocalization } from '../../i18n/useExchangeLocalization';
import { useOutletContext } from 'react-router-dom';
import { UsersRound } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';

import {
    usePartner,
    usePartnerPermissions,
} from '../../hooks/usePartners';

import { getApiErrorMessage } from '../../lib/apiErrors';

import PartnerManagement from './components/PartnerManagement';
import PartnerAccountManagement from './components/PartnerAccountManagement';

interface LayoutContext {
    darkMode: boolean;
    pageTitle: string;
}

export default function PartnersPage() {

    const { t } = useExchangeLocalization();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { user } = useAuth();
    const { canView } = usePartnerPermissions();

    if (!canView || !user) {

        return (
            <p role="alert">
                {t('partner.management.denied')}
            </p>
        );
    }

    return (
        <PartnersContent
            key={user.id}
            darkMode={darkMode}
        />
    );
}

function PartnersContent({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const { t, direction, errorText } = useExchangeLocalization();

    const [selectedId, setSelectedId] = useState(0);

    const partner = usePartner(selectedId);

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const mutedClass = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    return (
        <div dir={direction} className="space-y-6">

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >
                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">
                        <UsersRound size={28} />
                    </div>

                    <div>
                        <h1 className="text-2xl font-bold">
                            {t('partner.management.title')}
                        </h1>

                        <p className={`mt-2 ${mutedClass}`}>
                            {t('partner.management.description')}
                        </p>
                    </div>

                </div>
            </section>

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >
                <PartnerManagement
                    darkMode={darkMode}
                    selectedId={selectedId}
                    onSelect={setSelectedId}
                />
            </section>

            {selectedId > 0 && (
                <section
                    className={`rounded-2xl border p-6 ${panelClass}`}
                >

                    {partner.isPending && (
                        <p>{t('partner.management.loadingSelected')}</p>
                    )}

                    {partner.isError && (
                        <p role="alert" className="text-red-500">
                            {errorText(getApiErrorMessage(partner.error))}
                        </p>
                    )}

                    {partner.data && (
                        <PartnerAccountManagement
                            key={partner.data.id}
                            partner={partner.data}
                            darkMode={darkMode}
                        />
                    )}

                </section>
            )}

            {!selectedId && (
                <section
                    className={`rounded-2xl border p-6 ${panelClass}`}
                >
                    <p className={mutedClass}>
                        {t('partner.management.selectPartner')}
                    </p>
                </section>
            )}

        </div>
    );
}

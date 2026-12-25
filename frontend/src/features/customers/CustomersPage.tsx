import { useState } from 'react';
import { useExchangeLocalization } from '../../i18n/useExchangeLocalization';
import { useOutletContext } from 'react-router-dom';
import { UsersRound } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';

import {
    useCustomer,
    useCustomerPermissions,
} from '../../hooks/useCustomers';

import { getApiErrorMessage } from '../../lib/apiErrors';

import CustomerManagement from './components/CustomerManagement';
import CustomerAccountManagement from './components/CustomerAccountManagement';

interface LayoutContext {
    darkMode: boolean;
    pageTitle: string;
}

export default function CustomersPage() {

    const { t } = useExchangeLocalization();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { user } = useAuth();
    const { canView } = useCustomerPermissions();

    if (!canView || !user) {

        return (
            <p role="alert">
                {t('customer.management.denied')}
            </p>
        );
    }

    return (
        <CustomersContent
            key={user.id}
            darkMode={darkMode}
        />
    );
}

function CustomersContent({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const { t, direction, errorText } = useExchangeLocalization();

    const [selectedId, setSelectedId] = useState(0);

    const customer = useCustomer(selectedId);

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
                            {t('customer.management.title')}
                        </h1>

                        <p className={`mt-2 ${mutedClass}`}>
                            {t('customer.management.description')}
                        </p>
                    </div>

                </div>
            </section>

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >
                <CustomerManagement
                    darkMode={darkMode}
                    selectedId={selectedId}
                    onSelect={setSelectedId}
                />
            </section>

            {selectedId > 0 && (
                <section
                    className={`rounded-2xl border p-6 ${panelClass}`}
                >

                    {customer.isPending && (
                        <p>{t('customer.management.loadingSelected')}</p>
                    )}

                    {customer.isError && (
                        <p role="alert" className="text-red-500">
                            {errorText(getApiErrorMessage(customer.error))}
                        </p>
                    )}

                    {customer.data && (
                        <CustomerAccountManagement
                            key={customer.data.id}
                            customer={customer.data}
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
                        {t('customer.management.selectCustomer')}
                    </p>
                </section>
            )}

        </div>
    );
}

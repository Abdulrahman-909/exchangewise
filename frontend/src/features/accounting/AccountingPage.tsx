import { useOutletContext } from 'react-router-dom';

import { BookOpen } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';

import {
    useAccountingPermissions,
} from '../../hooks/useAccounting';

import JournalHistory from './components/JournalHistory';


interface LayoutContext {

    darkMode: boolean;

    pageTitle: string;
}


export default function AccountingPage() {

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { user } = useAuth();

    const { canView } =
        useAccountingPermissions();

    if (!user || !canView) {

        return (

            <p role="alert">

                You do not have permission to view accounting.

            </p>

        );
    }

    return (

        <AccountingContent

            key={user.id}

            darkMode={darkMode}

        />

    );
}


function AccountingContent({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const panelClass = darkMode

        ? 'border-slate-700 bg-slate-900'

        : 'border-slate-200 bg-white';

    return (

        <div className="space-y-6">

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">

                        <BookOpen size={28} />

                    </div>

                    <div>

                        <h1 className="text-2xl font-bold">

                            Accounting Journal and Ledger

                        </h1>

                        <p className="mt-2 opacity-70">

                            Review accounting journals,
                            ledger accounts and financial movements.

                        </p>

                    </div>

                </div>

            </section>

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <JournalHistory darkMode={darkMode} />

            </section>

        </div>

    );
}

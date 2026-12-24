import GeneralLedger from './components/GeneralLedger';
import { useState } from 'react';
import { useOutletContext } from 'react-router-dom';

import { BookOpen } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';

import {
    useAccountingPermissions,
} from '../../hooks/useAccounting';

import JournalHistory from './components/JournalHistory';
import ChartOfAccounts from './components/ChartOfAccounts';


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

    const [tab, setTab] =
        useState<'journal' | 'accounts' | 'ledger'>('journal');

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

                <div className="space-y-6">

                    <div className="flex flex-wrap gap-3 border-b border-slate-500/30 pb-4">

                        {([
                            ['journal', 'General Journal'],
                            ['accounts', 'Chart of Accounts'],
                            ['ledger', 'General Ledger'],
                        ] as const).map(([value, label]) => (

                            <button
                                key={value}
                                type="button"
                                aria-pressed={tab === value}
                                className={`rounded-lg px-4 py-2 ${
                                    tab === value
                                        ? 'bg-blue-600 text-white'
                                        : 'border border-slate-500/40'
                                }`}
                                onClick={() => setTab(value)}
                            >

                                {label}

                            </button>

                        ))}

                    </div>

                    {tab === 'journal' ? (

                        <JournalHistory darkMode={darkMode} />

                    ) : tab === 'accounts' ? (

                        <ChartOfAccounts darkMode={darkMode} />

                    ) : (

                        <GeneralLedger darkMode={darkMode} />

                    )}

                </div>

            </section>

        </div>

    );
}

import ExpenseTransactionHistory from './components/ExpenseTransactionHistory';
import ExpenseFinancialForm from './components/ExpenseFinancialForm';
import { useOutletContext } from 'react-router-dom';
import { Wallet } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';
import { useExpensePermissions } from '../../hooks/useExpenses';

import ExpenseCategoryManagement from './components/ExpenseCategoryManagement';


interface LayoutContext {
    darkMode: boolean;
    pageTitle: string;
}


export default function ExpensesPage() {

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { user } = useAuth();

    const { canView } =
        useExpensePermissions();

    if (!user || !canView) {

        return (
            <p role="alert">
                You do not have permission to view expenses.
            </p>
        );
    }

    return (
        <ExpensesContent
            key={user.id}
            darkMode={darkMode}
        />
    );
}


function ExpensesContent({
    darkMode,
}: {
    darkMode: boolean;
}) {

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const mutedClass = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    return (
        <div className="space-y-6">

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <div className="flex items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">
                        <Wallet size={28} />
                    </div>

                    <div>

                        <h1 className="text-2xl font-bold">
                            Income and Expense Management
                        </h1>

                        <p className={`mt-2 ${mutedClass}`}>
                            Manage operating expenses,
                            other income and categorized
                            financial transactions.
                        </p>

                    </div>

                </div>

            </section>

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <ExpenseFinancialForm
                    darkMode={darkMode}
                />

            </section>

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <ExpenseTransactionHistory
                    darkMode={darkMode}
                />

            </section>

            <section
                className={`rounded-2xl border p-6 ${panelClass}`}
            >

                <ExpenseCategoryManagement
                    darkMode={darkMode}
                />

            </section>

        </div>
    );
}

import { useState } from 'react';

import type { FormEvent } from 'react';

import {
    Landmark,
    Plus,
    Pencil,
    Link2,
    X,
} from 'lucide-react';

import {
    useCashRegisters,
    useRegisterAccounts,
    useCreateCashRegister,
    useUpdateCashRegister,
    useCreateRegisterAccount,
    useTreasuryPermissions,
} from '../../../hooks/useTreasury';

import {
    useAllLedgerAccounts,
} from '../../../hooks/useAccounting';

import {
    getApiErrorMessage,
} from '../../../lib/apiErrors';

import type {
    CashRegister,
} from '../../../types/treasury';


interface Props {
    darkMode: boolean;
}


const emptyRegister = {
    code: '',
    name_en: '',
    name_fa: '',
    description: '',
};


export default function RegisterManagement({
    darkMode,
}: Props) {

    const { canManage } = useTreasuryPermissions();

    const registers = useCashRegisters({
        include_inactive: true,
    });

    const mappings = useRegisterAccounts({
        include_inactive: true,
    });

    const ledgerAccounts = useAllLedgerAccounts(
        {
            account_type: 'asset',
            is_active: true,
            is_postable: true,
        },
        canManage,
    );

    const createRegister = useCreateCashRegister();

    const updateRegister = useUpdateCashRegister();

    const createMapping = useCreateRegisterAccount();

    const [formOpen, setFormOpen] = useState(false);

    const [editingId, setEditingId] =
        useState<number | null>(null);

    const [registerForm, setRegisterForm] =
        useState(emptyRegister);

    const [registerId, setRegisterId] = useState('');

    const [currencyId, setCurrencyId] = useState('');

    const [accountId, setAccountId] = useState('');

    const [error, setError] = useState('');

    const [success, setSuccess] = useState('');

    const busy =
        createRegister.isPending ||
        updateRegister.isPending ||
        createMapping.isPending;

    const panelClass = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const mutedClass = darkMode
        ? 'text-slate-400'
        : 'text-slate-500';

    const inputClass = `w-full rounded-lg border px-3 py-2.5 text-sm outline-none focus:border-primary ${
        darkMode
            ? 'border-slate-700 bg-slate-800 text-white'
            : 'border-slate-300 bg-white text-slate-900'
    }`;

    const buttonClass =
        'inline-flex items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50';

    const registerList = registers.data ?? [];

    const mappingList = mappings.data ?? [];

    const activeRegisters = registerList.filter(
        register => register.is_active,
    );

    const assignedAccountIds = new Set(
        mappingList.map(mapping => mapping.account_id),
    );

    const assignedCurrencyIds = new Set(
        mappingList
            .filter(
                mapping =>
                    mapping.register_id === Number(registerId),
            )
            .map(mapping => mapping.currency_id),
    );

    const candidates = (ledgerAccounts.data ?? [])
        .filter(account =>
            account.account_type === 'asset' &&
            account.is_active &&
            account.is_postable &&
            account.parent_code === '1100' &&
            account.currency !== null &&
            !assignedAccountIds.has(account.id) &&
            !assignedCurrencyIds.has(account.currency)
        );

    const availableCurrencies = Array.from(
        new Map(
            candidates.map(account => [
                account.currency!,
                account.currency_code ?? '',
            ]),
        ),
    );

    const availableAccounts = candidates.filter(
        account =>
            account.currency === Number(currencyId),
    );

    const configurationReady =
        registers.isSuccess &&
        mappings.isSuccess &&
        ledgerAccounts.isSuccess &&
        !registers.isError &&
        !mappings.isError &&
        !ledgerAccounts.isError;


    function clearMessages() {
        setError('');
        setSuccess('');
    }


    function startCreate() {

        clearMessages();

        setEditingId(null);

        setRegisterForm({ ...emptyRegister });

        setFormOpen(true);
    }


    function startEdit(register: CashRegister) {

        clearMessages();

        setEditingId(register.id);

        setRegisterForm({
            code: register.code,
            name_en: register.name_en,
            name_fa: register.name_fa,
            description: register.description,
        });

        setFormOpen(true);
    }


    function cancelEdit() {

        setFormOpen(false);

        setEditingId(null);

        setRegisterForm({ ...emptyRegister });
    }


    async function submitRegister(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (!canManage || busy) {
            return;
        }

        clearMessages();

        const code =
            registerForm.code.trim().toUpperCase();

        const data = {
            name_en: registerForm.name_en.trim(),
            name_fa: registerForm.name_fa.trim(),
            description: registerForm.description.trim(),
        };

        if (
            !data.name_en ||
            !data.name_fa ||
            data.name_en.length > 150 ||
            data.name_fa.length > 150
        ) {

            setError(
                'Both register names are required and must not exceed 150 characters.'
            );

            return;
        }

        if (
            editingId === null &&
            !/^[A-Z0-9_-]{1,30}$/.test(code)
        ) {

            setError(
                'Register code must contain 1-30 letters, numbers, hyphens or underscores.'
            );

            return;
        }

        try {

            if (editingId === null) {

                const created =
                    await createRegister.mutateAsync({
                        code,
                        ...data,
                    });

                setRegisterId(String(created.id));
                setCurrencyId('');
                setAccountId('');

                setSuccess(
                    'Cash register created successfully.'
                );

            } else {

                await updateRegister.mutateAsync({
                    id: editingId,
                    data,
                });

                setSuccess(
                    'Cash register updated successfully.'
                );
            }

            cancelEdit();

        } catch (error) {

            setError(getApiErrorMessage(error));
        }
    }


    async function submitMapping(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (!canManage || busy || !configurationReady) {
            return;
        }

        clearMessages();

        const selectedRegister = activeRegisters.find(
            register =>
                register.id === Number(registerId),
        );

        const selectedAccount = availableAccounts.find(
            account =>
                account.id === Number(accountId),
        );

        if (
            !selectedRegister ||
            !selectedAccount ||
            selectedAccount.currency === null
        ) {

            setError(
                'Select a valid register, currency and ledger account.'
            );

            return;
        }

        try {

            await createMapping.mutateAsync({
                register_id: selectedRegister.id,
                currency_id: selectedAccount.currency,
                account_id: selectedAccount.id,
            });

            setCurrencyId('');
            setAccountId('');

            setSuccess(
                'Currency account configured successfully.'
            );

        } catch (error) {

            setError(getApiErrorMessage(error));
        }
    }


    if (!canManage) {
        return null;
    }


    return (

        <section
            className={`space-y-5 rounded-2xl border p-6 ${panelClass}`}
        >

            <div className="flex flex-wrap items-center justify-between gap-3">

                <div className="flex items-center gap-3">

                    <Landmark
                        size={24}
                        className="text-primary"
                    />

                    <div>

                        <h2 className="text-lg font-bold">
                            Register Configuration
                        </h2>

                        <p className={`mt-1 text-sm ${mutedClass}`}>
                            Manage registers and dedicated currency accounts.
                        </p>

                    </div>

                </div>

                <button
                    type="button"
                    onClick={startCreate}
                    disabled={busy}
                    className={buttonClass}
                >
                    <Plus size={17} />
                    New Register
                </button>

            </div>


            {error && (

                <div
                    role="alert"
                    className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-500"
                >
                    {error}
                </div>

            )}


            {success && (

                <div
                    role="status"
                    className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-sm text-emerald-600"
                >
                    {success}
                </div>

            )}


            {formOpen && (

                <form
                    onSubmit={submitRegister}
                    className={`space-y-4 rounded-xl border p-5 ${panelClass}`}
                >

                    <div className="flex items-center justify-between">

                        <h3 className="font-semibold">
                            {editingId === null
                                ? 'Create Cash Register'
                                : 'Edit Cash Register'}
                        </h3>

                        <button
                            type="button"
                            aria-label="Cancel editing"
                            onClick={cancelEdit}
                            disabled={busy}
                        >
                            <X size={20} />
                        </button>

                    </div>

                    <fieldset
                        disabled={busy}
                        className="grid gap-4 md:grid-cols-2"
                    >

                        <label className="space-y-1 text-sm">

                            <span>Register code</span>

                            <input
                                dir="ltr"
                                required
                                maxLength={30}
                                disabled={editingId !== null}
                                value={registerForm.code}
                                onChange={event =>
                                    setRegisterForm(previous => ({
                                        ...previous,
                                        code: event.target.value.toUpperCase(),
                                    }))
                                }
                                placeholder="MAIN-01"
                                className={inputClass}
                            />

                        </label>

                        <label className="space-y-1 text-sm">

                            <span>English name</span>

                            <input
                                dir="ltr"
                                required
                                maxLength={150}
                                value={registerForm.name_en}
                                onChange={event =>
                                    setRegisterForm(previous => ({
                                        ...previous,
                                        name_en: event.target.value,
                                    }))
                                }
                                placeholder="Main Cash Register"
                                className={inputClass}
                            />

                        </label>

                        <label className="space-y-1 text-sm">

                            <span>Dari name</span>

                            <input
                                dir="rtl"
                                required
                                maxLength={150}
                                value={registerForm.name_fa}
                                onChange={event =>
                                    setRegisterForm(previous => ({
                                        ...previous,
                                        name_fa: event.target.value,
                                    }))
                                }
                                placeholder="صندوق مرکزی"
                                className={inputClass}
                            />

                        </label>

                        <label className="space-y-1 text-sm md:col-span-2">

                            <span>Description</span>

                            <textarea
                                rows={3}
                                value={registerForm.description}
                                onChange={event =>
                                    setRegisterForm(previous => ({
                                        ...previous,
                                        description: event.target.value,
                                    }))
                                }
                                className={inputClass}
                            />

                        </label>

                    </fieldset>

                    <button
                        type="submit"
                        disabled={busy}
                        className={buttonClass}
                    >
                        {busy
                            ? 'Saving...'
                            : editingId === null
                                ? 'Create Register'
                                : 'Save Changes'}
                    </button>

                </form>

            )}


            {registers.isPending && (
                <p className={mutedClass}>
                    Loading registers...
                </p>
            )}


            {registers.isError && (
                <p role="alert" className="text-sm text-red-500">
                    Register information could not be loaded.
                </p>
            )}


            {registerList.length > 0 && (

                <div className="overflow-x-auto">

                    <table className="w-full whitespace-nowrap text-sm">

                        <thead className={mutedClass}>

                            <tr>
                                <th className="p-3 text-start">Code</th>
                                <th className="p-3 text-start">Register</th>
                                <th className="p-3 text-start">Status</th>
                                <th className="p-3 text-start">Currencies</th>
                                <th className="p-3 text-start">Actions</th>
                            </tr>

                        </thead>

                        <tbody>

                            {registerList.map(register => (

                                <tr
                                    key={register.id}
                                    className={`border-t ${
                                        darkMode
                                            ? 'border-slate-700'
                                            : 'border-slate-200'
                                    }`}
                                >

                                    <td className="p-3 font-medium">
                                        {register.code}
                                    </td>

                                    <td className="p-3">
                                        {register.name_en}
                                    </td>

                                    <td className="p-3">
                                        {register.is_active
                                            ? 'Active'
                                            : 'Inactive'}
                                    </td>

                                    <td className="p-3">

                                        {mappings.isSuccess
                                            ? mappingList
                                                .filter(item =>
                                                    item.register_id === register.id
                                                )
                                                .map(item =>
                                                    item.is_active
                                                        ? item.currency
                                                        : `${item.currency} (inactive)`
                                                )
                                                .join(', ') || '-'
                                            : 'Unavailable'}

                                    </td>

                                    <td className="p-3">

                                        <button
                                            type="button"
                                            disabled={busy}
                                            onClick={() => startEdit(register)}
                                            className="inline-flex items-center gap-2 text-primary"
                                        >
                                            <Pencil size={15} />
                                            Edit
                                        </button>

                                    </td>

                                </tr>

                            ))}

                        </tbody>

                    </table>

                </div>

            )}


            <form
                onSubmit={submitMapping}
                className={`space-y-4 rounded-xl border p-5 ${panelClass}`}
            >

                <div className="flex items-center gap-2">

                    <Link2
                        size={20}
                        className="text-primary"
                    />

                    <h3 className="font-semibold">
                        Configure Currency Account
                    </h3>

                </div>

                <p className={`text-sm ${mutedClass}`}>
                    Each register requires a dedicated ledger account
                    for each supported currency.
                </p>


                {!configurationReady && (

                    <p className={`text-sm ${mutedClass}`}>
                        {registers.isError ||
                         mappings.isError ||
                         ledgerAccounts.isError
                            ? 'Configuration data could not be loaded. Refresh before continuing.'
                            : 'Loading configuration data...'}
                    </p>

                )}


                <fieldset
                    disabled={busy || !configurationReady}
                    className="grid gap-4 md:grid-cols-3"
                >

                    <label className="space-y-1 text-sm">

                        <span>Cash register</span>

                        <select
                            required
                            value={registerId}
                            onChange={event => {

                                setRegisterId(event.target.value);
                                setCurrencyId('');
                                setAccountId('');

                            }}
                            className={inputClass}
                        >

                            <option value="">
                                Select register
                            </option>

                            {activeRegisters.map(register => (

                                <option
                                    key={register.id}
                                    value={register.id}
                                >
                                    {register.code} - {register.name_en}
                                </option>

                            ))}

                        </select>

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>Currency</span>

                        <select
                            required
                            disabled={!registerId}
                            value={currencyId}
                            onChange={event => {

                                setCurrencyId(event.target.value);
                                setAccountId('');

                            }}
                            className={inputClass}
                        >

                            <option value="">
                                Select currency
                            </option>

                            {availableCurrencies.map(([id, code]) => (

                                <option key={id} value={id}>
                                    {code}
                                </option>

                            ))}

                        </select>

                    </label>


                    <label className="space-y-1 text-sm">

                        <span>Ledger account</span>

                        <select
                            required
                            disabled={!currencyId}
                            value={accountId}
                            onChange={event =>
                                setAccountId(event.target.value)
                            }
                            className={inputClass}
                        >

                            <option value="">
                                Select account
                            </option>

                            {availableAccounts.map(account => (

                                <option
                                    key={account.id}
                                    value={account.id}
                                >
                                    {account.code} - {account.name_en}
                                </option>

                            ))}

                        </select>

                    </label>

                </fieldset>


                {configurationReady &&
                    registerId &&
                    availableCurrencies.length === 0 && (

                    <p className="text-sm text-amber-600">
                        No unused cash ledger accounts are available
                        for this register.
                    </p>

                )}


                <button
                    type="submit"
                    disabled={
                        busy ||
                        !configurationReady ||
                        !registerId ||
                        !currencyId ||
                        !accountId
                    }
                    className={buttonClass}
                >

                    <Link2 size={16} />

                    {createMapping.isPending
                        ? 'Configuring...'
                        : 'Configure Account'}

                </button>

            </form>

        </section>

    );
}

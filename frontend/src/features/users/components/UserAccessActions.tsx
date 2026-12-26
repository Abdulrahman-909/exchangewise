import { useAppLanguage } from '../../../i18n';

import { userDirectoryErrorKeys } from '../../../i18n/userDirectoryResources';

import { userFormErrorKeys } from '../../../i18n/userFormResources';

import { userAccessErrorKeys } from '../../../i18n/userAccessResources';

import {
    useRef,
    useState,
} from 'react';

import type { FormEvent } from 'react';

import { usersService } from '../../../services/users';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type { UserRole } from '../../../types/auth';

import type { ManagedUser } from '../../../types/users';

import {
    userRoles,
    roleLabel,
} from '../userRoles';


type Action = 'role' | 'status' | 'password';


interface UserAccessActionsProps {

    user: ManagedUser;

    actorId: number;

    darkMode: boolean;

    onChanged: (message: string) => void;

    onBusyChange: (busy: boolean) => void;
}


export default function UserAccessActions({
    user,
    actorId,
    darkMode,
    onChanged,
    onBusyChange,
}: UserAccessActionsProps) {

    const { t, direction } = useAppLanguage();

    const busy = useRef(false);

    const [action, setAction] =
        useState<Action | null>(null);

    const [nextRole, setNextRole] =
        useState<UserRole>(user.role);

    const [confirmed, setConfirmed] =
        useState(false);

    const [pending, setPending] =
        useState(false);

    const [error, setError] =
        useState('');

    const errorKey =
        userAccessErrorKeys[error]
        ?? userFormErrorKeys[error]
        ?? userDirectoryErrorKeys[error];

    const displayedError =
        typeof errorKey === 'string'
            ? t(errorKey)
            : error;

    const protectedAccount =
        user.is_protected || user.id === actorId;

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const buttonClass =
        'rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-40';


    function selectAction(value: Action | null) {

        if (busy.current) {
            return;
        }

        setAction(value);

        setConfirmed(false);

        setNextRole(user.role);

        setError('');
    }


    async function submit(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (
            busy.current
            || protectedAccount
            || !action
        ) {

            return;
        }

        setError('');

        if (!confirmed) {

            setError(
                'Confirm the requested operation first.',
            );

            return;
        }

        if (
            action === 'role'
            && (
                !userRoles.includes(nextRole)
                || nextRole === user.role
            )
        ) {

            setError('Select a different role.');

            return;
        }

        const form = event.currentTarget;

        const data = new FormData(form);

        const password = String(
            data.get('new_password') ?? '',
        );

        const confirmation = String(
            data.get('confirmation') ?? '',
        );

        if (action === 'password') {

            if (
                password.length < 8
                || password.length > 256
            ) {

                setError(
                    'Password must contain between 8 and 256 characters.',
                );

                return;
            }

            if (password !== confirmation) {

                setError('Passwords do not match.');

                return;
            }
        }

        busy.current = true;

        setPending(true);

        onBusyChange(true);

        data.delete('new_password');

        data.delete('confirmation');

        for (const field of ['new_password', 'confirmation']) {

            const input =
                form.querySelector<HTMLInputElement>(
                    `input[name="${field}"]`,
                );

            if (input) {
                input.value = '';
            }
        }

        try {

            let message: string;

            switch (action) {

                case 'role':

                    await usersService.changeRole(
                        user.id,
                        nextRole,
                    );

                    message =
                        `Role changed to ${roleLabel(nextRole)}. `
                        + 'The user must log in again.';

                    break;

                case 'status':

                    await usersService.setActive(
                        user.id,
                        !user.is_active,
                    );

                    message = user.is_active
                        ? 'Account deactivated successfully.'
                        : 'Account activated successfully.';

                    break;

                case 'password':

                    await usersService.resetPassword(
                        user.id,
                        {
                            new_password: password,
                        },
                    );

                    message =
                        'Password reset successfully. '
                        + 'The user must log in again.';

                    break;
            }

            setAction(null);

            setConfirmed(false);

            onChanged(message);

        } catch (requestError) {

            setError(
                getApiErrorMessage(requestError),
            );

        } finally {

            busy.current = false;

            setPending(false);

            onBusyChange(false);
        }
    }


    if (protectedAccount) {

        return null;
    }


    return (

        <section dir={direction} className="space-y-4 border-t border-slate-500/30 pt-5">

            <h3 className="text-lg font-bold">
                {t('users.access.title')}
            </h3>

            <div className="flex flex-wrap gap-3">

                <button
                    type="button"
                    disabled={pending}
                    onClick={() => selectAction('role')}
                    className={buttonClass}
                >
                    {t('users.access.changeRole')}
                </button>

                <button
                    type="button"
                    disabled={pending}
                    onClick={() => selectAction('status')}
                    className={`rounded-lg border px-4 py-2 disabled:opacity-40 ${
                        user.is_active
                            ? 'border-red-500/40 text-red-500'
                            : 'border-emerald-500/40 text-emerald-500'
                    }`}
                >

                    {user.is_active
                        ? t('users.access.deactivate')
                        : t('users.access.activate')}

                </button>

                <button
                    type="button"
                    disabled={pending}
                    onClick={() => selectAction('password')}
                    className={buttonClass}
                >
                    {t('users.access.resetPassword')}
                </button>

            </div>

            {action && (

                <form
                    key={action}
                    onSubmit={event => void submit(event)}
                    className="space-y-4 rounded-xl border border-slate-500/30 p-5"
                >

                    <h4 className="font-semibold">

                        {action === 'role'
                            ? t('users.access.changeRoleTitle')
                            : action === 'status'
                                ? user.is_active
                                    ? t('users.access.confirmDeactivation')
                                    : t('users.access.confirmActivation')
                                : t('users.access.resetPasswordTitle')}

                    </h4>

                    <p className="text-sm opacity-70">
                        {t('users.access.targetAccount', { username: user.username })}
                    </p>

                    <fieldset
                        disabled={pending}
                        className="space-y-4"
                    >

                        {action === 'role' && (

                            <>

                                <label className="block max-w-md space-y-2">

                                    <span>{t('users.access.newRole')}</span>

                                    <select
                                        value={nextRole}
                                        onChange={event => {
                                            setNextRole(
                                                event.target.value as UserRole,
                                            );
                                            setConfirmed(false);
                                        }}
                                        className={inputClass}
                                    >

                                        {userRoles.map(role => (

                                            <option
                                                key={role}
                                                value={role}
                                            >
                                                {t(`users.roles.${role}`, { defaultValue: roleLabel(role) })}
                                            </option>

                                        ))}

                                    </select>

                                </label>

                                {nextRole === 'owner' && (

                                    <p className="rounded-lg border border-amber-500/40 p-3 text-sm text-amber-500">
                                        {t('users.access.ownerWarning')}
                                    </p>

                                )}

                            </>

                        )}

                        {action === 'status' && (

                            <p className="rounded-lg border border-amber-500/40 p-3 text-sm text-amber-500">

                                {user.is_active
                                    ? t('users.access.deactivationWarning')
                                    : t('users.access.activationWarning')}

                            </p>

                        )}

                        {action === 'password' && (

                            <div className="grid gap-4 md:grid-cols-2">

                                <label className="space-y-2">

                                    <span>{t('users.access.newPassword')}</span>

                                    <input
                                        type="password"
                                        name="new_password"
                                        autoComplete="new-password"
                                        minLength={8}
                                        maxLength={256}
                                        required
                                        className={inputClass}
                                    />

                                </label>

                                <label className="space-y-2">

                                    <span>{t('users.access.confirmPassword')}</span>

                                    <input
                                        type="password"
                                        name="confirmation"
                                        autoComplete="new-password"
                                        minLength={8}
                                        maxLength={256}
                                        required
                                        className={inputClass}
                                    />

                                </label>

                            </div>

                        )}

                        <p className="text-sm opacity-70">

                            {t('users.access.sessionWarning')}

                        </p>

                        <label className="flex items-start gap-3 text-sm">

                            <input
                                type="checkbox"
                                checked={confirmed}
                                onChange={event =>
                                    setConfirmed(event.target.checked)
                                }
                                className="mt-1"
                            />

                            <span>
                                {t('users.access.confirmation', { username: user.username })}
                            </span>

                        </label>

                    </fieldset>

                    {error && (

                        <p
                            role="alert"
                            className="rounded-lg border border-red-500/40 p-3 text-sm text-red-500"
                        >
                            {displayedError}
                        </p>

                    )}

                    <div className="flex flex-wrap gap-3">

                        <button
                            type="submit"
                            disabled={
                                pending
                                || !confirmed
                                || (
                                    action === 'role'
                                    && nextRole === user.role
                                )
                            }
                            className={`rounded-lg px-5 py-3 font-medium text-white disabled:opacity-40 ${
                                action === 'status' && user.is_active
                                    ? 'bg-red-600'
                                    : 'bg-blue-600'
                            }`}
                        >

                            {pending
                                ? t('users.access.processing')
                                : t('users.access.confirmOperation')}

                        </button>

                        <button
                            type="button"
                            disabled={pending}
                            onClick={() => selectAction(null)}
                            className={buttonClass}
                        >
                            {t('users.form.cancel')}
                        </button>

                    </div>

                </form>

            )}

        </section>

    );
}

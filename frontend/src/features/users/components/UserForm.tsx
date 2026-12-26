import { useAppLanguage } from '../../../i18n';

import { userDirectoryErrorKeys } from '../../../i18n/userDirectoryResources';

import { userFormErrorKeys } from '../../../i18n/userFormResources';

import {
    useRef,
    useState,
} from 'react';

import type { FormEvent } from 'react';

import { usersService } from '../../../services/users';

import { getApiErrorMessage } from '../../../lib/apiErrors';

import type { UserRole } from '../../../types/auth';

import type {
    ManagedUser,
    UserProfileFields,
} from '../../../types/users';

import {
    userRoles,
    roleLabel,
} from '../userRoles';


interface UserFormProps {

    darkMode: boolean;

    user?: ManagedUser;

    onSaved: (user: ManagedUser) => void;

    onCancel: () => void;
}


export default function UserForm({
    darkMode,
    user,
    onSaved,
    onCancel,
}: UserFormProps) {

    const { t, direction } = useAppLanguage();

    const busy = useRef(false);

    const [pending, setPending] = useState(false);

    const [error, setError] = useState('');

    const errorKey =
        userFormErrorKeys[error]
        ?? userDirectoryErrorKeys[error];

    const displayedError =
        typeof errorKey === 'string'
            ? t(errorKey)
            : error;

    const editing = Boolean(user);

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;


    async function submit(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (busy.current || user?.is_protected) {
            return;
        }

        setError('');

        const form = event.currentTarget;

        const data = new FormData(form);

        const value = (field: string) =>
            String(data.get(field) ?? '');

        const profile: UserProfileFields = {

            first_name: value('first_name').trim(),

            last_name: value('last_name').trim(),

            email: value('email').trim(),

            phone_number: value('phone_number').trim(),
        };

        const username = value('username').trim();

        const role = value('role') as UserRole;

        const password = value('password');

        const confirmation = value('confirmation');

        if (!editing) {

            if (!username) {

                setError('Enter a username.');

                return;
            }

            if (!userRoles.includes(role)) {

                setError('Select a valid role.');

                return;
            }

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

        // Keep credentials out of React state and query caches.
        data.delete('password');
        data.delete('confirmation');

        for (const field of ['password', 'confirmation']) {

            const input =
                form.querySelector<HTMLInputElement>(
                    `input[name="${field}"]`,
                );

            if (input) {
                input.value = '';
            }
        }

        try {

            const savedUser = user

                ? await usersService.updateProfile(
                    user.id,
                    profile,
                )

                : await usersService.create({
                    ...profile,
                    username,
                    role,
                    password,
                });

            onSaved(savedUser);

        } catch (requestError) {

            setError(
                getApiErrorMessage(requestError),
            );

        } finally {

            busy.current = false;

            setPending(false);
        }
    }


    if (user?.is_protected) {

        return (
            <p role="alert">
                {t('users.form.protected')}
            </p>
        );
    }


    return (

        <form
            dir={direction}
            className="space-y-5"
            onSubmit={event => void submit(event)}
        >

            <h2 className="text-xl font-bold">

                {editing
                    ? t('users.form.editTitle')
                    : t('users.form.registerTitle')}

            </h2>

            {editing && user && (

                <p className="text-sm opacity-70">

                    {t('users.form.immutableUsername', { username: user.username })}

                </p>

            )}

            <fieldset
                disabled={pending}
                className="grid gap-4 md:grid-cols-2"
            >

                {!editing && (

                    <>

                        <label className="space-y-2">

                            <span>{t('users.directory.username')}</span>

                            <input
                                name="username"
                                autoComplete="off"
                                maxLength={150}
                                required
                                className={inputClass}
                            />

                        </label>

                        <label className="space-y-2">

                            <span>{t('users.directory.role')}</span>

                            <select
                                name="role"
                                defaultValue="viewer"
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

                    </>

                )}

                <label className="space-y-2">

                    <span>{t('users.form.firstName')}</span>

                    <input
                        name="first_name"
                        maxLength={150}
                        defaultValue={user?.first_name ?? ''}
                        className={inputClass}
                    />

                </label>

                <label className="space-y-2">

                    <span>{t('users.form.lastName')}</span>

                    <input
                        name="last_name"
                        maxLength={150}
                        defaultValue={user?.last_name ?? ''}
                        className={inputClass}
                    />

                </label>

                <label className="space-y-2">

                    <span>{t('users.directory.email')}</span>

                    <input
                        type="email"
                        name="email"
                        maxLength={254}
                        defaultValue={user?.email ?? ''}
                        className={inputClass}
                    />

                </label>

                <label className="space-y-2">

                    <span>{t('users.directory.phone')}</span>

                    <input
                        type="tel"
                        name="phone_number"
                        maxLength={30}
                        defaultValue={user?.phone_number ?? ''}
                        className={inputClass}
                    />

                </label>

                {!editing && (

                    <>

                        <label className="space-y-2">

                            <span>{t('users.form.initialPassword')}</span>

                            <input
                                type="password"
                                name="password"
                                autoComplete="new-password"
                                minLength={8}
                                maxLength={256}
                                required
                                className={inputClass}
                            />

                        </label>

                        <label className="space-y-2">

                            <span>{t('users.form.confirmPassword')}</span>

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

                    </>

                )}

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
                    disabled={pending}
                    className="rounded-lg bg-blue-600 px-5 py-3 font-medium text-white disabled:opacity-50"
                >

                    {pending
                        ? t('users.form.saving')
                        : editing
                            ? t('users.form.saveProfile')
                            : t('users.form.register')}

                </button>

                <button
                    type="button"
                    disabled={pending}
                    onClick={onCancel}
                    className="rounded-lg border border-slate-500/40 px-5 py-3 disabled:opacity-50"
                >
                    {t('users.form.cancel')}
                </button>

            </div>

        </form>

    );
}

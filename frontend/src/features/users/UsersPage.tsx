import { userAccessNoticeKeys } from '../../i18n/userAccessResources';

import { userDirectoryErrorKeys } from '../../i18n/userDirectoryResources';

import { useAppLanguage } from '../../i18n';

import type { AppLanguage } from '../../i18n';

import { formatKabulDateTime } from '../../lib/localization';

import { useState } from 'react';

import type { FormEvent } from 'react';

import { useOutletContext } from 'react-router-dom';

import { Users } from 'lucide-react';

import { useAuth } from '../../hooks/useAuth';

import {
    useManagedUsers,
    useManagedUser,
    useRefreshManagedUsers,
    useUserManagementPermissions,
} from '../../hooks/useUsers';

import { getApiErrorMessage } from '../../lib/apiErrors';

import type { UserRole } from '../../types/auth';

import type {
    ManagedUser,
    ManagedUserFilters,
} from '../../types/users';

import UserForm from './components/UserForm';
import UserAccessActions from './components/UserAccessActions';

import {
    userRoles,
    roleLabel,
} from './userRoles';


interface LayoutContext {

    darkMode: boolean;

    pageTitle: string;
}


function formatDate(
    value: string | null,
    language: AppLanguage,
    neverLabel: string,
): string {

    if (!value) {
        return neverLabel;
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return '-';
    }

    if (language === 'fa') {
        return formatKabulDateTime(value);
    }

    return new Intl.DateTimeFormat('en-GB', {

        dateStyle: 'medium',

        timeStyle: 'short',

        timeZone: 'Asia/Kabul',

    }).format(date);
}


export default function UsersPage() {

    const { t } = useAppLanguage();

    const { user } = useAuth();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { canManage } =
        useUserManagementPermissions();

    if (!user || !canManage) {

        return (

            <p role="alert">

                {t('users.directory.denied')}

            </p>

        );
    }

    return (

        <UsersContent
            key={user.id}
            actorId={user.id}
            darkMode={darkMode}
        />

    );
}


function UsersContent({
    actorId,
    darkMode,
}: {
    actorId: number;
    darkMode: boolean;
}) {

    const { t, direction } = useAppLanguage();

    const { refreshUser } = useAuth();

    const [search, setSearch] = useState('');

    const [role, setRole] =
        useState<UserRole | ''>('');

    const [active, setActive] =
        useState<'' | 'true' | 'false'>('');

    const [filters, setFilters] =
        useState<ManagedUserFilters>({
            page: 1,
            page_size: 25,
        });

    const [creating, setCreating] = useState(false);

    const [selectedId, setSelectedId] =
        useState<number | null>(null);

    const [editing, setEditing] = useState(false);

    const [accessPending, setAccessPending] = useState(false);

    const [notice, setNotice] = useState('');

    const listQuery = useManagedUsers(
        filters,
        !creating && selectedId === null,
    );

    const detailQuery = useManagedUser(selectedId);

    const refresh = useRefreshManagedUsers();

    const panel = darkMode
        ? 'border-slate-700 bg-slate-900'
        : 'border-slate-200 bg-white';

    const inputClass = `w-full rounded-lg border p-3 ${
        darkMode
            ? 'border-slate-700 bg-slate-800'
            : 'border-slate-300 bg-white'
    }`;

    const buttonClass =
        'rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-40';

    const page = filters.page ?? 1;

    function localizedError(error: unknown): string {

        const message = getApiErrorMessage(error);

        const key = userDirectoryErrorKeys[message];

        return typeof key === 'string'
            ? t(key)
            : message;
    }


    function applyFilters(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        setFilters({

            search: search.trim() || undefined,

            role: role || undefined,

            is_active: active || undefined,

            page: 1,

            page_size: 25,
        });
    }


    function resetFilters() {

        setSearch('');

        setRole('');

        setActive('');

        setFilters({
            page: 1,
            page_size: 25,
        });
    }


    function closeDetails() {

        setCreating(false);

        setSelectedId(null);

        setEditing(false);
    }


    function openDetails(userId: number) {

        setNotice('');

        setCreating(false);

        setEditing(false);

        setSelectedId(userId);
    }


    function savedUser(user: ManagedUser) {

        setNotice(
            creating
                ? 'users.directory.registered'
                : 'users.directory.updated',
        );

        setCreating(false);

        setEditing(false);

        setSelectedId(user.id);

        void refresh();

        if (user.id === actorId) {

            void refreshUser();
        }
    }


    return (

        <div className="space-y-6" dir={direction}>

            <section className={`rounded-2xl border p-6 ${panel}`}>

                <div className="flex flex-wrap items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">

                        <Users size={28} />

                    </div>

                    <div className="flex-1">

                        <h1 className="text-2xl font-bold">
                            {t('users.directory.title')}
                        </h1>

                        <p className="mt-1 text-sm opacity-70">
                            {t('users.directory.description')}
                        </p>

                    </div>

                    {!creating && selectedId === null && (

                        <button
                            type="button"
                            onClick={() => {
                                setNotice('');
                                setCreating(true);
                            }}
                            className="rounded-lg bg-blue-600 px-5 py-3 font-medium text-white"
                        >
                            {t('users.directory.newUser')}
                        </button>

                    )}

                </div>

            </section>

            {notice && (

                <p
                    role="status"
                    className="rounded-xl border border-emerald-500/40 p-4 text-emerald-500"
                >
                    {t(userAccessNoticeKeys[notice] ?? notice, { defaultValue: notice })}
                </p>

            )}

            {creating ? (

                <section className={`rounded-2xl border p-6 ${panel}`}>

                    <UserForm
                        darkMode={darkMode}
                        onSaved={savedUser}
                        onCancel={closeDetails}
                    />

                </section>

            ) : selectedId !== null ? (

                <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                    {!editing && (

                        <button
                            type="button"
                            onClick={closeDetails}
                            disabled={accessPending}
                            className={buttonClass}
                        >
                            {t('users.directory.back')}
                        </button>

                    )}

                    {detailQuery.isError ? (

                        <>

                            <p role="alert" className="text-red-500">

                                {localizedError(detailQuery.error)}

                            </p>

                            <button
                                type="button"
                                onClick={() => void detailQuery.refetch()}
                                className={buttonClass}
                            >
                                {t('users.directory.retry')}
                            </button>

                        </>

                    ) : detailQuery.isPending ? (

                        <p role="status">
                            {t('users.directory.loadingDetails')}
                        </p>

                    ) : detailQuery.data && (

                        <>

                            <UserDetails
                                user={detailQuery.data}
                                isCurrentUser={selectedId === actorId}
                            />

                            {!editing && (
                                <>
                                    <button
                                        type="button"
                                        disabled={accessPending || detailQuery.isFetching}
                                        onClick={() => void detailQuery.refetch()}
                                        className={buttonClass}
                                    >
                                        {t('users.directory.refreshDetails')}
                                    </button>

                                    <UserAccessActions
                                        key={`${detailQuery.data.id}-${detailQuery.data.updated_at}`}
                                        user={detailQuery.data}
                                        actorId={actorId}
                                        darkMode={darkMode}
                                        onBusyChange={setAccessPending}
                                        onChanged={message => {
                                            setNotice(message);
                                            void refresh();
                                        }}
                                    />
                                </>
                            )}

                            {editing ? (

                                <UserForm
                                    key={`${detailQuery.data.id}-${detailQuery.data.updated_at}`}
                                    user={detailQuery.data}
                                    darkMode={darkMode}
                                    onSaved={savedUser}
                                    onCancel={() => setEditing(false)}
                                />

                            ) : !detailQuery.data.is_protected && (

                                <button
                                    type="button"
                                    onClick={() => setEditing(true)}
                                    disabled={accessPending}
                                    className={buttonClass}
                                >
                                    {t('users.directory.edit')}
                                </button>

                            )}

                        </>

                    )}

                </section>

            ) : (

                <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                    <div className="flex items-center justify-between">

                        <h2 className="text-xl font-bold">
                            {t('users.directory.directory')}
                        </h2>

                        <button
                            type="button"
                            onClick={() => void listQuery.refetch()}
                            className={buttonClass}
                            disabled={listQuery.isFetching}
                        >
                            {t('users.directory.refresh')}
                        </button>

                    </div>

                    <form
                        onSubmit={applyFilters}
                        className="space-y-4"
                    >

                        <div className="grid gap-4 md:grid-cols-3">

                            <label className="space-y-2">

                                <span>{t('users.directory.search')}</span>

                                <input
                                    value={search}
                                    maxLength={150}
                                    onChange={event =>
                                        setSearch(event.target.value)
                                    }
                                    placeholder={t('users.directory.searchPlaceholder')}
                                    className={inputClass}
                                />

                            </label>

                            <label className="space-y-2">

                                <span>{t('users.directory.role')}</span>

                                <select
                                    value={role}
                                    onChange={event =>
                                        setRole(event.target.value as UserRole | '')
                                    }
                                    className={inputClass}
                                >

                                    <option value="">
                                        {t('users.directory.allRoles')}
                                    </option>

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

                            <label className="space-y-2">

                                <span>{t('users.directory.accountStatus')}</span>

                                <select
                                    value={active}
                                    onChange={event =>
                                        setActive(event.target.value as '' | 'true' | 'false')
                                    }
                                    className={inputClass}
                                >

                                    <option value="">
                                        {t('users.directory.allStatuses')}
                                    </option>

                                    <option value="true">
                                        {t('users.directory.active')}
                                    </option>

                                    <option value="false">
                                        {t('users.directory.inactive')}
                                    </option>

                                </select>

                            </label>

                        </div>

                        <div className="flex flex-wrap gap-3">

                            <button
                                type="submit"
                                className="rounded-lg bg-blue-600 px-4 py-2 text-white"
                            >
                                {t('users.directory.apply')}
                            </button>

                            <button
                                type="button"
                                onClick={resetFilters}
                                className={buttonClass}
                            >
                                {t('users.directory.reset')}
                            </button>

                        </div>

                    </form>

                    {listQuery.isError ? (

                        <>

                            <p role="alert" className="text-red-500">

                                {localizedError(listQuery.error)}

                            </p>

                            <button
                                type="button"
                                onClick={() => void listQuery.refetch()}
                                className={buttonClass}
                            >
                                {t('users.directory.retry')}
                            </button>

                        </>

                    ) : listQuery.isPending ? (

                        <p role="status">{t('users.directory.loading')}</p>

                    ) : listQuery.data && (

                        <>

                            <p className="text-sm opacity-70">

                                {t('users.directory.total', { count: listQuery.data.count })}

                            </p>

                            <div className="overflow-x-auto">

                                <table className="w-full text-start text-sm">

                                    <thead className="border-b border-slate-500/30">

                                        <tr>

                                            {[
                                                t('users.directory.username'),
                                                t('users.directory.fullName'),
                                                t('users.directory.role'),
                                                t('users.directory.contact'),
                                                t('users.directory.status'),
                                                t('users.directory.actions'),
                                            ].map(label => (

                                                <th
                                                    key={label}
                                                    className="whitespace-nowrap p-3"
                                                >
                                                    {label}
                                                </th>

                                            ))}

                                        </tr>

                                    </thead>

                                    <tbody>

                                        {listQuery.data.results.map(user => (

                                            <tr
                                                key={user.id}
                                                className="border-b border-slate-500/20"
                                            >

                                                <td className="p-3 font-semibold">

                                                    {user.username}

                                                    {user.id === actorId && (

                                                        <span className="ms-2 text-xs opacity-70">
                                                            {t('users.directory.you')}
                                                        </span>

                                                    )}

                                                </td>

                                                <td className="p-3">

                                                    {user.full_name || '-'}

                                                </td>

                                                <td className="p-3">

                                                    {t(`users.roles.${user.role}`, { defaultValue: roleLabel(user.role) })}

                                                </td>

                                                <td className="space-y-1 p-3">

                                                    <p>{user.email || '-'}</p>

                                                    <p>{user.phone_number || '-'}</p>

                                                </td>

                                                <td className="p-3">

                                                    <span
                                                        className={user.is_active
                                                            ? 'font-medium text-emerald-500'
                                                            : 'font-medium text-red-500'}
                                                    >
                                                        {user.is_active ? t('users.directory.active') : t('users.directory.inactive')}
                                                    </span>

                                                    {user.is_protected && (

                                                        <p className="text-xs opacity-70">
                                                            {t('users.directory.protected')}
                                                        </p>

                                                    )}

                                                </td>

                                                <td className="p-3">

                                                    <button
                                                        type="button"
                                                        onClick={() => openDetails(user.id)}
                                                        aria-label={t('users.directory.viewUser', { username: user.username })}
                                                        className={buttonClass}
                                                    >
                                                        {t('users.directory.view')}
                                                    </button>

                                                </td>

                                            </tr>

                                        ))}

                                        {!listQuery.data.results.length && (

                                            <tr>

                                                <td
                                                    colSpan={6}
                                                    className="p-6 text-center opacity-70"
                                                >
                                                    {t('users.directory.empty')}
                                                </td>

                                            </tr>

                                        )}

                                    </tbody>

                                </table>

                            </div>

                            <div className="flex items-center justify-between">

                                <button
                                    type="button"
                                    disabled={
                                        !listQuery.data.previous
                                        || listQuery.isFetching
                                    }
                                    onClick={() => setFilters(previous => ({
                                        ...previous,
                                        page: Math.max(1, page - 1),
                                    }))}
                                    className={buttonClass}
                                >
                                    {t('users.directory.previous')}
                                </button>

                                <span className="text-sm">
                                    {t('users.directory.page', { page })}
                                </span>

                                <button
                                    type="button"
                                    disabled={
                                        !listQuery.data.next
                                        || listQuery.isFetching
                                    }
                                    onClick={() => setFilters(previous => ({
                                        ...previous,
                                        page: page + 1,
                                    }))}
                                    className={buttonClass}
                                >
                                    {t('users.directory.next')}
                                </button>

                            </div>

                        </>

                    )}

                </section>

            )}

        </div>

    );
}


function UserDetails({
    user,
    isCurrentUser,
}: {
    user: ManagedUser;
    isCurrentUser: boolean;
}) {

    const { t, language } = useAppLanguage();

    const fields = [

        [t('users.directory.username'), user.username],

        [t('users.directory.fullName'), user.full_name || '-'],

        [t('users.directory.role'), t(`users.roles.${user.role}`, { defaultValue: roleLabel(user.role) })],

        [t('users.directory.email'), user.email || '-'],

        [t('users.directory.phone'), user.phone_number || '-'],

        [t('users.directory.status'), user.is_active ? t('users.directory.active') : t('users.directory.inactive')],

        [t('users.directory.lastLogin'), formatDate(user.last_login, language, t('users.directory.never'))],

        [t('users.directory.createdAt'), formatDate(user.created_at, language, t('users.directory.never'))],

        [t('users.directory.updatedAt'), formatDate(user.updated_at, language, t('users.directory.never'))],
    ];

    return (

        <div className="space-y-4">

            <h2 className="text-xl font-bold">

                {t('users.directory.details')}

                {isCurrentUser ? t('users.directory.yourAccount') : ''}

            </h2>

            {user.is_protected && (

                <p className="rounded-lg border border-amber-500/40 p-3 text-amber-500">

                    {t('users.directory.protectedWarning')}

                </p>

            )}

            <dl className="grid gap-3 md:grid-cols-3">

                {fields.map(([label, value]) => (

                    <div
                        key={label}
                        className="rounded-xl border border-slate-500/30 p-4"
                    >

                        <dt className="text-sm opacity-70">
                            {label}
                        </dt>

                        <dd className="mt-2 break-all font-semibold">
                            {value}
                        </dd>

                    </div>

                ))}

            </dl>

        </div>

    );
}

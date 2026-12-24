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


function formatDate(value: string | null): string {

    if (!value) {
        return 'Never';
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return '-';
    }

    return new Intl.DateTimeFormat('en-GB', {

        dateStyle: 'medium',

        timeStyle: 'short',

        timeZone: 'Asia/Kabul',

    }).format(date);
}


export default function UsersPage() {

    const { user } = useAuth();

    const { darkMode } =
        useOutletContext<LayoutContext>();

    const { canManage } =
        useUserManagementPermissions();

    if (!user || !canManage) {

        return (

            <p role="alert">

                You do not have permission to manage users.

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
                ? 'User registered successfully.'
                : 'User profile updated successfully.',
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

        <div className="space-y-6" dir="ltr">

            <section className={`rounded-2xl border p-6 ${panel}`}>

                <div className="flex flex-wrap items-center gap-4">

                    <div className="rounded-xl bg-primary/10 p-4 text-primary">

                        <Users size={28} />

                    </div>

                    <div className="flex-1">

                        <h1 className="text-2xl font-bold">
                            User Management
                        </h1>

                        <p className="mt-1 text-sm opacity-70">
                            Manage user accounts and access permissions.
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
                            + New User
                        </button>

                    )}

                </div>

            </section>

            {notice && (

                <p
                    role="status"
                    className="rounded-xl border border-emerald-500/40 p-4 text-emerald-500"
                >
                    {notice}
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
                            Back to users
                        </button>

                    )}

                    {detailQuery.isError ? (

                        <>

                            <p role="alert" className="text-red-500">

                                {getApiErrorMessage(detailQuery.error)}

                            </p>

                            <button
                                type="button"
                                onClick={() => void detailQuery.refetch()}
                                className={buttonClass}
                            >
                                Retry
                            </button>

                        </>

                    ) : detailQuery.isPending ? (

                        <p role="status">
                            Loading user details...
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
                                        Refresh details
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
                                    Edit profile
                                </button>

                            )}

                        </>

                    )}

                </section>

            ) : (

                <section className={`space-y-5 rounded-2xl border p-6 ${panel}`}>

                    <div className="flex items-center justify-between">

                        <h2 className="text-xl font-bold">
                            User directory
                        </h2>

                        <button
                            type="button"
                            onClick={() => void listQuery.refetch()}
                            className={buttonClass}
                            disabled={listQuery.isFetching}
                        >
                            Refresh
                        </button>

                    </div>

                    <form
                        onSubmit={applyFilters}
                        className="space-y-4"
                    >

                        <div className="grid gap-4 md:grid-cols-3">

                            <label className="space-y-2">

                                <span>Search users</span>

                                <input
                                    value={search}
                                    maxLength={150}
                                    onChange={event =>
                                        setSearch(event.target.value)
                                    }
                                    placeholder="Name, username, email or phone"
                                    className={inputClass}
                                />

                            </label>

                            <label className="space-y-2">

                                <span>Role</span>

                                <select
                                    value={role}
                                    onChange={event =>
                                        setRole(event.target.value as UserRole | '')
                                    }
                                    className={inputClass}
                                >

                                    <option value="">
                                        All roles
                                    </option>

                                    {userRoles.map(role => (

                                        <option
                                            key={role}
                                            value={role}
                                        >
                                            {roleLabel(role)}
                                        </option>

                                    ))}

                                </select>

                            </label>

                            <label className="space-y-2">

                                <span>Account status</span>

                                <select
                                    value={active}
                                    onChange={event =>
                                        setActive(event.target.value as '' | 'true' | 'false')
                                    }
                                    className={inputClass}
                                >

                                    <option value="">
                                        All statuses
                                    </option>

                                    <option value="true">
                                        Active
                                    </option>

                                    <option value="false">
                                        Inactive
                                    </option>

                                </select>

                            </label>

                        </div>

                        <div className="flex flex-wrap gap-3">

                            <button
                                type="submit"
                                className="rounded-lg bg-blue-600 px-4 py-2 text-white"
                            >
                                Apply Filters
                            </button>

                            <button
                                type="button"
                                onClick={resetFilters}
                                className={buttonClass}
                            >
                                Reset Filters
                            </button>

                        </div>

                    </form>

                    {listQuery.isError ? (

                        <>

                            <p role="alert" className="text-red-500">

                                {getApiErrorMessage(listQuery.error)}

                            </p>

                            <button
                                type="button"
                                onClick={() => void listQuery.refetch()}
                                className={buttonClass}
                            >
                                Retry
                            </button>

                        </>

                    ) : listQuery.isPending ? (

                        <p role="status">Loading users...</p>

                    ) : listQuery.data && (

                        <>

                            <p className="text-sm opacity-70">

                                Total matching users: {listQuery.data.count}

                            </p>

                            <div className="overflow-x-auto">

                                <table className="w-full text-left text-sm">

                                    <thead className="border-b border-slate-500/30">

                                        <tr>

                                            {[
                                                'Username',
                                                'Full name',
                                                'Role',
                                                'Contact',
                                                'Status',
                                                'Actions',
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

                                                        <span className="ml-2 text-xs opacity-70">
                                                            (You)
                                                        </span>

                                                    )}

                                                </td>

                                                <td className="p-3">

                                                    {user.full_name || '-'}

                                                </td>

                                                <td className="p-3">

                                                    {roleLabel(user.role)}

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
                                                        {user.is_active ? 'Active' : 'Inactive'}
                                                    </span>

                                                    {user.is_protected && (

                                                        <p className="text-xs opacity-70">
                                                            Protected
                                                        </p>

                                                    )}

                                                </td>

                                                <td className="p-3">

                                                    <button
                                                        type="button"
                                                        onClick={() => openDetails(user.id)}
                                                        aria-label={`View ${user.username}`}
                                                        className={buttonClass}
                                                    >
                                                        View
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
                                                    No users found.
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
                                    Previous
                                </button>

                                <span className="text-sm">
                                    Page {page}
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
                                    Next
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

    const fields = [

        ['Username', user.username],

        ['Full name', user.full_name || '-'],

        ['Role', roleLabel(user.role)],

        ['Email', user.email || '-'],

        ['Phone number', user.phone_number || '-'],

        ['Status', user.is_active ? 'Active' : 'Inactive'],

        ['Last login (Kabul)', formatDate(user.last_login)],

        ['Created at (Kabul)', formatDate(user.created_at)],

        ['Updated at (Kabul)', formatDate(user.updated_at)],
    ];

    return (

        <div className="space-y-4">

            <h2 className="text-xl font-bold">

                User details

                {isCurrentUser ? ' — Your account' : ''}

            </h2>

            {user.is_protected && (

                <p className="rounded-lg border border-amber-500/40 p-3 text-amber-500">

                    This Django administrative account is protected.
                    Manage it through the administrative interface.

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

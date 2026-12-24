import {
    useEffect,
    useRef,
    useState,
} from 'react';

import type { FormEvent } from 'react';

import axios from 'axios';

import {
    KeyRound,
    LoaderCircle,
    X,
} from 'lucide-react';

import { useAuth } from '../../../hooks/useAuth';

import { usersService } from '../../../services/users';

import { getApiErrorMessage } from '../../../lib/apiErrors';


interface ChangePasswordDialogProps {

    darkMode: boolean;

    onClose: () => void;
}


export default function ChangePasswordDialog({
    darkMode,
    onClose,
}: ChangePasswordDialogProps) {

    const { user, refreshUser } = useAuth();

    const dialogRef =
        useRef<HTMLDialogElement>(null);

    const busyRef = useRef(false);

    const [pending, setPending] =
        useState(false);

    const [error, setError] =
        useState('');

    const [requiresVerification, setRequiresVerification] =
        useState(false);


    useEffect(() => {

        const dialog = dialogRef.current;

        if (!dialog) return;

        dialog.showModal();

        return () => {

            if (dialog.open) {

                dialog.close();
            }
        };

    }, []);


    const inputClass = `
        w-full rounded-lg border px-3 py-2.5
        outline-none focus:ring-2 focus:ring-blue-500
        ${
            darkMode
                ? 'border-slate-600 bg-slate-800 text-white'
                : 'border-slate-300 bg-white text-slate-900'
        }
        disabled:opacity-50
    `;


    const verifySession = async () => {

        if (busyRef.current) return;

        busyRef.current = true;

        setPending(true);

        try {

            await refreshUser();

            onClose();

        } finally {

            busyRef.current = false;

            setPending(false);
        }
    };


    const handleSubmit = async (
        event: FormEvent<HTMLFormElement>,
    ) => {

        event.preventDefault();

        if (
            busyRef.current ||
            requiresVerification ||
            !user?.is_active
        ) {

            return;
        }

        setError('');

        const form = event.currentTarget;

        const values = new FormData(form);

        const currentPassword =
            String(values.get('current_password') ?? '');

        const newPassword =
            String(values.get('new_password') ?? '');

        const confirmation =
            String(values.get('confirm_password') ?? '');


        if (
            !currentPassword ||
            currentPassword.length > 4096
        ) {

            setError('Enter a valid current password.');

            return;
        }


        if (
            newPassword.length < 8 ||
            newPassword.length > 256
        ) {

            setError(
                'The new password must contain between 8 and 256 characters.',
            );

            return;
        }


        if (newPassword !== confirmation) {

            setError('The new passwords do not match.');

            return;
        }


        if (currentPassword === newPassword) {

            setError(
                'The new password must differ from the current password.',
            );

            return;
        }


        busyRef.current = true;

        form.reset();

        setPending(true);


        try {

            await usersService.changeOwnPassword({

                current_password: currentPassword,

                new_password: newPassword,
            });

        } catch (requestError) {

            const status = axios.isAxiosError(requestError)

                ? requestError.response?.status

                : undefined;


            if (
                status === undefined ||
                status === 401 ||
                status === 403 ||
                status >= 500
            ) {

                setRequiresVerification(true);
            }

            setError(
                getApiErrorMessage(requestError),
            );

            busyRef.current = false;

            setPending(false);

            return;
        }


        try {

            await refreshUser();

            onClose();

        } finally {

            busyRef.current = false;

            setPending(false);
        }
    };


    return (

        <dialog
            ref={dialogRef}
            dir="ltr"
            aria-labelledby="change-password-title"
            aria-modal="true"
            onCancel={(event) => {

                event.preventDefault();

                if (!busyRef.current) {

                    onClose();
                }
            }}
            className={`
                m-auto max-h-[90vh] w-[calc(100%-2rem)]
                max-w-md overflow-y-auto rounded-2xl
                border p-0 shadow-2xl backdrop:bg-black/60
                ${
                    darkMode
                        ? 'border-slate-700 bg-slate-900 text-white'
                        : 'border-slate-200 bg-white text-slate-900'
                }
            `}
        >

            <div className="space-y-5 p-6">

                <div className="flex items-center justify-between gap-3">

                    <div className="flex items-center gap-3">

                        <div className="rounded-xl bg-blue-500/10 p-3 text-blue-500">

                            <KeyRound size={24} />

                        </div>

                        <h2
                            id="change-password-title"
                            className="text-xl font-bold"
                        >

                            Change Password

                        </h2>

                    </div>

                    <button
                        type="button"
                        aria-label="Close password dialog"
                        disabled={pending}
                        onClick={onClose}
                        className="rounded-lg p-2 hover:bg-slate-500/10 disabled:opacity-50"
                    >

                        <X size={20} />

                    </button>

                </div>


                <div className="rounded-lg bg-blue-500/10 p-3 text-sm">

                    Changing your password will invalidate your
                    existing sessions. You will need to sign in
                    again using your new password.

                </div>


                <form
                    onSubmit={handleSubmit}
                    className="space-y-4"
                >

                    <div>

                        <label
                            htmlFor="own-current-password"
                            className="mb-2 block text-sm font-medium"
                        >

                            Current password

                        </label>

                        <input
                            id="own-current-password"
                            name="current_password"
                            type="password"
                            autoComplete="current-password"
                            required
                            maxLength={4096}
                            disabled={pending || requiresVerification}
                            className={inputClass}
                        />

                    </div>


                    <div>

                        <label
                            htmlFor="own-new-password"
                            className="mb-2 block text-sm font-medium"
                        >

                            New password

                        </label>

                        <input
                            id="own-new-password"
                            name="new_password"
                            type="password"
                            autoComplete="new-password"
                            required
                            minLength={8}
                            maxLength={256}
                            disabled={pending || requiresVerification}
                            className={inputClass}
                        />

                    </div>


                    <div>

                        <label
                            htmlFor="own-confirm-password"
                            className="mb-2 block text-sm font-medium"
                        >

                            Confirm new password

                        </label>

                        <input
                            id="own-confirm-password"
                            name="confirm_password"
                            type="password"
                            autoComplete="new-password"
                            required
                            maxLength={256}
                            disabled={pending || requiresVerification}
                            className={inputClass}
                        />

                    </div>


                    {error && (

                        <div
                            role="alert"
                            className="rounded-lg bg-red-500/10 p-3 text-sm text-red-500"
                        >

                            {error}

                        </div>

                    )}


                    {requiresVerification && (

                        <div className="space-y-3 rounded-lg bg-amber-500/10 p-3 text-sm">

                            <p>

                                Verify your session before attempting
                                another password change.

                            </p>

                            <button
                                type="button"
                                disabled={pending}
                                onClick={() => void verifySession()}
                                className="rounded-lg border border-amber-500 px-4 py-2 disabled:opacity-50"
                            >

                                Verify Session

                            </button>

                        </div>

                    )}


                    <div className="flex flex-wrap justify-end gap-3 border-t border-slate-500/20 pt-4">

                        <button
                            type="button"
                            disabled={pending}
                            onClick={onClose}
                            className="rounded-lg border border-slate-500/40 px-4 py-2 disabled:opacity-50"
                        >

                            Cancel

                        </button>

                        <button
                            type="submit"
                            disabled={
                                pending ||
                                requiresVerification ||
                                !user?.is_active
                            }
                            className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                        >

                            {pending && (

                                <LoaderCircle
                                    size={17}
                                    className="animate-spin"
                                />

                            )}

                            {pending
                                ? 'Please wait...'
                                : 'Change Password'}

                        </button>

                    </div>

                </form>

            </div>

        </dialog>

    );
}

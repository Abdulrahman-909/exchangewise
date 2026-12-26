import { changeAppLanguage } from '../i18n';

import {
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    act,
    fireEvent,
    render,
    screen,
} from '@testing-library/react';

import AccountingPage from '../features/accounting/AccountingPage';


const mocks = vi.hoisted(() => ({
    auth: vi.fn(),
    permissions: vi.fn(),
    outlet: vi.fn(),
}));


vi.mock('../hooks/useAuth', () => ({
    useAuth: mocks.auth,
}));


vi.mock('../hooks/useAccounting', () => ({
    useAccountingPermissions: mocks.permissions,
}));


vi.mock('react-router-dom', () => ({
    useOutletContext: mocks.outlet,
}));


vi.mock(
    '../features/accounting/components/JournalHistory',
    () => ({
        default: ({ darkMode }: { darkMode: boolean }) => (
            <div>
                Journal history panel - {darkMode ? 'dark' : 'light'}
            </div>
        ),
    }),
);


vi.mock(
    '../features/accounting/components/ChartOfAccounts',
    () => ({
        default: () => (
            <div>Chart of accounts panel</div>
        ),
    }),
);


vi.mock(
    '../features/accounting/components/GeneralLedger',
    () => ({
        default: () => (
            <div>General ledger panel</div>
        ),
    }),
);


describe('Accounting Page', () => {

    beforeEach(async () => {

        await changeAppLanguage('en');

        vi.clearAllMocks();

        mocks.auth.mockReturnValue({
            user: {
                id: 1,
                username: 'admin',
                is_active: true,
                role: 'owner',
            },
        });

        mocks.permissions.mockReturnValue({
            canView: true,
        });

        mocks.outlet.mockReturnValue({
            darkMode: false,
            pageTitle: 'Accounting',
        });
    });


    it('blocks access for unauthenticated users', () => {

        mocks.auth.mockReturnValue({
            user: null,
        });

        render(<AccountingPage />);

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to view accounting.',
        );

        expect(
            screen.queryByText('Journal history panel - light'),
        ).not.toBeInTheDocument();
    });


    it('blocks users without accounting permission', () => {

        mocks.permissions.mockReturnValue({
            canView: false,
        });

        render(<AccountingPage />);

        expect(
            screen.getByRole('alert'),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'General Ledger',
            }),
        ).not.toBeInTheDocument();
    });


    it('opens the General Journal by default', () => {

        render(<AccountingPage />);

        expect(
            screen.getByRole('heading', {
                name: 'Accounting Journal and Ledger',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Journal history panel - light',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'General Journal',
            }),
        ).toHaveAttribute(
            'aria-pressed',
            'true',
        );
    });


    it('switches between all three accounting sections', () => {

        render(<AccountingPage />);

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Chart of Accounts',
            }),
        );

        expect(
            screen.getByText(
                'Chart of accounts panel',
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByText(
                'Journal history panel - light',
            ),
        ).not.toBeInTheDocument();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'General Ledger',
            }),
        );

        expect(
            screen.getByText('General ledger panel'),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'General Ledger',
            }),
        ).toHaveAttribute(
            'aria-pressed',
            'true',
        );

        fireEvent.click(
            screen.getByRole('button', {
                name: 'General Journal',
            }),
        );

        expect(
            screen.getByText(
                'Journal history panel - light',
            ),
        ).toBeInTheDocument();
    });


    it('resets the selected section when the authenticated user changes', () => {

        const { rerender } = render(
            <AccountingPage />,
        );

        fireEvent.click(
            screen.getByRole('button', {
                name: 'General Ledger',
            }),
        );

        expect(
            screen.getByText('General ledger panel'),
        ).toBeInTheDocument();

        mocks.auth.mockReturnValue({
            user: {
                id: 2,
                username: 'accountant',
                is_active: true,
                role: 'accountant',
            },
        });

        rerender(<AccountingPage />);

        expect(
            screen.getByText(
                'Journal history panel - light',
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('General ledger panel'),
        ).not.toBeInTheDocument();
    });


    it('passes dark mode to the accounting interface', () => {

        mocks.outlet.mockReturnValue({
            darkMode: true,
            pageTitle: 'Accounting',
        });

        render(<AccountingPage />);

        expect(
            screen.getByText(
                'Journal history panel - dark',
            ),
        ).toBeInTheDocument();
    });


    it('preserves the selected accounting section during language switching', async () => {

        render(<AccountingPage />);

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Chart of Accounts',
            }),
        );

        expect(
            screen.getByText('Chart of accounts panel'),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('heading', {
                name: 'دفتر روزنامه و دفتر کل حسابداری',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'چارت حسابات',
            }),
        ).toHaveAttribute(
            'aria-pressed',
            'true',
        );

        expect(
            screen.getByText('Chart of accounts panel'),
        ).toBeInTheDocument();


        fireEvent.click(
            screen.getByRole('button', {
                name: 'دفتر کل',
            }),
        );

        expect(
            screen.getByText('General ledger panel'),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByRole('button', {
                name: 'General Ledger',
            }),
        ).toHaveAttribute(
            'aria-pressed',
            'true',
        );

        expect(
            screen.getByText('General ledger panel'),
        ).toBeInTheDocument();
    });



    it('translates accounting access restrictions without granting permission', async () => {

        mocks.permissions.mockReturnValue({
            canView: false,
        });

        render(<AccountingPage />);

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to view accounting.',
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'شما صلاحیت مشاهده معلومات حسابداری را ندارید.',
        );

        expect(
            screen.queryByRole('button', {
                name: 'دفتر روزنامه عمومی',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByText('Journal history panel - light'),
        ).not.toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'You do not have permission to view accounting.',
        );
    });



    it('preserves authenticated-user isolation and dark mode in Dari', async () => {

        mocks.outlet.mockReturnValue({
            darkMode: true,
            pageTitle: 'Accounting',
        });

        const { rerender } = render(
            <AccountingPage />,
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByText('Journal history panel - dark'),
        ).toBeInTheDocument();


        fireEvent.click(
            screen.getByRole('button', {
                name: 'دفتر کل',
            }),
        );


        expect(
            screen.getByText('General ledger panel'),
        ).toBeInTheDocument();


        mocks.auth.mockReturnValue({

            user: {

                id: 2,

                username: 'accountant',

                is_active: true,

                role: 'accountant',
            },
        });


        rerender(<AccountingPage />);


        expect(
            screen.getByRole('button', {
                name: 'دفتر روزنامه عمومی',
            }),
        ).toHaveAttribute(
            'aria-pressed',
            'true',
        );

        expect(
            screen.getByText('Journal history panel - dark'),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('General ledger panel'),
        ).not.toBeInTheDocument();
    });

});

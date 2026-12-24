import {
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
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

    beforeEach(() => {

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
});

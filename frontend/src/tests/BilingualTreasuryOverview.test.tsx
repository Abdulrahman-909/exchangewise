import {
    act,
    render,
    screen,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import {
    beforeEach,
    afterEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import { changeAppLanguage } from '../i18n';

import {
    formatBusinessDate,
} from '../lib/localization';

import TreasuryPage from '../features/treasury/TreasuryPage';


const mocks = vi.hoisted(() => ({
    useCashRegisters: vi.fn(),
    useCashSessions: vi.fn(),
    useTreasuryBalances: vi.fn(),
    useTreasuryPermissions: vi.fn(),

    refreshRegisters: vi.fn(),
    refreshSessions: vi.fn(),
    refreshBalances: vi.fn(),
}));


vi.mock('react-router-dom', () => ({
    useOutletContext: () => ({
        darkMode: false,
        pageTitle: 'Treasury',
    }),
}));


vi.mock('../hooks/useTreasury', () => ({
    useCashRegisters: mocks.useCashRegisters,
    useCashSessions: mocks.useCashSessions,
    useTreasuryBalances: mocks.useTreasuryBalances,
    useTreasuryPermissions: mocks.useTreasuryPermissions,
}));


vi.mock(
    '../features/treasury/components/RegisterManagement',
    () => ({ default: () => null }),
);

vi.mock(
    '../features/treasury/components/SessionManagement',
    () => ({ default: () => null }),
);

vi.mock(
    '../features/treasury/components/CashMovementManagement',
    () => ({ default: () => null }),
);

vi.mock(
    '../features/treasury/components/CashCountManagement',
    () => ({ default: () => null }),
);

vi.mock(
    '../features/treasury/components/TransactionHistory',
    () => ({ default: () => null }),
);


const registers = [{
    id: 1,
    code: 'MAIN-01',
    name_en: 'Main Register',
    name_fa: 'صندوق مرکزی',
    is_active: true,
}];


const sessions = [{
    id: 1,
    register_id: 1,
    status: 'open',
    business_date: '2026-12-25',
}];


const balances = [{
    register_id: 1,
    register_account_id: 1,
    currency: 'USD',
    balance: '1004.123456',
}];


async function switchLanguage(
    language: 'en' | 'fa',
) {

    await act(async () => {
        await changeAppLanguage(language);
    });
}


beforeEach(async () => {

    vi.resetAllMocks();

    await switchLanguage('en');

    mocks.useTreasuryPermissions.mockReturnValue({
        canView: true,
        canManage: true,
        canMoveCash: true,
        canOperate: true,
    });

    mocks.refreshRegisters.mockResolvedValue(undefined);
    mocks.refreshSessions.mockResolvedValue(undefined);
    mocks.refreshBalances.mockResolvedValue(undefined);

    mocks.useCashRegisters.mockReturnValue({
        data: registers,
        isSuccess: true,
        isPending: false,
        isFetching: false,
        isError: false,
        refetch: mocks.refreshRegisters,
    });

    mocks.useCashSessions.mockReturnValue({
        data: sessions,
        isSuccess: true,
        isPending: false,
        isFetching: false,
        isError: false,
        refetch: mocks.refreshSessions,
    });

    mocks.useTreasuryBalances.mockReturnValue({
        data: balances,
        isSuccess: true,
        isPending: false,
        isFetching: false,
        isError: false,
        refetch: mocks.refreshBalances,
    });
});


afterEach(async () => {

    await switchLanguage('fa');
});


describe('Bilingual Treasury overview', () => {

    it('translates register information and preserves precise ledger balances', async () => {

        const { container } = render(
            <TreasuryPage />,
        );

        expect(
            screen.getByRole('heading', {
                name: 'Treasury Management',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Main Register'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Open session'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Business date: 2026-12-25'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('1,004.123456'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'مدیریت خزانه',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByText('صندوق مرکزی'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('جلسه باز'),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                `تاریخ کاری: ${formatBusinessDate('2026-12-25')}`,
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText('موجودی دفتر حسابداری'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('1,004.123456'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('USD'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('MAIN-01'),
        ).toBeInTheDocument();

        expect(
            container.firstElementChild,
        ).toHaveAttribute('dir', 'rtl');

        await switchLanguage('en');

        expect(
            screen.getByText('Main Register'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('1,004.123456'),
        ).toBeInTheDocument();

        expect(
            container.firstElementChild,
        ).toHaveAttribute('dir', 'ltr');
    });


    it('refreshes all Treasury queries from the Dari interface', async () => {

        const user = userEvent.setup();

        render(<TreasuryPage />);

        await switchLanguage('fa');

        await user.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی',
            }),
        );

        expect(
            mocks.refreshRegisters,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.refreshSessions,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.refreshBalances,
        ).toHaveBeenCalledTimes(1);
    });


    it('preserves restricted Treasury access in both languages', async () => {

        mocks.useTreasuryPermissions.mockReturnValue({
            canView: false,
            canManage: false,
            canMoveCash: false,
            canOperate: false,
        });

        render(<TreasuryPage />);

        expect(
            screen.getByRole('heading', {
                name: 'Access denied',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('1,004.123456'),
        ).not.toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'دسترسی غیرمجاز',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('1,004.123456'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByText('MAIN-01'),
        ).not.toBeInTheDocument();
    });


    it('preserves outdated-data warnings during language switching', async () => {

        mocks.useTreasuryBalances.mockReturnValue({
            data: balances,
            isSuccess: false,
            isPending: false,
            isFetching: false,
            isError: true,
            refetch: mocks.refreshBalances,
        });

        render(<TreasuryPage />);

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Displayed information may be outdated.',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'معلومات نمایش‌داده‌شده ممکن است قدیمی باشد.',
        );

        await switchLanguage('en');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Refresh before relying on these balances.',
        );
    });
});

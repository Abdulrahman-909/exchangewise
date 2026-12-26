import {
    act,
    fireEvent,
    render,
    screen,
    within,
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

import SessionManagement from '../features/treasury/components/SessionManagement';


const mocks = vi.hoisted(() => ({
    useCashRegisters: vi.fn(),
    useRegisterAccounts: vi.fn(),
    useCashSessions: vi.fn(),
    useTreasuryPermissions: vi.fn(),
    openSession: vi.fn(),
}));


vi.mock('../hooks/useTreasury', () => ({
    useCashRegisters: mocks.useCashRegisters,

    useRegisterAccounts:
        mocks.useRegisterAccounts,

    useCashSessions:
        mocks.useCashSessions,

    useTreasuryPermissions:
        mocks.useTreasuryPermissions,

    useOpenCashSession: () => ({
        isPending: false,
        mutateAsync: mocks.openSession,
    }),
}));


const registers = [
    {
        id: 1,
        code: 'MAIN-01',
        name_en: 'Main Register',
        name_fa: 'صندوق مرکزی',
        is_active: true,
    },
    {
        id: 2,
        code: 'MAIN-02',
        name_en: 'Second Register',
        name_fa: 'صندوق دوم',
        is_active: true,
    },
    {
        id: 3,
        code: 'MAIN-03',
        name_en: 'Unconfigured Register',
        name_fa: 'صندوق تنظیم‌نشده',
        is_active: true,
    },
];


const accounts = [
    {
        id: 1,
        register_id: 1,
        is_active: true,
    },
    {
        id: 2,
        register_id: 2,
        is_active: true,
    },
];


const openSession = {
    id: 1,
    register_id: 1,
    register_code: 'MAIN-01',
    register_name: 'Main Register',
    business_date: '2026-12-20',
    status: 'open',
    opened_by: 'admin',
    opened_at: '2026-12-20T10:00:00Z',
    closed_by: null,
    has_discrepancy: false,
    notes: 'Original opening notes',
};


const closedSession = {
    ...openSession,
    id: 2,
    status: 'closed',
    business_date: '2026-12-19',
    closed_by: 'admin',
};


function successfulQuery<T>(data: T) {

    return {
        data,
        isSuccess: true,
        isError: false,
        isPending: false,
        isFetching: false,
        refetch: vi.fn(),
    };
}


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
        canOperate: true,
    });

    mocks.useCashRegisters.mockReturnValue(
        successfulQuery(registers),
    );

    mocks.useRegisterAccounts.mockReturnValue(
        successfulQuery(accounts),
    );

    mocks.useCashSessions.mockImplementation(
        (filters) => {

            if (filters?.status === 'open') {

                return successfulQuery([
                    openSession,
                ]);
            }

            return successfulQuery([
                openSession,
                closedSession,
            ]);
        },
    );

    mocks.openSession.mockResolvedValue({
        ...openSession,
        id: 3,
        register_id: 2,
        register_code: 'MAIN-02',
    });
});


afterEach(async () => {

    await switchLanguage('fa');
});


describe('Bilingual Treasury session management', () => {

    it('preserves session eligibility and submits the original opening request in Dari', async () => {

        const user = userEvent.setup();

        render(
            <SessionManagement darkMode={false} />,
        );

        const registerSelect =
            screen.getByLabelText('Cash register');

        expect(
            within(registerSelect).queryByRole(
                'option',
                { name: /MAIN-01/ },
            ),
        ).not.toBeInTheDocument();

        expect(
            within(registerSelect).queryByRole(
                'option',
                { name: /MAIN-03/ },
            ),
        ).not.toBeInTheDocument();

        await user.selectOptions(
            registerSelect,
            '2',
        );

        await user.type(
            screen.getByLabelText('Opening notes'),
            'Opening test notes',
        );

        await switchLanguage('fa');

        expect(
            screen.getByLabelText('صندوق نقدی'),
        ).toHaveValue('2');

        expect(
            screen.getByRole('option', {
                name: 'MAIN-02 - صندوق دوم',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('ملاحظات افتتاحیه'),
        ).toHaveValue('Opening test notes');

        await user.click(
            screen.getByRole('button', {
                name: 'باز کردن جلسه',
            }),
        );

        expect(
            await screen.findByText(
                'جلسه صندوق MAIN-02 باز شد. قبل از انجام گردش‌های نقدی، شمارش افتتاحیه پول نقد را ثبت کنید.',
            ),
        ).toBeInTheDocument();

        expect(
            mocks.openSession,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.openSession,
        ).toHaveBeenCalledWith({
            register_id: 2,
            notes: 'Opening test notes',
        });

        await switchLanguage('en');

        expect(
            screen.getByText(
                'Session opened for MAIN-02. Record opening cash counts before performing cash movements.',
            ),
        ).toBeInTheDocument();
    });


    it('preserves session history filters and localizes displayed dates', async () => {

        const user = userEvent.setup();

        render(
            <SessionManagement darkMode={false} />,
        );

        await user.selectOptions(
            screen.getByLabelText(
                'Filter by register',
            ),
            '1',
        );

        fireEvent.change(
            screen.getByLabelText('Business date'),
            {
                target: {
                    value: '2020-01-01',
                },
            },
        );

        expect(
            screen.getAllByText('2026-12-20').length,
        ).toBeGreaterThan(0);

        await switchLanguage('fa');

        expect(
            screen.getByLabelText('فیلتر صندوق'),
        ).toHaveValue('1');

        expect(
            screen.getByLabelText('تاریخ کاری (میلادی)'),
        ).toHaveValue('2020-01-01');

        expect(
            screen.getAllByText(
                formatBusinessDate('2026-12-20'),
            ).length,
        ).toBeGreaterThan(0);

        expect(
            screen.getByText('صندوق مرکزی'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('متوازن'),
        ).toBeInTheDocument();

        expect(
            mocks.useCashSessions,
        ).toHaveBeenLastCalledWith({
            register_id: 1,
            business_date: '2020-01-01',
        });

        await switchLanguage('en');

        expect(
            screen.getByLabelText('Business date'),
        ).toHaveValue('2020-01-01');

        expect(
            screen.getByText('Balanced'),
        ).toBeInTheDocument();
    });


    it('preserves future business date validation during language switching', async () => {

        render(
            <SessionManagement darkMode={false} />,
        );

        fireEvent.change(
            screen.getByLabelText('Business date'),
            {
                target: {
                    value: '9999-12-31',
                },
            },
        );

        expect(
            screen.getByText(
                'Business date cannot be in the future.',
            ),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'تاریخ کاری نمی‌تواند در آینده باشد.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('تاریخ کاری (میلادی)'),
        ).toHaveValue('');

        expect(
            mocks.useCashSessions,
        ).not.toHaveBeenCalledWith(
            expect.objectContaining({
                business_date: '9999-12-31',
            }),
        );
    });


    it('prevents session opening when configuration data fails to load', async () => {

        mocks.useRegisterAccounts.mockReturnValue({
            data: undefined,
            isSuccess: false,
            isError: true,
            isPending: false,
            isFetching: false,
            refetch: vi.fn(),
        });

        render(
            <SessionManagement darkMode={false} />,
        );

        expect(
            screen.getByRole('button', {
                name: 'Open Session',
            }),
        ).toBeDisabled();

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'برخی معلومات جلسات بارگیری نشد.',
        );

        expect(
            screen.getByRole('button', {
                name: 'باز کردن جلسه',
            }),
        ).toBeDisabled();

        expect(
            mocks.openSession,
        ).not.toHaveBeenCalled();
    });


    it('preserves read-only session permissions in both languages', async () => {

        mocks.useTreasuryPermissions.mockReturnValue({
            canView: true,
            canOperate: false,
        });

        render(
            <SessionManagement darkMode={false} />,
        );

        expect(
            screen.getByRole('heading', {
                name: 'Session History',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Open Session',
            }),
        ).not.toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'تاریخچه جلسات',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'باز کردن جلسه',
            }),
        ).not.toBeInTheDocument();

        expect(
            mocks.openSession,
        ).not.toHaveBeenCalled();
    });
});

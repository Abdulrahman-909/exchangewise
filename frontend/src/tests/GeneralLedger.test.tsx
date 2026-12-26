import { formatBusinessDate } from '../lib/localization';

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
    within,
} from '@testing-library/react';

import GeneralLedger from '../features/accounting/components/GeneralLedger';


const mocks = vi.hoisted(() => ({
    accounts: vi.fn(),
    statement: vi.fn(),
    refreshAccounts: vi.fn(),
    refreshStatement: vi.fn(),
}));


vi.mock('../hooks/useAccounting', () => ({
    useAllLedgerAccounts: mocks.accounts,
    useAccountStatement: mocks.statement,
}));


vi.mock(
    '../features/accounting/components/JournalDetailPanel',
    () => {

        function Detail({
            journalId,
            onClose,
        }: {
            journalId: number;
            onClose: () => void;
        }) {

            return (
                <div>
                    <p>Journal details {journalId}</p>

                    <button onClick={onClose}>
                        Close Journal
                    </button>
                </div>
            );
        }

        return {
            default: Detail,
            JournalDetailPanel: Detail,
        };
    },
);


const accounts = [
    {
        id: 9,
        code: '1100-PKR',
        name_en: 'Cash - PKR',
        currency: 3,
        is_postable: true,
        is_active: true,
    },
    {
        id: 8,
        code: '1100-EUR',
        name_en: 'Cash - EUR',
        currency: 2,
        is_postable: true,
        is_active: true,
    },
    {
        id: 10,
        code: '1100',
        name_en: 'Cash',
        currency: null,
        is_postable: false,
        is_active: true,
    },
    {
        id: 11,
        code: 'TEST-OLD',
        name_en: 'Historical account',
        currency: 3,
        is_postable: true,
        is_active: false,
    },
];


interface Filters {
    date_from?: string;
    date_to?: string;
    page?: number;
    page_size?: number;
}


const zero = '0.000000';


function makeLine(
    id: number,
    journalId: number,
    number: string,
    debit: string,
    credit: string,
    balance: string,
) {

    return {
        id,
        journal_id: journalId,
        journal_number: number,
        entry_date: '2026-12-23',
        line_number: 1,
        source_type: 'treasury',
        source_reference: `reference-${id}`,
        journal_status: 'posted',
        reversal_of_id: null,
        description: '',
        debit,
        credit,
        running_balance: balance,
    };
}


const movements = [
    makeLine(
        39,
        17,
        'JE-2026-000017',
        '1000.000000',
        zero,
        '1000.000000',
    ),
    makeLine(
        42,
        18,
        'JE-2026-000018',
        zero,
        '300.000000',
        '700.000000',
    ),
    makeLine(
        43,
        19,
        'JE-2026-000019',
        '300.000000',
        zero,
        '1000.000000',
    ),
    makeLine(
        46,
        20,
        'JE-2026-000020',
        zero,
        '1000.000000',
        zero,
    ),
];


function makeStatement(
    accountId: number,
    filters: Filters,
) {

    const historical = accountId === 8;

    const rows = historical
        ? []
        : movements;

    const page = filters.page ?? 1;
    const pageSize = filters.page_size ?? 25;

    const totalPages = Math.max(
        1,
        Math.ceil(rows.length / pageSize),
    );

    return {
        account_id: accountId,
        account_code: historical
            ? '1100-EUR'
            : '1100-PKR',
        account_name: historical
            ? 'Cash - EUR'
            : 'Cash - PKR',
        account_type: 'asset',
        currency: historical ? 'EUR' : 'PKR',
        normal_balance: 'debit',
        date_from: filters.date_from ?? null,
        date_to: filters.date_to ?? null,
        opening_debit: historical
            ? '550.000000'
            : zero,
        opening_credit: historical
            ? '350.000000'
            : zero,
        opening_balance: historical
            ? '200.000000'
            : zero,
        total_debit: historical
            ? zero
            : '1300.000000',
        total_credit: historical
            ? zero
            : '1300.000000',
        net_movement: zero,
        closing_balance: historical
            ? '200.000000'
            : zero,
        count: rows.length,
        page,
        page_size: pageSize,
        total_pages: totalPages,
        has_next: page < totalPages,
        has_previous: page > 1,
        results: rows.slice(
            (page - 1) * pageSize,
            page * pageSize,
        ),
    };
}


function selectAccount(id = 9) {

    fireEvent.change(
        screen.getByLabelText('Ledger account'),
        {
            target: {
                value: String(id),
            },
        },
    );
}


function applyFilters() {

    fireEvent.click(
        screen.getByRole('button', {
            name: 'Apply Filters',
        }),
    );
}


function renderLedger() {

    return render(
        <GeneralLedger darkMode={false} />,
    );
}


describe('General Ledger', () => {


    it('preserves ledger filters and account eligibility during language switching', async () => {

        renderLedger();

        selectAccount();


        fireEvent.change(
            screen.getByLabelText('From date'),
            {
                target: { value: '2026-12-01' },
            },
        );

        fireEvent.change(
            screen.getByLabelText('To date'),
            {
                target: { value: '2026-12-25' },
            },
        );

        fireEvent.change(
            screen.getByLabelText('Rows per page'),
            {
                target: { value: '10' },
            },
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('heading', {
                name: 'دفتر کل',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('حساب دفتر کل'),
        ).toHaveValue('9');

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-01');

        expect(
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-25');

        expect(
            screen.getByLabelText('تعداد ردیف در هر صفحه'),
        ).toHaveValue('10');


        const options = within(
            screen.getByLabelText('حساب دفتر کل'),
        );


        expect(
            options.queryByRole('option', {
                name: '1100 - Cash',
            }),
        ).not.toBeInTheDocument();

        expect(
            options.getByRole('option', {
                name: '1100-PKR - Cash - PKR',
            }),
        ).toBeInTheDocument();

        expect(
            options.getByRole('option', {
                name: /TEST-OLD.*غیرفعال/,
            }),
        ).toBeInTheDocument();


        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            0,
            expect.any(Object),
            false,
        );


        fireEvent.click(
            screen.getByRole('button', {
                name: 'تطبیق فیلترها',
            }),
        );


        const expected: Filters = {

            date_from: '2026-12-01',

            date_to: '2026-12-25',

            page: 1,

            page_size: 10,
        };


        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            9,
            expected,
            true,
        );


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            9,
            expected,
            true,
        );

        expect(
            screen.getByLabelText('Ledger account'),
        ).toHaveValue('9');
    });



    it('preserves full-period totals and running balances during bilingual pagination', async () => {

        renderLedger();

        selectAccount();


        fireEvent.change(
            screen.getByLabelText('Rows per page'),
            {
                target: { value: '2' },
            },
        );


        applyFilters();


        expect(
            screen.getByText('Page 1 of 2'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('1,300.000000'),
        ).toHaveLength(2);


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByText('بیلانس افتتاحیه'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('مجموع بدهکار دوره'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('مجموع بستانکار دوره'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('بیلانس اختتامیه'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('1,300.000000'),
        ).toHaveLength(2);


        const firstRow = screen.getByRole('row', {
            name: /JE-2026-000018/,
        });


        expect(
            within(firstRow).getByText('700.000000'),
        ).toBeInTheDocument();

        expect(
            within(firstRow).getByText('300.000000'),
        ).toBeInTheDocument();

        expect(
            within(firstRow).getByText('خزانه'),
        ).toBeInTheDocument();

        expect(
            within(firstRow).getByText('ثبت نهایی‌شده'),
        ).toBeInTheDocument();

        expect(
            within(firstRow).getByText(
                formatBusinessDate('2026-12-23'),
            ),
        ).toBeInTheDocument();


        fireEvent.click(
            screen.getByRole('button', {
                name: 'بعدی',
            }),
        );


        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('1,300.000000'),
        ).toHaveLength(2);

        expect(
            within(
                screen.getByRole('row', {
                    name: /JE-2026-000019/,
                }),
            ).getByText('1,000.000000'),
        ).toBeInTheDocument();

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            9,
            {
                date_from: undefined,
                date_to: undefined,
                page: 2,
                page_size: 2,
            },
            true,
        );


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByText('Page 2 of 2'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('1,300.000000'),
        ).toHaveLength(2);
    });



    it('translates ledger validation errors without requesting invalid statements', async () => {

        renderLedger();

        applyFilters();


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Select a ledger account.',
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'یک حساب دفتر کل را انتخاب کنید.',
        );


        fireEvent.change(
            screen.getByLabelText('حساب دفتر کل'),
            {
                target: { value: '9' },
            },
        );

        fireEvent.change(
            screen.getByLabelText('از تاریخ (میلادی)'),
            {
                target: { value: '2026-12-25' },
            },
        );

        fireEvent.change(
            screen.getByLabelText('تا تاریخ (میلادی)'),
            {
                target: { value: '2026-12-23' },
            },
        );

        fireEvent.click(
            screen.getByRole('button', {
                name: 'تطبیق فیلترها',
            }),
        );


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'تاریخ آغاز نمی‌تواند بعد از تاریخ پایان باشد.',
        );

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            0,
            expect.any(Object),
            false,
        );


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'From date cannot be after To date.',
        );

        expect(
            screen.getByLabelText('From date'),
        ).toHaveValue('2026-12-25');
    });



    it('preserves historical opening and closing balances in empty periods', async () => {

        renderLedger();

        selectAccount(8);


        fireEvent.change(
            screen.getByLabelText('From date'),
            {
                target: { value: '2026-12-24' },
            },
        );


        applyFilters();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getAllByText('200.000000'),
        ).toHaveLength(2);

        expect(
            screen.getByText(
                'هیچ گردش حسابی در این دوره یافت نشد.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'از '
                    + formatBusinessDate('2026-12-24')
                    + ' تا آخرین ثبت',
            ),
        ).toBeInTheDocument();

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            8,
            expect.objectContaining({
                date_from: '2026-12-24',
                page: 1,
            }),
            true,
        );


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getAllByText('200.000000'),
        ).toHaveLength(2);

        expect(
            screen.getByText(
                'No ledger movements found for this period.',
            ),
        ).toBeInTheDocument();
    });



    it('preserves selected journal identity and statement refresh during language switching', async () => {

        renderLedger();

        selectAccount();

        applyFilters();


        const row = screen.getByRole('row', {
            name: /JE-2026-000018/,
        });


        fireEvent.click(
            within(row).getByRole('button', {
                name: 'View Journal',
            }),
        );


        expect(
            screen.getByText('Journal details 18'),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByText('Journal details 18'),
        ).toBeInTheDocument();


        fireEvent.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی',
            }),
        );


        expect(
            mocks.refreshStatement,
        ).toHaveBeenCalledTimes(1);

        expect(
            screen.getByText('Journal details 18'),
        ).toBeInTheDocument();


        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            9,
            {
                date_from: undefined,
                date_to: undefined,
                page: 1,
                page_size: 25,
            },
            true,
        );


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByText('Journal details 18'),
        ).toBeInTheDocument();


        fireEvent.click(
            screen.getByRole('button', {
                name: 'Close Journal',
            }),
        );


        expect(
            screen.queryByText('Journal details 18'),
        ).not.toBeInTheDocument();
    });



    it('translates account-loading failures while preserving retry and eligibility safeguards', async () => {

        mocks.accounts.mockReturnValue({

            data: undefined,

            isPending: false,

            isFetching: false,

            isError: true,

            refetch: mocks.refreshAccounts,
        });


        renderLedger();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByText(
                'بارگذاری حسابات دفتر کل امکان‌پذیر نبود.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('حساب دفتر کل'),
        ).toBeDisabled();

        expect(
            screen.getByRole('button', {
                name: 'تطبیق فیلترها',
            }),
        ).toBeDisabled();


        fireEvent.click(
            screen.getByRole('button', {
                name: 'تلاش دوباره',
            }),
        );


        expect(
            mocks.refreshAccounts,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            0,
            expect.any(Object),
            false,
        );
    });



    it('preserves the selected statement when translated retrieval errors are retried', async () => {

        mocks.statement.mockReturnValue({

            data: undefined,

            isPending: false,

            isFetching: false,

            isError: true,

            refetch: mocks.refreshStatement,
        });


        renderLedger();

        selectAccount();

        applyFilters();


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Unable to load the account statement.',
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'بارگذاری صورت‌حساب امکان‌پذیر نبود.',
        );

        expect(
            screen.queryByRole('table'),
        ).not.toBeInTheDocument();


        fireEvent.click(
            screen.getByRole('button', {
                name: 'تلاش دوباره',
            }),
        );


        expect(
            mocks.refreshStatement,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            9,
            {
                date_from: undefined,
                date_to: undefined,
                page: 1,
                page_size: 25,
            },
            true,
        );


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Unable to load the account statement.',
        );
    });



    beforeEach(async () => {

        await changeAppLanguage('en');

        vi.clearAllMocks();

        mocks.accounts.mockReturnValue({
            data: accounts,
            isPending: false,
            isError: false,
            isFetching: false,
            refetch: mocks.refreshAccounts,
        });

        mocks.statement.mockImplementation(
            (
                accountId: number,
                filters: Filters,
                enabled: boolean,
            ) => ({
                data: enabled
                    ? makeStatement(accountId, filters)
                    : undefined,
                isPending: false,
                isFetching: false,
                isError: false,
                refetch: mocks.refreshStatement,
            }),
        );
    });


    it('does not request a statement before account selection', () => {

        renderLedger();

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            0,
            expect.any(Object),
            false,
        );

        expect(
            screen.getByText(
                /Select a ledger account and apply filters/,
            ),
        ).toBeInTheDocument();
    });


    it('requires an account before applying filters', () => {

        renderLedger();

        applyFilters();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Select a ledger account.',
        );
    });


    it('excludes non-posting group accounts', () => {

        renderLedger();

        const options = within(
            screen.getByLabelText('Ledger account'),
        );

        expect(
            options.queryByRole('option', {
                name: '1100 - Cash',
            }),
        ).not.toBeInTheDocument();

        expect(
            options.getByRole('option', {
                name: '1100-PKR - Cash - PKR',
            }),
        ).toBeInTheDocument();
    });


    it('includes inactive accounts for historical inspection', () => {

        renderLedger();

        expect(
            screen.getByRole('option', {
                name: /TEST-OLD.*Inactive/,
            }),
        ).toBeInTheDocument();
    });


    it('applies account selection only when filters are submitted', () => {

        renderLedger();

        selectAccount();

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            0,
            expect.any(Object),
            false,
        );

        applyFilters();

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            9,
            {
                date_from: undefined,
                date_to: undefined,
                page: 1,
                page_size: 25,
            },
            true,
        );
    });


    it('displays full-period debit and credit totals', () => {

        renderLedger();

        selectAccount();
        applyFilters();

        expect(
            screen.getAllByText('1,300.000000'),
        ).toHaveLength(2);

        expect(
            screen.getByText(
                'Total matching movements: 4',
            ),
        ).toBeInTheDocument();
    });


    it('preserves six decimal places in running balances', () => {

        renderLedger();

        selectAccount();
        applyFilters();

        const row = screen.getByRole('row', {
            name: /JE-2026-000018/,
        });

        expect(
            within(row).getByText('700.000000'),
        ).toBeInTheDocument();

        expect(
            within(row).getByText('300.000000'),
        ).toBeInTheDocument();
    });


    it('preserves totals and running balances across pages', () => {

        renderLedger();

        selectAccount();

        fireEvent.change(
            screen.getByLabelText('Rows per page'),
            {
                target: { value: '2' },
            },
        );

        applyFilters();

        expect(
            screen.getByText('Page 1 of 2'),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'Previous',
            }),
        ).toBeDisabled();

        expect(
            screen.queryByText('JE-2026-000019'),
        ).not.toBeInTheDocument();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Next',
            }),
        );

        expect(
            screen.getByText('Page 2 of 2'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('1,300.000000'),
        ).toHaveLength(2);

        expect(
            within(
                screen.getByRole('row', {
                    name: /JE-2026-000019/,
                }),
            ).getByText('1,000.000000'),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'Next',
            }),
        ).toBeDisabled();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Previous',
            }),
        );

        expect(
            screen.getByText('Page 1 of 2'),
        ).toBeInTheDocument();
    });


    it('rejects an inverted date range', () => {

        renderLedger();

        selectAccount();

        fireEvent.change(
            screen.getByLabelText('From date'),
            {
                target: {
                    value: '2026-12-24',
                },
            },
        );

        fireEvent.change(
            screen.getByLabelText('To date'),
            {
                target: {
                    value: '2026-12-23',
                },
            },
        );

        applyFilters();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'From date cannot be after To date.',
        );

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            0,
            expect.any(Object),
            false,
        );
    });


    it('displays historical opening and closing balances for an empty period', () => {

        renderLedger();

        selectAccount(8);

        fireEvent.change(
            screen.getByLabelText('From date'),
            {
                target: {
                    value: '2026-12-24',
                },
            },
        );

        applyFilters();

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            8,
            expect.objectContaining({
                date_from: '2026-12-24',
                page: 1,
            }),
            true,
        );

        expect(
            screen.getAllByText('200.000000'),
        ).toHaveLength(2);

        expect(
            screen.getByText(
                'No ledger movements found for this period.',
            ),
        ).toBeInTheDocument();
    });


    it('opens and closes the selected journal details', () => {

        renderLedger();

        selectAccount();
        applyFilters();

        const row = screen.getByRole('row', {
            name: /JE-2026-000018/,
        });

        fireEvent.click(
            within(row).getByRole('button', {
                name: 'View Journal',
            }),
        );

        expect(
            screen.getByText('Journal details 18'),
        ).toBeInTheDocument();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Close Journal',
            }),
        );

        expect(
            screen.queryByText('Journal details 18'),
        ).not.toBeInTheDocument();
    });


    it('refreshes the currently selected statement', () => {

        renderLedger();

        selectAccount();
        applyFilters();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Refresh',
            }),
        );

        expect(
            mocks.refreshStatement,
        ).toHaveBeenCalledTimes(1);
    });


    it('displays statement errors and supports retry', () => {

        mocks.statement.mockReturnValue({
            data: undefined,
            isPending: false,
            isFetching: false,
            isError: true,
            refetch: mocks.refreshStatement,
        });

        renderLedger();

        selectAccount();
        applyFilters();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Unable to load the account statement.',
        );

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Retry',
            }),
        );

        expect(
            mocks.refreshStatement,
        ).toHaveBeenCalledTimes(1);
    });


    it('handles account-loading failures without requesting a statement', () => {

        mocks.accounts.mockReturnValue({
            data: undefined,
            isPending: false,
            isFetching: false,
            isError: true,
            refetch: mocks.refreshAccounts,
        });

        renderLedger();

        expect(
            screen.getByText(
                'Unable to load ledger accounts.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'Apply Filters',
            }),
        ).toBeDisabled();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Retry',
            }),
        );

        expect(
            mocks.refreshAccounts,
        ).toHaveBeenCalledTimes(1);
    });


    it('clears the selected statement when filters are reset', () => {

        renderLedger();

        selectAccount();
        applyFilters();

        fireEvent.click(
            screen.getByRole('button', {
                name: 'Reset Filters',
            }),
        );

        expect(
            screen.getByLabelText('Ledger account'),
        ).toHaveValue('');

        expect(
            screen.queryByText('JE-2026-000017'),
        ).not.toBeInTheDocument();

        expect(
            mocks.statement,
        ).toHaveBeenLastCalledWith(
            0,
            expect.any(Object),
            false,
        );
    });
});

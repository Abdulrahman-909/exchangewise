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

import JournalHistory from '../features/accounting/components/JournalHistory';
import JournalDetailPanel from '../features/accounting/components/JournalDetailPanel';
import ChartOfAccounts from '../features/accounting/components/ChartOfAccounts';

import type {
    AccountFilters,
    JournalFilters,
    JournalEntry,
    JournalEntryDetail,
    JournalEntryLine,
    LedgerAccount,
    AccountBalance,
} from '../types/accounting';


const mocks = vi.hoisted(() => ({
    journals: vi.fn(),
    journal: vi.fn(),
    accounts: vi.fn(),
    allAccounts: vi.fn(),
    account: vi.fn(),
    balance: vi.fn(),
    currencies: vi.fn(),
    refresh: vi.fn(),
}));


vi.mock('../hooks/useAccounting', () => ({
    useJournalEntries: mocks.journals,
    useJournalEntry: mocks.journal,
    useLedgerAccounts: mocks.accounts,
    useAllLedgerAccounts: mocks.allAccounts,
    useLedgerAccount: mocks.account,
    useLedgerAccountBalance: mocks.balance,
}));


vi.mock('../hooks/useCurrencies', () => ({
    useCurrencies: mocks.currencies,
}));


const timestamp = '2026-12-23T12:00:00Z';
const zero = '0.000000';


const cash: LedgerAccount = {
    id: 8,
    code: '1100-EUR',
    name_en: 'Cash - EUR',
    name_fa: 'خزانه - یورو',
    account_type: 'asset',
    currency: 2,
    currency_code: 'EUR',
    parent: 5,
    parent_code: '1100',
    normal_balance: 'debit',
    is_postable: true,
    is_system: true,
    is_active: true,
    description: '',
    created_at: timestamp,
    updated_at: timestamp,
};


const group: LedgerAccount = {
    ...cash,
    id: 5,
    code: '1100',
    name_en: 'Cash',
    name_fa: 'خزانه',
    currency: null,
    currency_code: null,
    parent: null,
    parent_code: null,
    is_postable: false,
};


const journal: JournalEntry = {
    id: 17,
    entry_number: 'JE-2026-000017',
    entry_date: '2026-12-23',
    description: 'Service income',
    source_type: 'treasury',
    source_reference: 'test-reference',
    status: 'posted',
    created_by: 1,
    created_by_username: 'admin',
    posted_by: 1,
    posted_by_username: 'admin',
    posted_at: timestamp,
    reversal_of: null,
    created_at: timestamp,
    updated_at: timestamp,
};


function makeLine(
    id: number,
    currency: string | null,
    debit: string,
    credit: string,
): JournalEntryLine {

    return {
        id,
        line_number: id,
        account: id,
        account_code: `ACCOUNT-${id}`,
        account_name: `Account ${id}`,
        currency_code: currency,
        debit,
        credit,
        description: '',
        created_at: timestamp,
    };
}


const balancedLines = [
    makeLine(1, 'AFN', '0.100000', zero),
    makeLine(2, 'AFN', '0.200000', zero),
    makeLine(3, 'AFN', zero, '0.300000'),
    makeLine(4, 'USD', '100.000001', zero),
    makeLine(5, 'USD', zero, '100.000001'),
];


const detail: JournalEntryDetail = {
    ...journal,
    lines: balancedLines,
};


function query<T>(data: T) {

    return {
        data,
        isPending: false,
        isFetching: false,
        isError: false,
        error: null,
        refetch: mocks.refresh,
    };
}


function changeField(label: string, value: string) {

    fireEvent.change(
        screen.getByLabelText(label),
        {
            target: { value },
        },
    );
}


function clickButton(name: string) {

    fireEvent.click(
        screen.getByRole('button', { name }),
    );
}


function renderDetail() {

    const onClose = vi.fn();
    const onSelectJournal = vi.fn();

    render(
        <JournalDetailPanel
            journalId={17}
            onClose={onClose}
            onSelectJournal={onSelectJournal}
        />,
    );

    return {
        onClose,
        onSelectJournal,
    };
}


function openAccount(code: string) {

    const table = screen.getByRole('table');

    const row = within(table)
        .getAllByRole('row')
        .find(
            item =>
                item.querySelector('td')?.textContent?.trim() === code,
        );

    if (!row) {

        throw new Error(`Account row not found: ${code}`);
    }

    fireEvent.click(
        within(row).getByRole('button', {
            name: 'View',
        }),
    );
}


beforeEach(async () => {

    await changeAppLanguage('en');

    vi.clearAllMocks();

    mocks.refresh.mockResolvedValue(undefined);

    mocks.journal.mockReturnValue(
        query(detail),
    );

    mocks.journals.mockImplementation(
        (filters: JournalFilters) => {

            const page = filters.page ?? 1;

            return query({
                count: 2,
                next: page === 1 ? 'page=2' : null,
                previous: page === 2 ? 'page=1' : null,
                results: [
                    page === 1
                        ? journal
                        : {
                            ...journal,
                            id: 16,
                            entry_number: 'JE-2026-000016',
                        },
                ],
            });
        },
    );

    mocks.allAccounts.mockReturnValue(
        query([cash]),
    );

    mocks.accounts.mockImplementation(
        (filters: AccountFilters) => {

            const page = filters.page ?? 1;

            return query({
                count: 2,
                next: page === 1 ? 'page=2' : null,
                previous: page === 2 ? 'page=1' : null,
                results: [cash, group],
            });
        },
    );

    mocks.account.mockImplementation(
        (id: number) =>
            query(
                id === group.id ? group : cash,
            ),
    );

    mocks.balance.mockImplementation(
        (id: number, asOf?: string) => {

            if (!id) {
                return query(undefined);
            }

            const balance: AccountBalance = {
                account_id: id,
                account_code: cash.code,
                account_name: cash.name_en,
                account_type: 'asset',
                currency: 'EUR',
                normal_balance: 'debit',
                total_debit: asOf
                    ? zero
                    : '550.000000',
                total_credit: asOf
                    ? zero
                    : '350.000000',
                balance: asOf
                    ? zero
                    : '200.000000',
                as_of: asOf ?? null,
            };

            return query(balance);
        },
    );

    mocks.currencies.mockReturnValue(
        query({
            count: 1,
            next: null,
            previous: null,
            results: [
                {
                    id: 2,
                    code: 'EUR',
                },
            ],
        }),
    );
});


describe('Journal Details', () => {


    it('preserves exact currency totals during language switching', async () => {

        renderDetail();

        expect(
            screen.getAllByText('Balanced'),
        ).toHaveLength(2);


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('heading', {
                name: 'مجموع مبالغ به تفکیک اسعار',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('متوازن'),
        ).toHaveLength(2);

        expect(
            screen.getAllByText('0.300000'),
        ).toHaveLength(3);

        expect(
            screen.getAllByText('100.000001'),
        ).toHaveLength(4);

        expect(
            screen.getByText('JE-2026-000017'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Service income'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('test-reference'),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                formatBusinessDate(journal.entry_date),
            ),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getAllByText('Balanced'),
        ).toHaveLength(2);

        expect(
            screen.getAllByText('100.000001'),
        ).toHaveLength(4);
    });



    it('preserves independent currency imbalance warnings in both languages', async () => {

        mocks.journal.mockReturnValue(
            query({

                ...detail,

                lines: [

                    makeLine(
                        1,
                        'AFN',
                        '100.000000',
                        zero,
                    ),

                    makeLine(
                        2,
                        'USD',
                        zero,
                        '100.000000',
                    ),
                ],
            }),
        );


        renderDetail();


        expect(
            screen.getAllByText('Unbalanced'),
        ).toHaveLength(2);


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getAllByText('نامتوازن'),
        ).toHaveLength(2);

        expect(
            screen.queryByText('متوازن'),
        ).not.toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getAllByText('Unbalanced'),
        ).toHaveLength(2);
    });



    it('translates invalid journal totals without bypassing financial safeguards', async () => {

        mocks.journal.mockReturnValue(
            query({

                ...detail,

                lines: [

                    makeLine(
                        1,
                        'EUR',
                        '0.0000001',
                        zero,
                    ),
                ],
            }),
        );


        const { rerender } = render(

            <JournalDetailPanel
                journalId={17}
                onClose={vi.fn()}
                onSelectJournal={vi.fn()}
            />,
        );


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Journal totals could not be calculated.',
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'محاسبه مجموع مبالغ سند حسابداری امکان‌پذیر نبود.',
        );

        expect(
            screen.queryByText('متوازن'),
        ).not.toBeInTheDocument();


        mocks.journal.mockReturnValue(
            query({

                ...detail,

                lines: [

                    makeLine(
                        1,
                        null,
                        '10.000000',
                        zero,
                    ),
                ],
            }),
        );


        rerender(

            <JournalDetailPanel
                journalId={17}
                onClose={vi.fn()}
                onSelectJournal={vi.fn()}
            />,
        );


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'محاسبه مجموع مبالغ سند حسابداری امکان‌پذیر نبود.',
        );

        expect(
            screen.queryByRole('heading', {
                name: 'مجموع مبالغ به تفکیک اسعار',
            }),
        ).not.toBeInTheDocument();
    });



    it('preserves original journal identifiers in translated reversal links', async () => {

        mocks.journal.mockReturnValue(
            query({

                ...detail,

                reversal_of: 12,
            }),
        );


        const { onSelectJournal } =
            renderDetail();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByText(
                /معکوس‌کننده سند حسابداری شماره 12/,
            ),
        ).toBeInTheDocument();


        clickButton('مشاهده سند اصلی');


        expect(
            onSelectJournal,
        ).toHaveBeenCalledTimes(1);

        expect(
            onSelectJournal,
        ).toHaveBeenCalledWith(12);

        expect(
            mocks.journal,
        ).toHaveBeenLastCalledWith(17);
    });



    it('loads the selected journal and displays its metadata', () => {

        renderDetail();

        expect(
            mocks.journal,
        ).toHaveBeenCalledWith(17);

        expect(
            screen.getByText('JE-2026-000017'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Service income'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('test-reference'),
        ).toBeInTheDocument();
    });


    it('calculates exact decimal totals independently by currency', () => {

        renderDetail();

        expect(
            screen.getAllByText('Balanced'),
        ).toHaveLength(2);

        expect(
            screen.getAllByText('0.300000'),
        ).toHaveLength(3);

        expect(
            screen.getAllByText('100.000001'),
        ).toHaveLength(4);

        expect(
            screen.getByRole('heading', {
                name: 'Totals by currency',
            }),
        ).toBeInTheDocument();
    });


    it('does not offset an imbalance in one currency against another', () => {

        mocks.journal.mockReturnValue(
            query({
                ...detail,
                lines: [
                    makeLine(1, 'AFN', '100.000000', zero),
                    makeLine(2, 'USD', zero, '100.000000'),
                ],
            }),
        );

        renderDetail();

        expect(
            screen.getAllByText('Unbalanced'),
        ).toHaveLength(2);

        expect(
            screen.queryByText('Balanced'),
        ).not.toBeInTheDocument();
    });


    it('rejects missing currencies when calculating totals', () => {

        mocks.journal.mockReturnValue(
            query({
                ...detail,
                lines: [
                    makeLine(1, null, '10.000000', zero),
                ],
            }),
        );

        renderDetail();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Journal totals could not be calculated.',
        );
    });


    it('rejects amounts exceeding supported decimal precision', () => {

        mocks.journal.mockReturnValue(
            query({
                ...detail,
                lines: [
                    makeLine(
                        1,
                        'EUR',
                        '0.0000001',
                        zero,
                    ),
                ],
            }),
        );

        renderDetail();

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Journal totals could not be calculated.',
        );
    });


    it('opens the original journal from a linked reversal', () => {

        mocks.journal.mockReturnValue(
            query({
                ...detail,
                reversal_of: 12,
            }),
        );

        const { onSelectJournal } =
            renderDetail();

        clickButton('View original journal');

        expect(
            onSelectJournal,
        ).toHaveBeenCalledWith(12);
    });


    it('handles journals containing no lines', () => {

        mocks.journal.mockReturnValue(
            query({
                ...detail,
                lines: [],
            }),
        );

        renderDetail();

        expect(
            screen.getByText(
                'No journal lines found.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('Totals by currency'),
        ).not.toBeInTheDocument();
    });


    it('closes the journal detail panel', () => {

        const { onClose } = renderDetail();

        clickButton('Close');

        expect(onClose).toHaveBeenCalledTimes(1);
    });
});


describe('General Journal History', () => {


    it('preserves journal filters during language switching', async () => {

        render(<JournalHistory darkMode={false} />);


        changeField('Journal status', 'posted');

        changeField('Transaction source', 'treasury');

        changeField('Ledger account', '8');

        changeField('From date', '2026-12-01');

        changeField('To date', '2026-12-23');

        changeField('Ordering', 'entry_date,id');

        changeField('Search journals', '  Service income  ');


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByLabelText('وضعیت سند حسابداری'),
        ).toHaveValue('posted');

        expect(
            screen.getByLabelText('منبع معامله'),
        ).toHaveValue('treasury');

        expect(
            screen.getByLabelText('حساب دفتر کل'),
        ).toHaveValue('8');

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-01');

        expect(
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-23');

        expect(
            screen.getByLabelText('ترتیب نمایش'),
        ).toHaveValue('entry_date,id');

        expect(
            screen.getByLabelText('جستجوی اسناد حسابداری'),
        ).toHaveValue('  Service income  ');


        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({

            page: 1,

            ordering: '-entry_date,-id',
        });


        clickButton('تطبیق فیلترها');


        const expected: JournalFilters = {

            page: 1,

            ordering: 'entry_date,id',

            status: 'posted',

            source_type: 'treasury',

            account: 8,

            date_from: '2026-12-01',

            date_to: '2026-12-23',

            search: 'Service income',
        };


        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith(expected);


        clickButton('بعدی');


        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({

            ...expected,

            page: 2,
        });

        expect(
            screen.getByText('صفحه 2'),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByText('Page 2'),
        ).toBeInTheDocument();

        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({

            ...expected,

            page: 2,
        });
    });



    it('translates existing journal date validation without applying invalid dates', async () => {

        render(<JournalHistory darkMode={false} />);


        changeField('From date', '2026-12-24');

        changeField('To date', '2026-12-23');

        clickButton('Apply Filters');


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The start date cannot be after the end date.',
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'تاریخ آغاز نمی‌تواند بعد از تاریخ پایان باشد.',
        );

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-24');

        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({

            page: 1,

            ordering: '-entry_date,-id',
        });


        clickButton('پاک کردن فیلترها');


        expect(
            screen.queryByRole('alert'),
        ).not.toBeInTheDocument();

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('');
    });



    it('preserves selected journal details during bilingual history navigation', async () => {

        render(<JournalHistory darkMode={false} />);


        clickButton('View');


        expect(
            screen.getByRole('heading', {
                name: 'Journal Details',
            }),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        const heading = screen.getByRole('heading', {
            name: 'جزئیات سند حسابداری',
        });


        const section = within(
            heading.closest('section')!,
        );


        expect(
            mocks.journal,
        ).toHaveBeenLastCalledWith(17);

        expect(
            section.getByText('JE-2026-000017'),
        ).toBeInTheDocument();

        expect(
            section.getByText('ثبت نهایی‌شده'),
        ).toBeInTheDocument();

        expect(
            section.getByText('خزانه'),
        ).toBeInTheDocument();

        expect(
            section.getByText('Service income'),
        ).toBeInTheDocument();

        expect(
            section.getAllByText('متوازن'),
        ).toHaveLength(2);

        expect(
            section.getAllByText('100.000001'),
        ).toHaveLength(4);


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByRole('heading', {
                name: 'Journal Details',
            }),
        ).toBeInTheDocument();

        expect(
            mocks.journal,
        ).toHaveBeenLastCalledWith(17);


        clickButton('Close');


        expect(
            screen.queryByRole('heading', {
                name: 'Journal Details',
            }),
        ).not.toBeInTheDocument();
    });



    it('localizes empty journal results and preserves backend errors', async () => {

        mocks.journals.mockReturnValue(
            query({

                count: 0,

                next: null,

                previous: null,

                results: [],
            }),
        );


        const { rerender } = render(
            <JournalHistory darkMode={false} />,
        );


        expect(
            screen.getByText('No journals found.'),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByText(
                'هیچ سند حسابداری یافت نشد.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'تعداد مجموعی اسناد حسابداری: 0',
            ),
        ).toBeInTheDocument();


        mocks.journals.mockReturnValue({

            ...query(undefined),

            isError: true,

            error: new Error(
                'Journal history retrieval failed.',
            ),
        });


        mocks.allAccounts.mockReturnValue({

            ...query(undefined),

            isError: true,
        });


        rerender(
            <JournalHistory darkMode={false} />,
        );


        expect(
            screen.getByText(
                'بارگذاری فیلترهای حسابات دفتر کل امکان‌پذیر نبود.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Journal history retrieval failed.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('حساب دفتر کل'),
        ).toBeDisabled();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByText(
                'Ledger account filters could not be loaded.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Journal history retrieval failed.',
            ),
        ).toBeInTheDocument();
    });



    it('loads journals using the default newest-first ordering', () => {

        render(<JournalHistory darkMode={false} />);

        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({
            page: 1,
            ordering: '-entry_date,-id',
        });

        expect(
            screen.getByText('JE-2026-000017'),
        ).toBeInTheDocument();
    });


    it('applies journal filters only on submission', () => {

        render(<JournalHistory darkMode={false} />);

        changeField('Journal status', 'posted');
        changeField('Transaction source', 'treasury');
        changeField('Ledger account', '8');
        changeField('From date', '2026-12-01');
        changeField('To date', '2026-12-23');
        changeField('Ordering', 'entry_date,id');
        changeField('Search journals', '  Service income  ');

        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({
            page: 1,
            ordering: '-entry_date,-id',
        });

        clickButton('Apply Filters');

        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({
            page: 1,
            ordering: 'entry_date,id',
            status: 'posted',
            source_type: 'treasury',
            account: 8,
            date_from: '2026-12-01',
            date_to: '2026-12-23',
            search: 'Service income',
        });
    });


    it('rejects an inverted journal date range', () => {

        render(<JournalHistory darkMode={false} />);

        changeField('From date', '2026-12-24');
        changeField('To date', '2026-12-23');

        clickButton('Apply Filters');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'The start date cannot be after the end date.',
        );

        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({
            page: 1,
            ordering: '-entry_date,-id',
        });
    });


    it('opens the real journal details panel from history', () => {

        render(<JournalHistory darkMode={false} />);

        clickButton('View');

        expect(
            screen.getByRole('heading', {
                name: 'Journal Details',
            }),
        ).toBeInTheDocument();

        expect(
            mocks.journal,
        ).toHaveBeenCalledWith(17);

        clickButton('Close');

        expect(
            screen.queryByRole('heading', {
                name: 'Journal Details',
            }),
        ).not.toBeInTheDocument();
    });


    it('preserves filters during journal pagination', () => {

        render(<JournalHistory darkMode={false} />);

        changeField('Journal status', 'posted');
        clickButton('Apply Filters');

        clickButton('Next');

        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith(
            expect.objectContaining({
                status: 'posted',
                page: 2,
            }),
        );

        expect(
            screen.getByText('Page 2'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('JE-2026-000016'),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'Next',
            }),
        ).toBeDisabled();

        clickButton('Previous');

        expect(
            screen.getByText('Page 1'),
        ).toBeInTheDocument();
    });


    it('clears journal filters and restores default ordering', () => {

        render(<JournalHistory darkMode={false} />);

        changeField('Journal status', 'draft');
        changeField('Search journals', 'test');

        clickButton('Apply Filters');
        clickButton('Reset Filters');

        expect(
            screen.getByLabelText('Journal status'),
        ).toHaveValue('');

        expect(
            screen.getByLabelText('Search journals'),
        ).toHaveValue('');

        expect(
            mocks.journals,
        ).toHaveBeenLastCalledWith({
            page: 1,
            ordering: '-entry_date,-id',
        });
    });


    it('renders the empty journal history state', () => {

        mocks.journals.mockReturnValue(
            query({
                count: 0,
                next: null,
                previous: null,
                results: [],
            }),
        );

        render(<JournalHistory darkMode={false} />);

        expect(
            screen.getByText('No journals found.'),
        ).toBeInTheDocument();
    });
});


describe('Chart of Accounts', () => {


    it('preserves account filters during language switching', async () => {

        render(<ChartOfAccounts darkMode={false} />);

        changeField('Account type', 'asset');

        changeField('Currency', '2');

        changeField('Account status', 'false');

        changeField('Account level', 'true');

        changeField('Search accounts', '  Cash  ');


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('heading', {
                name: 'چارت حسابات',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('نوع حساب'),
        ).toHaveValue('asset');

        expect(
            screen.getByLabelText('اسعار'),
        ).toHaveValue('2');

        expect(
            screen.getByLabelText('وضعیت حساب'),
        ).toHaveValue('false');

        expect(
            screen.getByLabelText('سطح حساب'),
        ).toHaveValue('true');

        expect(
            screen.getByLabelText('جستجوی حسابات'),
        ).toHaveValue('  Cash  ');


        clickButton('تطبیق فیلترها');


        const expected: AccountFilters = {

            page: 1,

            ordering: 'code',

            account_type: 'asset',

            currency: 2,

            is_active: false,

            is_postable: true,

            search: 'Cash',
        };


        expect(
            mocks.accounts,
        ).toHaveBeenLastCalledWith(expected);


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            mocks.accounts,
        ).toHaveBeenLastCalledWith(expected);

        expect(
            screen.getByLabelText('Account type'),
        ).toHaveValue('asset');

        expect(
            screen.getByLabelText('Account status'),
        ).toHaveValue('false');
    });



    it('preserves selected accounts historical dates and exact balances in both languages', async () => {

        render(<ChartOfAccounts darkMode={false} />);

        openAccount('1100-EUR');


        expect(
            screen.getByText('200.000000'),
        ).toBeInTheDocument();


        changeField(
            'Balance as of',
            '2026-12-22',
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByRole('heading', {
                name: 'جزئیات حساب',
            }),
        ).toBeInTheDocument();

        expect(
            mocks.account,
        ).toHaveBeenLastCalledWith(8);

        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(8, undefined);

        expect(
            screen.getByLabelText('بیلانس تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-22');

        expect(
            screen.getByText('550.000000'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('350.000000'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('200.000000'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('مجموع بدهکار'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('مجموع بستانکار'),
        ).toBeInTheDocument();


        clickButton('تطبیق تاریخ');


        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            8,
            '2026-12-22',
        );

        expect(
            screen.getAllByText('0.000000'),
        ).toHaveLength(3);

        expect(
            screen.getByText(
                'بیلانس تا تاریخ '
                    + formatBusinessDate('2026-12-22')
                    + ' - حساب با ماهیت بدهکار',
            ),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            8,
            '2026-12-22',
        );

        expect(
            screen.getByLabelText('Balance as of'),
        ).toHaveValue('2026-12-22');

        expect(
            screen.getAllByText('0.000000'),
        ).toHaveLength(3);


        clickButton('Current Balance');


        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            8,
            undefined,
        );

        expect(
            screen.getByText('200.000000'),
        ).toBeInTheDocument();
    });



    it('preserves account grouping restrictions during language switching', async () => {

        render(<ChartOfAccounts darkMode={false} />);

        openAccount('1100');


        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            0,
            undefined,
        );


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByText(
                /این حساب یک گروه حسابات است/,
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('بیلانس حساب'),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'تطبیق تاریخ',
            }),
        ).not.toBeInTheDocument();

        expect(
            mocks.account,
        ).toHaveBeenLastCalledWith(5);

        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            0,
            undefined,
        );


        expect(
            mocks.balance.mock.calls.every(
                ([id]) => id === 0,
            ),
        ).toBe(true);


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByText(
                /This account is a grouping account/,
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('Account balance'),
        ).not.toBeInTheDocument();
    });



    it('preserves applied account filters during bilingual pagination', async () => {

        render(<ChartOfAccounts darkMode={false} />);

        changeField('Account type', 'asset');

        changeField('Search accounts', 'Cash');

        clickButton('Apply Filters');


        await act(async () => {

            await changeAppLanguage('fa');
        });


        const nextButtons = screen.getAllByRole('button', {
            name: 'بعدی',
        });


        fireEvent.click(
            nextButtons[nextButtons.length - 1],
        );


        const expected: AccountFilters = {

            page: 2,

            ordering: 'code',

            account_type: 'asset',

            search: 'Cash',
        };


        expect(
            mocks.accounts,
        ).toHaveBeenLastCalledWith(expected);

        expect(
            screen.getByText('صفحه 2'),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByText('Page 2'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Search accounts'),
        ).toHaveValue('Cash');

        expect(
            mocks.accounts,
        ).toHaveBeenLastCalledWith(expected);
    });



    it('localizes empty and loading states while preserving unknown backend errors', async () => {

        mocks.accounts.mockReturnValue({

            ...query(undefined),

            isPending: true,

            isFetching: true,
        });


        const { rerender } = render(
            <ChartOfAccounts darkMode={false} />,
        );


        expect(
            screen.getByText('Loading accounts...'),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('fa');
        });


        expect(
            screen.getByText(
                'در حال بارگذاری حسابات...',
            ),
        ).toBeInTheDocument();


        mocks.accounts.mockReturnValue(
            query({

                count: 0,

                next: null,

                previous: null,

                results: [],
            }),
        );


        rerender(
            <ChartOfAccounts darkMode={false} />,
        );


        expect(
            screen.getByText('هیچ حسابی یافت نشد.'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('تعداد مجموعی حسابات: 0'),
        ).toBeInTheDocument();


        mocks.accounts.mockReturnValue({

            ...query(undefined),

            isError: true,

            error: new Error(
                'Ledger account retrieval failed.',
            ),
        });


        mocks.currencies.mockReturnValue({

            ...query(undefined),

            isError: true,
        });


        rerender(
            <ChartOfAccounts darkMode={false} />,
        );


        expect(
            screen.getByText(
                'بارگذاری فیلترهای اسعار امکان‌پذیر نبود.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Ledger account retrieval failed.',
            ),
        ).toBeInTheDocument();


        await act(async () => {

            await changeAppLanguage('en');
        });


        expect(
            screen.getByText(
                'Currency filters could not be loaded.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'Ledger account retrieval failed.',
            ),
        ).toBeInTheDocument();
    });



    it('displays posting accounts and account groups separately', () => {

        render(<ChartOfAccounts darkMode={false} />);

        expect(
            screen.getByText('1100-EUR'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Posting account'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('Group'),
        ).toBeInTheDocument();
    });


    it('applies account filters with correct numeric and boolean values', () => {

        render(<ChartOfAccounts darkMode={false} />);

        changeField('Account type', 'asset');
        changeField('Currency', '2');
        changeField('Account status', 'false');
        changeField('Account level', 'true');
        changeField('Search accounts', '  Cash  ');

        expect(
            mocks.accounts,
        ).toHaveBeenLastCalledWith({
            page: 1,
            ordering: 'code',
        });

        clickButton('Apply Filters');

        expect(
            mocks.accounts,
        ).toHaveBeenLastCalledWith({
            page: 1,
            ordering: 'code',
            account_type: 'asset',
            currency: 2,
            is_active: false,
            is_postable: true,
            search: 'Cash',
        });
    });


    it('displays the current balance of a posting account', () => {

        render(<ChartOfAccounts darkMode={false} />);

        openAccount('1100-EUR');

        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            8,
            undefined,
        );

        expect(
            screen.getByText('550.000000'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('350.000000'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('200.000000'),
        ).toBeInTheDocument();
    });


    it('applies historical dates and restores current balances', () => {

        render(<ChartOfAccounts darkMode={false} />);

        openAccount('1100-EUR');

        changeField(
            'Balance as of',
            '2026-12-22',
        );

        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            8,
            undefined,
        );

        clickButton('Apply Date');

        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            8,
            '2026-12-22',
        );

        expect(
            screen.getAllByText('0.000000'),
        ).toHaveLength(3);

        clickButton('Current Balance');

        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            8,
            undefined,
        );

        expect(
            screen.getByText('200.000000'),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('Balance as of'),
        ).toHaveValue('');
    });


    it('does not request a combined currency balance for account groups', () => {

        render(<ChartOfAccounts darkMode={false} />);

        openAccount('1100');

        expect(
            mocks.balance,
        ).toHaveBeenLastCalledWith(
            0,
            undefined,
        );

        expect(
            screen.getByText(
                /This account is a grouping account/,
            ),
        ).toBeInTheDocument();

        expect(
            screen.queryByText('Account balance'),
        ).not.toBeInTheDocument();
    });


    it('resets account filters and closes selected details', () => {

        render(<ChartOfAccounts darkMode={false} />);

        changeField('Search accounts', 'Cash');
        clickButton('Apply Filters');

        openAccount('1100-EUR');

        clickButton('Reset Filters');

        expect(
            screen.queryByRole('heading', {
                name: 'Account Details',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.getByLabelText('Search accounts'),
        ).toHaveValue('');

        expect(
            mocks.accounts,
        ).toHaveBeenLastCalledWith({
            page: 1,
            ordering: 'code',
        });
    });


    it('displays an empty account search result', () => {

        mocks.accounts.mockReturnValue(
            query({
                count: 0,
                next: null,
                previous: null,
                results: [],
            }),
        );

        render(<ChartOfAccounts darkMode={false} />);

        expect(
            screen.getByText('No accounts found.'),
        ).toBeInTheDocument();
    });
});

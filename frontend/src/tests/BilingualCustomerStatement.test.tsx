import {
    afterEach,
    beforeEach,
    describe,
    expect,
    it,
    vi,
} from 'vitest';

import {
    act,
    cleanup,
    fireEvent,
    render,
    screen,
    within,
} from '@testing-library/react';

import userEvent from '@testing-library/user-event';

import CustomerStatement from '../features/customers/components/CustomerStatement';

import { changeAppLanguage } from '../i18n';

import { formatBusinessDate } from '../lib/localization';

import type {
    CustomerStatementLine,
    CustomerStatementFilters,
} from '../types/customers';


const mocks = vi.hoisted(() => ({
    useCustomerStatement: vi.fn(),
    refresh: vi.fn(),
}));


vi.mock('../hooks/useCustomers', () => ({
    useCustomerStatement: mocks.useCustomerStatement,
}));


const line: CustomerStatementLine = {
    id: 101,
    journal_id: 201,
    journal_number: 'JE-2026-000201',
    entry_date: '2026-12-25',
    source_type: 'remittance',
    source_reference: 'REM-001',
    journal_status: 'posted',
    account_code: '1300-USD-KBL01',
    account_type: 'receivable',
    currency: 'USD',
    debit: '123456789012345678.123456',
    credit: '0.000000',
    description: 'Original remittance description',
};


const payableLine: CustomerStatementLine = {
    ...line,
    id: 102,
    journal_id: 202,
    journal_number: 'JE-2026-000202',
    source_type: 'settlement',
    source_reference: 'SET-001',
    account_code: '2200-USD-KBL01',
    account_type: 'payable',
    debit: '0.000000',
    credit: '150.123456',
    description: 'Original settlement description',
};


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

    mocks.useCustomerStatement.mockImplementation(

        (
            _id: number,
            filters: CustomerStatementFilters,
        ) => {

            const page = filters.page ?? 1;

            return {
                data: {
                    count: 26,
                    page,
                    page_size: 25,
                    total_pages: 2,
                    has_previous: page > 1,
                    has_next: page < 2,
                    results: [
                        line,
                        payableLine,
                    ],
                },
                isPending: false,
                isError: false,
                isSuccess: true,
                refetch: mocks.refresh,
            };
        },

    );
});


afterEach(async () => {

    cleanup();

    await switchLanguage('fa');

});


describe('Bilingual customer statements', () => {


    it('preserves historical filters and account identity during language switching', async () => {

        render(
            <CustomerStatement accountId={17} />,
        );

        expect(
            screen.getByRole('heading', {
                name: 'Account Statement',
            }),
        ).toBeInTheDocument();

        fireEvent.change(
            screen.getByLabelText('From'),
            {
                target: {
                    value: '2026-12-01',
                },
            },
        );

        fireEvent.change(
            screen.getByLabelText('To'),
            {
                target: {
                    value: '2026-12-25',
                },
            },
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'صورت‌حساب',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('از تاریخ (میلادی)'),
        ).toHaveValue('2026-12-01');

        expect(
            screen.getByLabelText('تا تاریخ (میلادی)'),
        ).toHaveValue('2026-12-25');

        expect(
            mocks.useCustomerStatement,
        ).toHaveBeenLastCalledWith(
            17,
            {
                page: 1,
                page_size: 25,
                date_from: '2026-12-01',
                date_to: '2026-12-25',
            },
        );

        await switchLanguage('en');

        expect(
            screen.getByLabelText('From'),
        ).toHaveValue('2026-12-01');
    });


    it('localizes journal entries without changing dates monetary precision or descriptions', async () => {

        render(
            <CustomerStatement accountId={17} />,
        );

        const englishRow = within(
            screen.getByRole('row', {
                name: /JE-2026-000201/,
            }),
        );

        expect(
            englishRow.getByText('Remittance (Posted)'),
        ).toBeInTheDocument();

        expect(
            englishRow.getByText('Receivable'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        const dariRow = within(
            screen.getByRole('row', {
                name: /JE-2026-000201/,
            }),
        );

        expect(
            dariRow.getByText(
                formatBusinessDate(line.entry_date),
            ),
        ).toBeInTheDocument();

        expect(
            dariRow.getByText('حواله (ثبت‌شده)'),
        ).toBeInTheDocument();

        expect(
            dariRow.getByText('مطالبات'),
        ).toBeInTheDocument();

        expect(
            dariRow.getByText(
                '123,456,789,012,345,678.123456',
            ),
        ).toBeInTheDocument();

        expect(
            dariRow.getByText(
                'Original remittance description',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('columnheader', {
                name: 'بدهکار',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('columnheader', {
                name: 'بستانکار',
            }),
        ).toBeInTheDocument();

        const payableRow = within(
            screen.getByRole('row', {
                name: /JE-2026-000202/,
            }),
        );

        expect(
            payableRow.getByText('سپرده'),
        ).toBeInTheDocument();

        expect(
            payableRow.getByText(
                'تصفیه حساب (ثبت‌شده)',
            ),
        ).toBeInTheDocument();

        expect(
            payableRow.getByText('150.123456'),
        ).toBeInTheDocument();

        expect(
            payableRow.getByText(
                'Original settlement description',
            ),
        ).toBeInTheDocument();
    });


    it('preserves date filters during pagination and resets the page when a date changes', async () => {

        const user = userEvent.setup();

        render(
            <CustomerStatement accountId={17} />,
        );

        fireEvent.change(
            screen.getByLabelText('From'),
            {
                target: {
                    value: '2026-12-01',
                },
            },
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Next',
            }),
        );

        expect(
            screen.getByText('Page 2 of 2'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText('صفحه 2 از 2'),
        ).toBeInTheDocument();

        expect(
            mocks.useCustomerStatement,
        ).toHaveBeenLastCalledWith(
            17,
            {
                page: 2,
                page_size: 25,
                date_from: '2026-12-01',
                date_to: undefined,
            },
        );

        expect(
            screen.getByRole('button', {
                name: 'بعدی',
            }),
        ).toBeDisabled();

        fireEvent.change(
            screen.getByLabelText('تا تاریخ (میلادی)'),
            {
                target: {
                    value: '2026-12-25',
                },
            },
        );

        expect(
            screen.getByText('صفحه 1 از 2'),
        ).toBeInTheDocument();

        expect(
            mocks.useCustomerStatement,
        ).toHaveBeenLastCalledWith(
            17,
            {
                page: 1,
                page_size: 25,
                date_from: '2026-12-01',
                date_to: '2026-12-25',
            },
        );
    });


    it('retains unknown source types and journal statuses instead of misclassifying them', async () => {

        mocks.useCustomerStatement.mockReturnValue({
            data: {
                count: 1,
                page: 1,
                page_size: 25,
                total_pages: 1,
                has_previous: false,
                has_next: false,
                results: [{
                    ...line,
                    source_type: 'future_source',
                    journal_status: 'future_status',
                }],
            },
            isPending: false,
            isError: false,
            isSuccess: true,
            refetch: mocks.refresh,
        });

        render(
            <CustomerStatement accountId={17} />,
        );

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'future_source (future_status)',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByText(
                'JE-2026-000201',
            ),
        ).toBeInTheDocument();
    });


    it('translates loading and empty statement states', async () => {

        mocks.useCustomerStatement.mockReturnValue({
            data: undefined,
            isPending: true,
            isError: false,
            refetch: mocks.refresh,
        });

        const { rerender } = render(
            <CustomerStatement accountId={17} />,
        );

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'Loading statement...',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('status'),
        ).toHaveTextContent(
            'در حال بارگیری صورت‌حساب...',
        );

        mocks.useCustomerStatement.mockReturnValue({
            data: {
                count: 0,
                page: 1,
                page_size: 25,
                total_pages: 1,
                has_previous: false,
                has_next: false,
                results: [],
            },
            isPending: false,
            isError: false,
            isSuccess: true,
            refetch: mocks.refresh,
        });

        rerender(
            <CustomerStatement accountId={17} />,
        );

        expect(
            screen.getByText(
                'هیچ سند حسابداری یافت نشد.',
            ),
        ).toBeInTheDocument();

        await switchLanguage('en');

        expect(
            screen.getByText(
                'No journal entries found.',
            ),
        ).toBeInTheDocument();
    });


    it('preserves backend errors and refreshes the same statement in Dari', async () => {

        const user = userEvent.setup();

        mocks.useCustomerStatement.mockReturnValue({
            data: undefined,
            isPending: false,
            isError: true,
            error: new Error(
                'Statement retrieval failed.',
            ),
            refetch: mocks.refresh,
        });

        render(
            <CustomerStatement accountId={17} />,
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'Statement retrieval failed.',
        );

        expect(
            screen.queryByRole('table'),
        ).not.toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'تازه‌سازی',
            }),
        );

        expect(
            mocks.refresh,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.useCustomerStatement,
        ).toHaveBeenLastCalledWith(
            17,
            {
                page: 1,
                page_size: 25,
                date_from: undefined,
                date_to: undefined,
            },
        );
    });

});

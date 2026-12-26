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

import RemittanceHistory from '../features/remittances/components/RemittanceHistory';

import RemittanceDetailPanel from '../features/remittances/components/RemittanceDetailPanel';

import type {
    RemittanceDetail,
    RemittanceListResponse,
} from '../types/remittances';


const mocks = vi.hoisted(() => ({
    useRemittances: vi.fn(),
    useRemittance: vi.fn(),
}));


vi.mock('../hooks/useRemittances', () => ({
    useRemittances: mocks.useRemittances,
    useRemittance: mocks.useRemittance,
}));


vi.mock(
    '../features/remittances/components/RemittanceActions',
    () => ({
        default: () => null,
    }),
);


const detail: RemittanceDetail = {
    id: 1,
    reference: 'ee376cf6-c2a6-4cc7-a3ad-605cf167dde4',
    number: '1001',
    external_reference: 'TEST-001',

    partner_id: 1,
    partner_account_id: 1,
    partner_code: 'KBL',
    partner_name: 'Kabul Partner',

    currency_id: 1,
    currency_code: 'USD',

    direction: 'incoming',
    status: 'pending',

    sender_name: 'Test Sender',
    receiver_name: 'Test Receiver',

    sender_phone: '0700000001',
    receiver_phone: '0700000002',

    commission_rule_id: 1,
    commission_mode: 'automatic',
    commission_method: 'added',

    amount: '100.00',
    standard_commission: '2.00',
    sender_commission: '1.00',
    receiver_commission: '1.00',
    commission_discount: '0.00',
    total_commission: '2.00',
    customer_amount: '102.00',
    payout_amount: '100.00',

    commission_reason: '',
    commission_authorized_by_id: null,

    business_date: '2026-12-20',
    operator: 'admin',
    notes: 'Original transaction notes',

    created_at: '2026-12-20T10:00:00Z',
    updated_at: '2026-12-20T10:00:00Z',

    payments: [{
        id: 1,
        reference: '84feff46-f4af-4882-b91e-f5ebfb620a27',
        operation: 'registration',
        amount: '102.00',
        session_id: 2,
        cash_transaction_id: 1,
        journal_entry_id: 1,
        journal_number: 'JE-0001',
        allocation_journal_id: null,
        allocation_journal_number: null,
        business_date: '2026-12-20',
        operator: 'admin',
        notes: '',
        created_at: '2026-12-20T10:00:00Z',
    }],

    events: [{
        id: 1,
        event_type: 'created',
        previous_status: '',
        new_status: 'pending',
        operator: 'admin',
        description: 'Original event description',
        performed_at: '2026-12-20T10:00:00Z',
    }],
};


const history: RemittanceListResponse = {
    count: 1,
    page: 1,
    page_size: 25,
    total_pages: 1,
    has_next: false,
    has_previous: false,
    results: [detail],
};


function successfulQuery<T>(data: T) {

    return {
        data,
        isPending: false,
        isFetching: false,
        isError: false,
        isSuccess: true,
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

    mocks.useRemittances.mockReturnValue(
        successfulQuery(history),
    );

    mocks.useRemittance.mockReturnValue(
        successfulQuery(detail),
    );
});


afterEach(async () => {

    await switchLanguage('fa');
});


describe('Bilingual remittance history', () => {

    it('switches history labels and preserves filters', async () => {

        const user = userEvent.setup();

        const { container } = render(
            <RemittanceHistory darkMode={false} />,
        );

        expect(
            screen.getByRole('heading', {
                name: 'Remittance history',
            }),
        ).toBeInTheDocument();

        await user.selectOptions(
            screen.getByLabelText('Direction'),
            'incoming',
        );

        await user.selectOptions(
            screen.getByLabelText('Status'),
            'pending',
        );

        await user.type(
            screen.getByLabelText('Search remittances'),
            'TEST-001',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Search',
            }),
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'تاریخچه حواله‌ها',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('جهت'),
        ).toHaveValue('incoming');

        expect(
            screen.getByLabelText('وضعیت'),
        ).toHaveValue('pending');

        expect(
            screen.getByLabelText('جستجوی حواله‌ها'),
        ).toHaveValue('TEST-001');

        expect(
            mocks.useRemittances,
        ).toHaveBeenLastCalledWith(
            expect.objectContaining({
                direction: 'incoming',
                status: 'pending',
                search: 'TEST-001',
            }),
        );

        expect(
            container.firstElementChild,
        ).toHaveAttribute('dir', 'rtl');

        await switchLanguage('en');

        expect(
            screen.getByLabelText('Direction'),
        ).toHaveValue('incoming');

        expect(
            container.firstElementChild,
        ).toHaveAttribute('dir', 'ltr');
    });


    it('preserves the selected remittance during language switching', async () => {

        const user = userEvent.setup();

        render(
            <RemittanceHistory darkMode={false} />,
        );

        await user.click(
            screen.getByRole('button', {
                name: 'View',
            }),
        );

        expect(
            screen.getByRole('heading', {
                name: 'Remittance details',
            }),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'جزئیات حواله',
            }),
        ).toBeInTheDocument();

        expect(
            mocks.useRemittance,
        ).toHaveBeenLastCalledWith(1);

        expect(
            screen.getAllByText('Test Sender').length,
        ).toBeGreaterThan(0);

        expect(
            screen.getByText(detail.reference),
        ).toBeInTheDocument();

        await switchLanguage('en');

        expect(
            screen.getByRole('heading', {
                name: 'Remittance details',
            }),
        ).toBeInTheDocument();
    });


    it('translates empty history messages', async () => {

        mocks.useRemittances.mockReturnValue(
            successfulQuery({
                ...history,
                count: 0,
                results: [],
            }),
        );

        render(
            <RemittanceHistory darkMode={false} />,
        );

        expect(
            screen.getByText('No remittances found.'),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText('هیچ حواله‌ای یافت نشد.'),
        ).toBeInTheDocument();
    });
});


describe('Bilingual remittance details', () => {

    it('localizes payment history and dates without changing financial values', async () => {

        render(
            <RemittanceDetailPanel
                detail={detail}
                darkMode={false}
            />,
        );

        expect(
            screen.getByText('Payment history'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText('2026-12-20').length,
        ).toBeGreaterThan(0);

        expect(
            screen.getByText('Registration'),
        ).toBeInTheDocument();

        const amountCount =
            screen.getAllByText('100.00 USD').length;

        await switchLanguage('fa');

        expect(
            screen.getByText('تاریخچه پرداخت‌ها'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('رویدادهای معامله'),
        ).toBeInTheDocument();

        expect(
            screen.getByText('ثبت حواله'),
        ).toBeInTheDocument();

        expect(
            screen.getAllByText(
                formatBusinessDate(detail.business_date),
            ).length,
        ).toBeGreaterThan(0);

        expect(
            screen.getAllByText('100.00 USD'),
        ).toHaveLength(amountCount);

        expect(
            screen.getByText('JE-0001'),
        ).toBeInTheDocument();

        expect(
            screen.getByText(detail.reference),
        ).toBeInTheDocument();

        expect(
            screen.getByText(detail.notes),
        ).toBeInTheDocument();

        await switchLanguage('en');

        expect(
            screen.getByText('Payment history'),
        ).toBeInTheDocument();
    });
});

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

import CommissionRuleManagement from '../features/remittances/components/CommissionRuleManagement';

import type {
    CommissionRule,
    CommissionRuleListResponse,
} from '../types/remittances';


const mocks = vi.hoisted(() => ({
    useCurrencies: vi.fn(),
    useCommissionRules: vi.fn(),
    useRemittancePermissions: vi.fn(),
    create: vi.fn(),
    deactivate: vi.fn(),
}));


vi.mock('../hooks/useCurrencies', () => ({
    useCurrencies: mocks.useCurrencies,
}));


vi.mock('../hooks/useRemittances', () => ({
    useCommissionRules: mocks.useCommissionRules,

    useRemittancePermissions:
        mocks.useRemittancePermissions,

    useCreateCommissionRule: () => ({
        mutateAsync: mocks.create,
    }),

    useDeactivateCommissionRule: () => ({
        mutateAsync: mocks.deactivate,
    }),
}));


const rule: CommissionRule = {
    id: 1,
    currency_id: 1,
    currency_code: 'AFN',
    direction: 'outgoing',
    minimum_amount: '0.000000',
    maximum_amount: null,
    commission_amount: '100.000000',
    is_active: true,
    created_by_username: 'admin',
    created_at: '2026-12-25T10:00:00Z',
    updated_at: '2026-12-25T10:00:00Z',
};


const rules: CommissionRuleListResponse = {
    count: 1,
    page: 1,
    page_size: 25,
    total_pages: 1,
    has_next: false,
    has_previous: false,
    results: [rule],
};


function successfulQuery<T>(data: T) {

    return {
        data,
        isSuccess: true,
        isPending: false,
        isFetching: false,
        isError: false,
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

    vi.spyOn(window, 'confirm')
        .mockReturnValue(true);

    mocks.useRemittancePermissions.mockReturnValue({
        canView: true,
        canManage: true,
    });

    mocks.useCurrencies.mockReturnValue(
        successfulQuery({
            count: 1,
            previous: null,
            next: null,
            results: [{
                id: 1,
                code: 'AFN',
                name_en: 'Afghan Afghani',
                name_fa: 'افغانی',
                decimal_places: 2,
                is_active: true,
            }],
        }),
    );

    mocks.useCommissionRules.mockReturnValue(
        successfulQuery(rules),
    );

    mocks.create.mockResolvedValue(rule);

    mocks.deactivate.mockResolvedValue({
        ...rule,
        is_active: false,
    });
});


afterEach(async () => {

    vi.restoreAllMocks();

    await switchLanguage('fa');
});


async function fillRuleForm(
    minimum: string,
    maximum: string,
    commission: string,
) {

    const user = userEvent.setup();

    await user.selectOptions(
        screen.getByLabelText('Currency'),
        '1',
    );

    await user.selectOptions(
        screen.getByLabelText('Direction'),
        'incoming',
    );

    await user.clear(
        screen.getByLabelText('Minimum amount'),
    );

    await user.type(
        screen.getByLabelText('Minimum amount'),
        minimum,
    );

    if (maximum) {

        await user.type(
            screen.getByLabelText('Maximum amount'),
            maximum,
        );
    }

    await user.type(
        screen.getByLabelText('Commission amount'),
        commission,
    );

    return user;
}


describe('Bilingual commission rule management', () => {

    it('preserves form values and filters during language switching', async () => {

        const { container } = render(
            <CommissionRuleManagement darkMode={false} />,
        );

        const user = await fillRuleForm(
            '1000',
            '50000',
            '100',
        );

        await user.selectOptions(
            screen.getByLabelText('Direction filter'),
            'incoming',
        );

        await user.selectOptions(
            screen.getByLabelText('Rule status'),
            'active',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'قوانین کمیشن',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('واحد پولی'),
        ).toHaveValue('1');

        expect(
            screen.getByRole('option', {
                name: 'AFN - افغانی',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('جهت'),
        ).toHaveValue('incoming');

        expect(
            screen.getByLabelText('حداقل مبلغ'),
        ).toHaveValue('1000');

        expect(
            screen.getByLabelText('حداکثر مبلغ'),
        ).toHaveValue('50000');

        expect(
            screen.getByLabelText('مبلغ کمیشن'),
        ).toHaveValue('100');

        expect(
            screen.getByLabelText('فیلتر جهت'),
        ).toHaveValue('incoming');

        expect(
            screen.getByLabelText('وضعیت قانون'),
        ).toHaveValue('active');

        expect(
            screen.getByText('نامحدود'),
        ).toBeInTheDocument();

        expect(
            mocks.useCommissionRules,
        ).toHaveBeenLastCalledWith(
            expect.objectContaining({
                direction: 'incoming',
                is_active: true,
            }),
        );

        expect(
            container.firstElementChild,
        ).toHaveAttribute('dir', 'rtl');

        await switchLanguage('en');

        expect(
            screen.getByLabelText('Commission amount'),
        ).toHaveValue('100');

        expect(
            container.firstElementChild,
        ).toHaveAttribute('dir', 'ltr');

        expect(mocks.create).not.toHaveBeenCalled();
    });


    it('translates existing commission range validation errors', async () => {

        render(
            <CommissionRuleManagement darkMode={false} />,
        );

        const user = await fillRuleForm(
            '100',
            '100',
            '2',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Create rule',
            }),
        );

        expect(
            await screen.findByText(
                'Maximum amount must exceed minimum amount.',
            ),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'حداکثر مبلغ باید بیشتر از حداقل مبلغ باشد.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('حداکثر مبلغ'),
        ).toHaveValue('100');

        expect(mocks.create).not.toHaveBeenCalled();
    });


    it('creates a rule in Dari with unchanged financial request values', async () => {

        render(
            <CommissionRuleManagement darkMode={false} />,
        );

        const user = await fillRuleForm(
            '1000',
            '',
            '100.00',
        );

        await switchLanguage('fa');

        await user.click(
            screen.getByRole('button', {
                name: 'ایجاد قانون',
            }),
        );

        expect(
            await screen.findByText(
                'قانون کمیشن با موفقیت ایجاد شد.',
            ),
        ).toBeInTheDocument();

        expect(mocks.create).toHaveBeenCalledTimes(1);

        expect(mocks.create).toHaveBeenCalledWith({
            currency_id: 1,
            direction: 'incoming',
            minimum_amount: '1000',
            maximum_amount: null,
            commission_amount: '100.00',
        });

        expect(window.confirm).toHaveBeenCalledWith(
            expect.stringContaining(
                'حداکثر: نامحدود',
            ),
        );

        await switchLanguage('en');

        expect(
            screen.getByText(
                'Commission rule created successfully.',
            ),
        ).toBeInTheDocument();

        expect(mocks.create).toHaveBeenCalledTimes(1);
    });


    it('deactivates a rule through a localized confirmation', async () => {

        const user = userEvent.setup();

        render(
            <CommissionRuleManagement darkMode={false} />,
        );

        await switchLanguage('fa');

        await user.click(
            screen.getByRole('button', {
                name: 'غیرفعال کردن',
            }),
        );

        expect(
            await screen.findByText(
                'قانون کمیشن با موفقیت غیرفعال شد.',
            ),
        ).toBeInTheDocument();

        expect(window.confirm).toHaveBeenCalledWith(
            expect.stringContaining(
                'این عملیات حواله‌های قبلاً ثبت‌شده را تغییر نمی‌دهد.',
            ),
        );

        expect(mocks.deactivate).toHaveBeenCalledTimes(1);

        expect(mocks.deactivate).toHaveBeenCalledWith(1);

        await switchLanguage('en');

        expect(
            screen.getByText(
                'Commission rule deactivated successfully.',
            ),
        ).toBeInTheDocument();
    });


    it('preserves read-only permissions in both languages', async () => {

        mocks.useRemittancePermissions.mockReturnValue({
            canView: true,
            canManage: false,
        });

        render(
            <CommissionRuleManagement darkMode={false} />,
        );

        expect(
            screen.getByRole('heading', {
                name: 'Commission rules',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Create rule',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'Deactivate',
            }),
        ).not.toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'قوانین کمیشن',
            }),
        ).toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'ایجاد قانون',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('button', {
                name: 'غیرفعال کردن',
            }),
        ).not.toBeInTheDocument();

        expect(mocks.create).not.toHaveBeenCalled();
        expect(mocks.deactivate).not.toHaveBeenCalled();
    });
});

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

import RegisterManagement from '../features/treasury/components/RegisterManagement';


const mocks = vi.hoisted(() => ({
    useCashRegisters: vi.fn(),
    useRegisterAccounts: vi.fn(),
    useAllLedgerAccounts: vi.fn(),
    useTreasuryPermissions: vi.fn(),

    createRegister: vi.fn(),
    updateRegister: vi.fn(),
    createMapping: vi.fn(),
}));


vi.mock('../hooks/useTreasury', () => ({
    useCashRegisters: mocks.useCashRegisters,
    useRegisterAccounts: mocks.useRegisterAccounts,
    useTreasuryPermissions: mocks.useTreasuryPermissions,

    useCreateCashRegister: () => ({
        isPending: false,
        mutateAsync: mocks.createRegister,
    }),

    useUpdateCashRegister: () => ({
        isPending: false,
        mutateAsync: mocks.updateRegister,
    }),

    useCreateRegisterAccount: () => ({
        isPending: false,
        mutateAsync: mocks.createMapping,
    }),
}));


vi.mock('../hooks/useAccounting', () => ({
    useAllLedgerAccounts: mocks.useAllLedgerAccounts,
}));


const register = {
    id: 1,
    code: 'MAIN-01',
    name_en: 'Main Register',
    name_fa: 'صندوق مرکزی',
    description: 'Original description',
    is_active: true,
};


const mappings = [{
    id: 1,
    register_id: 1,
    currency_id: 1,
    currency: 'AFN',
    account_id: 10,
    is_active: true,
}];


const eligibleAccount = {
    id: 20,
    code: '1100-USD-01',
    name_en: 'USD Cash Account',
    name_fa: 'حساب نقدی دالر',
    account_type: 'asset',
    parent_code: '1100',
    currency: 2,
    currency_code: 'USD',
    is_postable: true,
    is_active: true,
};


const ledgerAccounts = [
    eligibleAccount,
    {
        ...eligibleAccount,
        id: 10,
        code: '1100-AFN-01',
        currency: 1,
        currency_code: 'AFN',
    },
    {
        ...eligibleAccount,
        id: 11,
        code: '1100-AFN-02',
        currency: 1,
        currency_code: 'AFN',
    },
    {
        ...eligibleAccount,
        id: 21,
        code: '1100-USD-02',
        is_active: false,
    },
    {
        ...eligibleAccount,
        id: 22,
        code: '1200-EUR-01',
        parent_code: '1200',
        currency: 3,
        currency_code: 'EUR',
    },
];


function successfulQuery<T>(data: T) {

    return {
        data,
        isSuccess: true,
        isPending: false,
        isError: false,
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
        canManage: true,
    });

    mocks.useCashRegisters.mockReturnValue(
        successfulQuery([register]),
    );

    mocks.useRegisterAccounts.mockReturnValue(
        successfulQuery(mappings),
    );

    mocks.useAllLedgerAccounts.mockReturnValue(
        successfulQuery(ledgerAccounts),
    );

    mocks.createRegister.mockResolvedValue({
        id: 2,
    });

    mocks.updateRegister.mockResolvedValue(register);

    mocks.createMapping.mockResolvedValue({
        id: 2,
    });
});


afterEach(async () => {

    await switchLanguage('fa');
});


async function fillNewRegister(code = 'main-02') {

    const user = userEvent.setup();

    await user.click(
        screen.getByRole('button', {
            name: 'New Register',
        }),
    );

    await user.type(
        screen.getByLabelText('Register code'),
        code,
    );

    await user.type(
        screen.getByLabelText('English name'),
        'Second Register',
    );

    await user.type(
        screen.getByLabelText('Dari name'),
        'صندوق دوم',
    );

    await user.type(
        screen.getByLabelText('Description'),
        'Test description',
    );

    return user;
}


describe('Bilingual Treasury register configuration', () => {

    it('preserves register creation fields and submits unchanged values in Dari', async () => {

        render(
            <RegisterManagement darkMode={false} />,
        );

        const user = await fillNewRegister();

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'ایجاد صندوق نقدی',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('کد صندوق'),
        ).toHaveValue('MAIN-02');

        expect(
            screen.getByLabelText('نام انگلیسی'),
        ).toHaveValue('Second Register');

        expect(
            screen.getByLabelText('نام دری'),
        ).toHaveValue('صندوق دوم');

        expect(
            screen.getByLabelText('نام انگلیسی'),
        ).toHaveAttribute('dir', 'ltr');

        expect(
            screen.getByLabelText('نام دری'),
        ).toHaveAttribute('dir', 'rtl');

        await user.click(
            screen.getByRole('button', {
                name: 'ایجاد صندوق',
            }),
        );

        expect(
            await screen.findByText(
                'صندوق نقدی با موفقیت ایجاد شد.',
            ),
        ).toBeInTheDocument();

        expect(
            mocks.createRegister,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.createRegister,
        ).toHaveBeenCalledWith({
            code: 'MAIN-02',
            name_en: 'Second Register',
            name_fa: 'صندوق دوم',
            description: 'Test description',
        });

        await switchLanguage('en');

        expect(
            screen.getByText(
                'Cash register created successfully.',
            ),
        ).toBeInTheDocument();
    });


    it('preserves edit mode and protects the register code during language switching', async () => {

        const user = userEvent.setup();

        render(
            <RegisterManagement darkMode={false} />,
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Edit',
            }),
        );

        await user.clear(
            screen.getByLabelText('English name'),
        );

        await user.type(
            screen.getByLabelText('English name'),
            'Updated Register',
        );

        await switchLanguage('fa');

        expect(
            screen.getByRole('heading', {
                name: 'ویرایش صندوق نقدی',
            }),
        ).toBeInTheDocument();

        expect(
            screen.getByLabelText('کد صندوق'),
        ).toBeDisabled();

        expect(
            screen.getByLabelText('کد صندوق'),
        ).toHaveValue('MAIN-01');

        expect(
            screen.getByLabelText('نام انگلیسی'),
        ).toHaveValue('Updated Register');

        await user.click(
            screen.getByRole('button', {
                name: 'ذخیره تغییرات',
            }),
        );

        expect(
            await screen.findByText(
                'صندوق نقدی با موفقیت ویرایش شد.',
            ),
        ).toBeInTheDocument();

        expect(
            mocks.updateRegister,
        ).toHaveBeenCalledWith({
            id: 1,
            data: {
                name_en: 'Updated Register',
                name_fa: 'صندوق مرکزی',
                description: 'Original description',
            },
        });

        expect(
            mocks.createRegister,
        ).not.toHaveBeenCalled();
    });


    it('translates register code validation without losing form data', async () => {

        render(
            <RegisterManagement darkMode={false} />,
        );

        const user = await fillNewRegister(
            'BAD CODE',
        );

        await user.click(
            screen.getByRole('button', {
                name: 'Create Register',
            }),
        );

        expect(
            await screen.findByText(
                'Register code must contain 1-30 letters, numbers, hyphens or underscores.',
            ),
        ).toBeInTheDocument();

        await switchLanguage('fa');

        expect(
            screen.getByRole('alert'),
        ).toHaveTextContent(
            'کد صندوق باید از ۱ تا ۳۰ حرف انگلیسی، عدد، خط فاصله یا خط زیر تشکیل شده باشد.',
        );

        expect(
            screen.getByLabelText('کد صندوق'),
        ).toHaveValue('BAD CODE');

        expect(
            mocks.createRegister,
        ).not.toHaveBeenCalled();
    });


    it('preserves eligible ledger account restrictions and configuration selections', async () => {

        const user = userEvent.setup();

        render(
            <RegisterManagement darkMode={false} />,
        );

        await user.selectOptions(
            screen.getByLabelText('Cash register'),
            '1',
        );

        expect(
            screen.queryByRole('option', {
                name: 'AFN',
            }),
        ).not.toBeInTheDocument();

        expect(
            screen.queryByRole('option', {
                name: 'EUR',
            }),
        ).not.toBeInTheDocument();

        await user.selectOptions(
            screen.getByLabelText('Currency'),
            '2',
        );

        expect(
            screen.queryByRole('option', {
                name: /1100-USD-02/,
            }),
        ).not.toBeInTheDocument();

        await user.selectOptions(
            screen.getByLabelText('Ledger account'),
            '20',
        );

        await switchLanguage('fa');

        expect(
            screen.getByLabelText('صندوق نقدی'),
        ).toHaveValue('1');

        expect(
            screen.getByLabelText('واحد پولی'),
        ).toHaveValue('2');

        expect(
            screen.getByLabelText('حساب دفتر حسابداری'),
        ).toHaveValue('20');

        expect(
            screen.getByRole('option', {
                name: '1100-USD-01 - حساب نقدی دالر',
            }),
        ).toBeInTheDocument();

        await user.click(
            screen.getByRole('button', {
                name: 'تنظیم حساب',
            }),
        );

        expect(
            await screen.findByText(
                'حساب ارزی با موفقیت تنظیم شد.',
            ),
        ).toBeInTheDocument();

        expect(
            mocks.createMapping,
        ).toHaveBeenCalledTimes(1);

        expect(
            mocks.createMapping,
        ).toHaveBeenCalledWith({
            register_id: 1,
            currency_id: 2,
            account_id: 20,
        });
    });


    it('keeps currency configuration disabled when ledger data fails to load', async () => {

        mocks.useAllLedgerAccounts.mockReturnValue({
            data: undefined,
            isSuccess: false,
            isError: true,
        });

        render(
            <RegisterManagement darkMode={false} />,
        );

        expect(
            screen.getByRole('button', {
                name: 'Configure Account',
            }),
        ).toBeDisabled();

        await switchLanguage('fa');

        expect(
            screen.getByText(
                'معلومات تنظیمات بارگیری نشد. قبل از ادامه، معلومات را تازه‌سازی کنید.',
            ),
        ).toBeInTheDocument();

        expect(
            screen.getByRole('button', {
                name: 'تنظیم حساب',
            }),
        ).toBeDisabled();

        expect(
            mocks.createMapping,
        ).not.toHaveBeenCalled();
    });


    it('preserves management permissions in both languages', async () => {

        mocks.useTreasuryPermissions.mockReturnValue({
            canManage: false,
        });

        const { container } = render(
            <RegisterManagement darkMode={false} />,
        );

        expect(container).toBeEmptyDOMElement();

        await switchLanguage('fa');

        expect(container).toBeEmptyDOMElement();

        expect(mocks.createRegister).not.toHaveBeenCalled();
        expect(mocks.updateRegister).not.toHaveBeenCalled();
        expect(mocks.createMapping).not.toHaveBeenCalled();
    });
});

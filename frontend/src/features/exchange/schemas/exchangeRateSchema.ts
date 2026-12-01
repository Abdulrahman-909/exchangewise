import { z } from 'zod'


const decimalRate = z
  .string()
  .trim()
  .regex(
    /^\d{1,12}(\.\d{1,8})?$/,
    'نرخ باید یک عدد معتبر با حداکثر ۸ رقم اعشار باشد.'
  )
  .refine(
    (value) => /[1-9]/.test(value),
    'نرخ باید بزرگتر از صفر باشد.'
  )


function toScaledInteger(value: string): bigint {

  const [whole, fraction = ''] = value.split('.')

  return (
    BigInt(whole) * 100000000n +
    BigInt(fraction.padEnd(8, '0'))
  )

}


export const exchangeRateSchema = z
  .object({

    base_currency: z
      .number()
      .int()
      .positive('اسعار اصلی را انتخاب کنید.'),

    quote_currency: z
      .number()
      .int()
      .positive('اسعار مقابل را انتخاب کنید.'),

    unit_quantity: z
      .number()
      .int('مقدار واحد باید عدد صحیح باشد.')
      .min(1, 'مقدار واحد باید بزرگتر از صفر باشد.')
      .max(2147483647, 'مقدار واحد بیش از حد مجاز است.'),

    buy_rate: decimalRate,

    sell_rate: decimalRate,

    notes: z
      .string()
      .trim()
      .max(1000, 'ملاحظات نباید بیشتر از ۱۰۰۰ حرف باشد.'),

  })
  .superRefine((data, context) => {

    if (data.base_currency === data.quote_currency) {

      context.addIssue({
        code: 'custom',
        path: ['quote_currency'],
        message: 'اسعار اصلی و مقابل نباید یکسان باشند.',
      })

    }

    const buyValid =
      decimalRate.safeParse(data.buy_rate)

    const sellValid =
      decimalRate.safeParse(data.sell_rate)

    if (buyValid.success && sellValid.success) {

      if (
        toScaledInteger(sellValid.data) <
        toScaledInteger(buyValid.data)
      ) {

        context.addIssue({
          code: 'custom',
          path: ['sell_rate'],
          message: 'نرخ فروش نباید کمتر از نرخ خرید باشد.',
        })

      }

    }

  })


export type ExchangeRateFormValues =
  z.infer<typeof exchangeRateSchema>

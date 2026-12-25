import { z } from 'zod'


const decimalRate = z
  .string()
  .trim()
  .regex(
    /^\d{1,12}(\.\d{1,8})?$/,
    'exchangeRate.validation.decimal'
  )
  .refine(
    (value) => /[1-9]/.test(value),
    'exchangeRate.validation.positive'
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
      .positive('exchangeRate.validation.baseRequired'),

    quote_currency: z
      .number()
      .int()
      .positive('exchangeRate.validation.quoteRequired'),

    unit_quantity: z
      .number()
      .int('exchangeRate.validation.integer')
      .min(1, 'exchangeRate.validation.unitPositive')
      .max(2147483647, 'exchangeRate.validation.unitMaximum'),

    buy_rate: decimalRate,

    sell_rate: decimalRate,

    notes: z
      .string()
      .trim()
      .max(1000, 'exchangeRate.validation.notesMaximum'),

  })
  .superRefine((data, context) => {

    if (data.base_currency === data.quote_currency) {

      context.addIssue({
        code: 'custom',
        path: ['quote_currency'],
        message: 'exchangeRate.validation.sameCurrency',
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
          message: 'exchangeRate.validation.sellBelowBuy',
        })

      }

    }

  })


export type ExchangeRateFormValues =
  z.infer<typeof exchangeRateSchema>

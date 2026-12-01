import { describe, expect, it } from 'vitest'

import {
  exchangeRateSchema,
} from '../features/exchange/schemas/exchangeRateSchema'


const validRate = {
  base_currency: 1,
  quote_currency: 2,
  unit_quantity: 1,
  buy_rate: '70.25',
  sell_rate: '70.50',
  notes: 'DEMO',
}


describe('Exchange rate validation', () => {

  it('accepts valid decimal rates', () => {
    expect(
      exchangeRateSchema.safeParse(validRate).success
    ).toBe(true)
  })


  it('accepts integer rates', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        buy_rate: '70',
        sell_rate: '71',
      }).success
    ).toBe(true)
  })


  it('accepts eight decimal places', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        buy_rate: '70.12345678',
        sell_rate: '70.12345679',
      }).success
    ).toBe(true)
  })


  it('rejects nine decimal places', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        buy_rate: '70.123456789',
      }).success
    ).toBe(false)
  })


  it('rejects identical currencies', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        quote_currency: 1,
      }).success
    ).toBe(false)
  })


  it('rejects missing base currency', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        base_currency: 0,
      }).success
    ).toBe(false)
  })


  it('rejects missing quote currency', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        quote_currency: 0,
      }).success
    ).toBe(false)
  })


  it('rejects zero unit quantity', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        unit_quantity: 0,
      }).success
    ).toBe(false)
  })


  it('rejects negative unit quantity', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        unit_quantity: -1,
      }).success
    ).toBe(false)
  })


  it('rejects fractional unit quantity', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        unit_quantity: 1.5,
      }).success
    ).toBe(false)
  })


  it('accepts one thousand currency units', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        unit_quantity: 1000,
      }).success
    ).toBe(true)
  })


  it('rejects zero buying rate', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        buy_rate: '0',
      }).success
    ).toBe(false)
  })


  it('rejects negative buying rate', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        buy_rate: '-70.25',
      }).success
    ).toBe(false)
  })


  it('rejects zero selling rate', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        sell_rate: '0',
      }).success
    ).toBe(false)
  })


  it('rejects selling rate below buying rate', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        sell_rate: '69.50',
      }).success
    ).toBe(false)
  })


  it('accepts equal buying and selling rates', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        sell_rate: '70.25',
      }).success
    ).toBe(true)
  })


  it('rejects non-numeric rates', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        buy_rate: 'abc',
      }).success
    ).toBe(false)
  })


  it('rejects empty buying rate', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        buy_rate: '',
      }).success
    ).toBe(false)
  })


  it('accepts empty notes', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        notes: '',
      }).success
    ).toBe(true)
  })


  it('rejects notes longer than 1000 characters', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        notes: 'a'.repeat(1001),
      }).success
    ).toBe(false)
  })


  it('compares decimal rates with exact precision', () => {
    expect(
      exchangeRateSchema.safeParse({
        ...validRate,
        buy_rate: '999999999999.12345678',
        sell_rate: '999999999999.12345677',
      }).success
    ).toBe(false)
  })

})

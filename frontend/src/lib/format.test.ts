import { describe, expect, it } from 'vitest'
import { addDays, ascii, formatAmount, gregorian, jalali, mobile, number, numeric, toman, today, weekStart, weekday } from './format'

describe('Persian input and calendar', () => {
  it('normalizes both Arabic digit ranges and Iranian phone prefixes', () => {
    expect(ascii('۰۱٢٣۴')).toBe('01234')
    expect(mobile('+۹۸ (۹۱۲) ۳۴۵-۶۷۸۹')).toBe('09123456789')
    expect(numeric('۱٬۲۰۰')).toBe(1200)
    expect(number(1234)).toBe('۱٬۲۳۴')
  })
  it('formats monetary amounts with spaces and parses them back', () => {
    expect(formatAmount('۱۰۰۰۰۰۰۰')).toBe('10 000 000')
    expect(toman(10000000)).toBe('\u206610 000 000\u2069 تومان')
    expect(numeric('10 000 000')).toBe(10000000)
  })
  it('aligns a rolling window to Saturday', () => {
    expect(weekStart('2026-12-21')).toBe('2026-12-19')
    expect(weekday('2026-12-19')).toBe(0)
    expect(weekday('2026-12-25')).toBe(6)
    expect(addDays('2026-12-19', 27)).toBe('2027-01-15')
  })
  it('round-trips an Esfand leap day and then the first day of Farvardin', () => {
    expect(jalali('2025-03-20')).toBe('1403-12-30')
    expect(gregorian('۱۴۰۳/۱۲/۳۰')).toBe('2025-03-20')
    expect(jalali(addDays('2025-03-20', 1))).toBe('1404-01-01')
    expect(gregorian('۱۴۰۴/۱۲/۳۰')).toBeUndefined()
  })
  it('does not drop the thirty-first day of a Persian month', () => {
    expect(jalali('2026-04-20')).toBe('1405-01-31')
    expect(jalali('2026-04-21')).toBe('1405-02-01')
  })
  it('uses the clinic day at the UTC midnight boundary', () => {
    expect(today(new Date('2026-12-20T21:15:00Z'))).toBe('2026-12-21')
  })
})

import persianCalendar from 'jalaali-js'
import { timezone } from './config'

const { isValidJalaaliDate, toGregorian, toJalaali } = persianCalendar

export const number = new Intl.NumberFormat('fa-IR').format
export const amountDigits = (value: string | number) => ascii(String(value)).replace(/\D/g, '')
export const formatAmount = (value: string | number) => amountDigits(value).replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
export const toman = (amount: number) => `\u2066${formatAmount(amount)}\u2069 تومان`
export const ascii = (value: string) => value.replace(/[۰-۹٠-٩]/g, (digit) =>
  String(digit.charCodeAt(0) - (digit >= '۰' ? 1776 : 1632)))
export const mobile = (value: string) => ascii(value).trim().replace(/[\s()-]/g, '').replace(/^(?:0098|\+98|98)/, '0')
export function patientSearch(value: string) {
  const clean = ascii(value).trim()
  const normalized = clean.replace(/[\s()-]/g, '')
  if (/^(?:\+98|0098|98|0)9\d{2,9}$/.test(normalized)) {
    return `+98${normalized.replace(/^(?:\+98|0098|98|0)/, '')}`
  }
  return clean
}
export const numeric = (value: string) => Number(ascii(value).replace(/[٬,\s]/g, ''))
const dateOptions = { timeZone: timezone, calendar: 'persian' } as const
const formatter = new Intl.DateTimeFormat('fa-IR', { ...dateOptions, dateStyle: 'medium' })
const localHour = new Intl.DateTimeFormat('en-US', { timeZone: timezone, hour: '2-digit', hourCycle: 'h23' })
const clock = new Intl.DateTimeFormat('fa-IR', { ...dateOptions, timeStyle: 'short' })
const isoFormatter = new Intl.DateTimeFormat('en-CA', { timeZone: timezone, year: 'numeric', month: '2-digit', day: '2-digit' })
const month = new Intl.DateTimeFormat('fa-IR', { ...dateOptions, month: 'long', year: 'numeric' })
const asDate = (iso: string) => new Date(iso.length === 10 ? `${iso}T12:00:00Z` : iso)
export const date = (iso?: string | null) => iso ? formatter.format(asDate(iso)) : '—'
export const time = (iso: string) => clock.format(asDate(iso))
export const hour = (iso: string) => Number(localHour.format(asDate(iso)))
export const today = (now = new Date()) => isoFormatter.format(now)
export const monthLabel = (iso: string) => month.format(asDate(iso))
export const isoDay = (value: Date) => value.toISOString().slice(0, 10)
export const weekday = (iso: string) => (asDate(iso).getUTCDay() + 1) % 7
export const addDays = (iso: string, days: number) => {
  const current = asDate(iso)
  current.setUTCDate(current.getUTCDate() + days)
  return isoDay(current)
}
export const weekStart = (iso: string) => addDays(iso, -weekday(iso))
const dayString = (year: number, month: number, day: number) =>
  [String(year), String(month).padStart(2, '0'), String(day).padStart(2, '0')].join('-')
export function jalali(iso: string) {
  const [year, month, day] = iso.split('-').map(Number)
  const { jy, jm, jd } = toJalaali(year, month, day)
  return dayString(jy, jm, jd)
}
export function gregorian(value: string) {
  const normalized = ascii(value).trim().replaceAll('/', '-')
  if (!/^\d{4}-\d{1,2}-\d{1,2}$/.test(normalized)) return undefined
  const [year, month, day] = normalized.split('-').map(Number)
  if (year < 1200 || year > 1600 || !isValidJalaaliDate(year, month, day)) return undefined
  const { gy, gm, gd } = toGregorian(year, month, day)
  return dayString(gy, gm, gd)
}
export function jalaliMonthStart(iso: string, delta = 0) {
  const [year, month] = jalali(iso).split('-').map(Number)
  const index = year * 12 + month - 1 + delta
  return gregorian(dayString(Math.floor(index / 12), index % 12 + 1, 1))!
}
export const labels: Record<string, string> = {
  PENDING: 'در انتظار تأیید', APPROVED: 'تأیید شده', REJECTED: 'رد شده', SUSPENDED: 'مسدود شده',
  SUPER_ADMIN: 'مدیر ارشد', DOCTOR: 'پزشک', RECEPTIONIST: 'پذیرش', PATIENT: 'بیمار',
  CONFIRMED: 'تأیید شده', CHECKED_IN: 'پذیرش شده', COMPLETED: 'تکمیل شده', NO_SHOW: 'عدم مراجعه',
  CANCELLED: 'لغو شده', IN_PERSON: 'حضوری', TELEPHONE: 'تلفنی', DRAFT: 'پیش‌نویس', FINALIZED: 'نهایی',
  AMENDED: 'اصلاح شده', UNPAID: 'پرداخت نشده', PARTIALLY_PAID: 'پرداخت ناقص', PAID: 'پرداخت شده',
  REFUNDED: 'بازپرداخت شده', CASH: 'نقدی', POS: 'کارتخوان', BANK_TRANSFER: 'انتقال بانکی',
  PAYMENT: 'پرداخت', REFUND: 'بازپرداخت', PURCHASE: 'ورود موجودی', ADJUSTMENT: 'اصلاح موجودی',
  DISPENSE: 'تحویل دارو', DAMAVI: 'دموی', SAFRAVI: 'صفراوی', BALGHAMI: 'بلغمی', SODAVI: 'سوداوی',
  DIETARY_RESTRICTION: 'پرهیزات غذایی', DIETARY_RECOMMENDATION: 'توصیه‌های غذایی', LIFESTYLE: 'تدابیر سبک زندگی',
  single: 'مجرد', married: 'متأهل', unspecified: 'نامشخص', A4: 'A4', A5: 'A5',
}
export const label = (value?: string | null) => value ? labels[value] || value : '—'
export const weekdays = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']

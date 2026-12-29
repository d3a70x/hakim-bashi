import createClient from 'openapi-fetch'
import type { components, paths } from './openapi'
import { apiPrefix } from './config'

export type Schema<Key extends keyof components['schemas']> = components['schemas'][Key]
type Role = 'SUPER_ADMIN' | 'DOCTOR' | 'RECEPTIONIST' | 'PATIENT'
export type Identity = { id: number; role: Role }
type TokenPair = Schema<'TokenPair'>
type Problem = { detail?: string; code?: string; errors?: { location?: (string | number)[]; code?: string }[] }

const messages: Record<string, string> = {
  'Move the medications to another category before deleting it.': 'این دسته‌بندی دارو دارد. ابتدا داروها را به دستهٔ دیگری منتقل کنید.',
  'Medication category already exists.': 'دسته‌بندی با این نام وجود دارد.',
  'Category name cannot be blank.': 'نام دسته‌بندی نباید خالی باشد.',
  'Invalid credentials.': 'اطلاعات ورود صحیح نیست.',
  'This account is awaiting approval.': 'حساب شما در انتظار تأیید مطب است.',
  'This account cannot sign in.': 'ورود با این حساب امکان‌پذیر نیست. برای پیگیری با مطب تماس بگیرید.',
  'A matching patient record already exists.': 'پرونده‌ای با مشخصات مشابه وجود دارد.',
  'The appointment time is no longer available.': 'این ساعت دیگر آزاد نیست. ساعت دیگری انتخاب کنید.',
  'No active medical record is linked to this account.': 'هنوز پروندهٔ فعالی به حساب شما متصل نشده است.',
  'The verification code is invalid or expired.': 'کد تأیید اشتباه است یا اعتبار آن پایان یافته است.',
  'Wait before requesting another verification code.': 'برای ارسال دوبارهٔ کد کمی صبر کنید.',
  'ارسال پیامک ممکن نشد. دوباره تلاش کنید.': 'ارسال پیامک ممکن نشد. دوباره تلاش کنید.',
  'An account already exists for this mobile number.': 'برای این شماره قبلاً حساب ساخته شده است.',
  'Current password is incorrect.': 'رمز عبور فعلی درست نیست.',
  'New password must be different.': 'رمز جدید باید با رمز فعلی متفاوت باشد.',
  'An account already uses this mobile number.': 'این شماره در حساب دیگری ثبت شده است.',
  'The appointment is inside the clinic cancellation window.': 'مهلت لغو این مشاوره گذشته است.',
  'The appointment is inside the clinic rescheduling window.': 'مهلت جابه‌جایی این مشاوره گذشته است.',
  'The invoice must be fully paid before dispensing.': 'پیش از تحویل دارو، صورتحساب را کامل پرداخت کنید.',
  'Payment cannot exceed the remaining invoice balance.': 'مبلغ پرداخت نباید بیشتر از ماندهٔ صورتحساب باشد.',
  'Shop category already exists.': 'دسته‌بندی با این نام وجود دارد.',
  'Category contains products.': 'ابتدا محصولات این دسته‌بندی را منتقل یا حذف کنید.',
  'Stock must remain between zero and one billion.': 'موجودی باید بین صفر و یک میلیارد باشد.',
  'Product is unavailable or has insufficient stock.': 'یکی از محصولات غیرفعال است یا موجودی کافی ندارد.',
  'Order is already paid or shipped.': 'پرداخت این سفارش قبلاً ثبت شده است.',
  'Only paid orders can be shipped.': 'تأیید ارسال فقط برای سفارش پرداخت‌شده امکان‌پذیر است.',
  'A rejection reason is required.': 'دلیل رد درخواست را وارد کنید.',
}
const statuses: Record<number, string> = {
  401: 'برای ادامه دوباره وارد شوید.', 403: 'مجوز انجام این کار را ندارید.',
  404: 'اطلاعات درخواستی پیدا نشد.', 409: 'وضعیت اطلاعات تغییر کرده است. صفحه را بررسی و دوباره تلاش کنید.',
  413: 'حجم تصویر بیش از حد مجاز است.',
  422: 'اطلاعات واردشده را بررسی کنید.', 429: 'لطفاً کمی صبر کنید و دوباره تلاش کنید.',
}
export class ApiError extends Error {
  constructor(public status: number, public problem: Problem) {
    super((problem.detail && messages[problem.detail]) || statuses[status] ||
      (status ? 'در انجام درخواست مشکلی پیش آمد.' : 'ارتباط با مطب برقرار نشد. اتصال خود را بررسی کنید.'))
  }
}
function problemOf(value: unknown): Problem {
  return typeof value === 'object' && value !== null ? value as Problem : {}
}
export async function result<T>(promise: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  const { data, error, response } = await promise
  if (!response.ok) throw new ApiError(response.status, problemOf(error))
  return data as T
}

const storageKey = 'hakim.refresh'
const listeners = new Set<() => void>()
let access: string | null = null
let identity: Identity | null = null
let generation = 0
let refreshing: Promise<boolean> | undefined

function storedRefresh() {
  try { return sessionStorage.getItem(storageKey) } catch { return null }
}
function storeRefresh(value: string | null) {
  try {
    if (value) sessionStorage.setItem(storageKey, value)
    else sessionStorage.removeItem(storageKey)
  } catch { /* The active tab can still use its in-memory session. */ }
}
let refresh = storedRefresh()
function publish(value: Identity | null) {
  identity = value
  listeners.forEach((listener) => listener())
}
function identityFrom(token: string): Identity {
  const payload: { sub?: string; role?: Role } = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')))
  const id = Number(payload.sub)
  if (!Number.isSafeInteger(id) || id < 1 ||
      !payload.role || !['SUPER_ADMIN', 'DOCTOR', 'RECEPTIONIST', 'PATIENT'].includes(payload.role)) {
    throw new ApiError(401, {})
  }
  return { id, role: payload.role }
}
function remember(pair: TokenPair) {
  const next = identityFrom(pair.access_token)
  access = pair.access_token
  refresh = pair.refresh_token
  storeRefresh(refresh)
  if (identity?.id !== next.id || identity?.role !== next.role) publish(next)
}
function forget() {
  generation += 1
  access = refresh = null
  storeRefresh(null)
  publish(null)
}
export const session = {
  get: () => identity,
  subscribe(listener: () => void) { listeners.add(listener); return () => { listeners.delete(listener) } },
  async login(pair: TokenPair) { generation += 1; remember(pair) },
  async restore() { if (refresh) await renew() },
  async logout() {
    try {
      if (refresh && access) await result(api.POST('/api/v1/auth/logout', { body: { refresh_token: refresh } }))
    } finally { forget() }
  },
}
const anonymous = new Set(['/auth/admin/login', '/auth/patients/login', '/auth/patients/register',
  '/auth/patients/register/request', '/auth/recovery/request', '/auth/recovery/complete', '/shop/orders/verify/request'])
function renew() {
  if (refreshing) return refreshing
  const token = refresh
  const version = generation
  if (!token) return Promise.resolve(false)
  refreshing = (async () => {
    try {
      const response = await fetch(`${apiPrefix}/auth/refresh`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: token }), cache: 'no-store',
      })
      if (version !== generation) return false
      if (response.ok) { remember(await response.json() as TokenPair); return true }
      if ([401, 403, 422].includes(response.status)) forget()
      return false
    } catch { return false }
    finally { refreshing = undefined }
  })()
  return refreshing
}

async function transport(input: Request) {
  const url = new URL(input.url)
  const suffix = url.pathname.slice('/api/v1'.length)
  let request = input
  if (apiPrefix !== '/api/v1') {
    url.pathname = apiPrefix + suffix
    request = new Request(url, {
      method: input.method,
      headers: input.headers,
      body: input.body ? await input.arrayBuffer() : undefined,
      cache: input.cache,
      credentials: input.credentials,
      signal: input.signal,
    })
  }
  const retry = request.clone()
  const token = access
  const version = generation
  const protectedEndpoint = !anonymous.has(suffix)
  if (token && protectedEndpoint) request.headers.set('Authorization', `Bearer ${token}`)
  try {
    const response = await fetch(request)
    if (response.status !== 401 || !protectedEndpoint || suffix === '/auth/logout' || !token || version !== generation) return response
    if ((!access || access === token) && !await renew()) return response
    if (generation !== version || !access) return response
    retry.headers.set('Authorization', `Bearer ${access}`)
    return await fetch(retry)
  } catch (error) {
    if (request.signal.aborted) throw error
    throw new ApiError(0, {})
  }
}

export const api = createClient<paths>({ baseUrl: window.location.origin, fetch: transport, cache: 'no-store' })

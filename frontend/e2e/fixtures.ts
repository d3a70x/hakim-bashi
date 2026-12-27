import { expect, type APIRequestContext, type Page } from '@playwright/test'
import { randomInt } from 'node:crypto'

export const password = 'fictional-test-2026'
export const adminName = process.env.E2E_ADMIN_USERNAME || 'qa-admin'
export const adminPassword = process.env.E2E_ADMIN_PASSWORD || password
const prefix = '/api/v1'
const fixtureApi = process.env.E2E_BACKEND_URL || 'http://127.0.0.1:58401'
export const phone = () => `091${randomInt(10_000_000, 99_999_999)}`
export const tag = () => randomInt(100_000, 999_999).toString()
let cachedStaffToken: string | undefined

export async function call<T>(request: APIRequestContext, method: string, endpoint: string, data?: unknown, token?: string) {
  const response = await request.fetch(fixtureApi + prefix + endpoint, { method, data, headers: token ? { Authorization: `Bearer ${token}` } : undefined })
  expect(response.ok(), `${method} ${endpoint} returned ${response.status()} ${response.ok() ? '' : await response.text()}`).toBeTruthy()
  return response.status() === 204 ? undefined as T : await response.json() as T
}
export const staffToken = async (request: APIRequestContext) => {
  cachedStaffToken ??= (await call<{ access_token: string }>(request, 'POST', '/auth/admin/login', { username: adminName, password: adminPassword })).access_token
  return cachedStaffToken
}
export async function login(page: Page, mode: 'admin' | 'patient', identity?: string, next?: string) {
  await page.goto(mode === 'admin' ? '/admin/login' : '/login')
  await page.getByLabel(mode === 'admin' ? 'نام کاربری' : 'شماره تلفن همراه').fill(identity ?? adminName)
  await page.getByLabel('رمز عبور', { exact: true }).fill(mode === 'admin' && !identity ? adminPassword : password)
  await page.getByRole('button', { name: 'ورود', exact: true }).click()
  if (next !== '') await expect(page).toHaveURL(new RegExp(next ?? (mode === 'admin' ? '/admin/dashboard' : '/patient/dashboard')))
}
export async function seededPatient(request: APIRequestContext, token: string) {
  const mobile = phone()
  const last = `نمونه ${tag()}`
  const body = { first_name: 'بیمار', last_name: last, mobile, birth_date: '1997-08-21', marital_status: 'single' }
  const account = await call<{ user: { id: number } }>(request, 'POST', '/auth/patients/register', { first_name: body.first_name, last_name: body.last_name, mobile, password, password_confirmation: password })
  await call(request, 'POST', `/patients/accounts/${account.user.id}/approve`, undefined, token)
  const record = await call<{ id: number }>(request, 'POST', '/patients', body, token)
  await call(request, 'POST', `/patients/${record.id}/link-account`, { account_id: account.user.id }, token)
  return { mobile, id: record.id, last }
}
export async function seededDoctor(request: APIRequestContext, token: string) {
  return call<{ id: number }>(request, 'POST', '/admin/staff', {
    username: `qa-doctor-${tag()}`, first_name: 'پزشک', last_name: `آزمایشی ${tag()}`, role: 'DOCTOR', password,
  }, token)
}
export async function screenshot(page: Page, name: string) {
  const directory = process.env.E2E_SCREENSHOTS
  if (directory) {
    await page.locator('h1').first().waitFor({ state: 'visible' })
    await page.evaluate(async () => { await document.fonts.ready })
    await page.screenshot({ path: `${directory}/${name}.png`, fullPage: true, animations: 'disabled' })
  }
}

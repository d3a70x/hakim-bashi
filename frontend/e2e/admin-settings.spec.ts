import { expect, test } from '@playwright/test'
import { call, login, password, phone, screenshot, staffToken, tag } from './fixtures'

test.afterEach(async ({ request }) => {
  await call(request, 'PATCH', '/admin/settings', { document_paper_size: 'A4' }, await staffToken(request))
})

test('updates clinic settings, changes PDF paper size and adds a receptionist', async ({ page }) => {
  const username = `qa-reception-${tag()}`
  await login(page, 'admin')
  await page.goto('/admin/settings')
  await expect(page.getByRole('heading', { name: 'تنظیمات مطب' })).toBeVisible()
  await page.getByLabel('اندازهٔ چاپ').selectOption('A5')
  page.on('dialog', (dialog) => void dialog.accept())
  await page.getByRole('button', { name: 'ذخیره', exact: true }).click()
  await expect(page.getByRole('status')).toHaveText('تنظیمات ذخیره شد.')
  await screenshot(page, '26-clinic-settings')

  await page.goto('/admin/settings/staff')
  await expect(page.getByRole('heading', { name: 'کارکنان و نقش‌ها' })).toBeVisible()
  await page.getByLabel('نام', { exact: true }).fill('پذیرش')
  await page.getByLabel('نام خانوادگی').fill(`آزمایشی ${tag()}`)
  await page.getByLabel('نام کاربری').fill(username)
  await page.getByLabel('تلفن همراه').fill(phone())
  await page.getByLabel('رمز عبور').fill(password)
  await page.getByLabel('نقش').selectOption('RECEPTIONIST')
  await page.getByRole('button', { name: 'ثبت کارمند', exact: true }).click()
  await expect(page.getByRole('status')).toHaveText('کارمند ثبت شد.')
  await expect(page.getByRole('row').filter({ hasText: username })).toContainText('پذیرش')
  await screenshot(page, '27-staff')

})

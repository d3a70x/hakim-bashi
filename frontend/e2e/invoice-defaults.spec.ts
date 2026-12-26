import { expect, test } from '@playwright/test'

test('prefills the clinic fee and submits an edited amount', async ({ page }) => {
  const token = `x.${Buffer.from(JSON.stringify({ sub: '1', role: 'SUPER_ADMIN' })).toString('base64url')}.x`
  await page.addInitScript(() => sessionStorage.setItem('hakim.refresh', 'test-refresh'))
  await page.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    const body = path.endsWith('/auth/refresh') ? { access_token: token, refresh_token: 'test-refresh' }
      : path.endsWith('/invoice-defaults') ? { consultation_fee: 250000 }
      : path.endsWith('/billing/invoices') && route.request().method() === 'POST' ? { id: 5 }
      : []
    await route.fulfill({ json: body })
  })
  await page.goto('/admin/invoices?prescription=7')
  const fee = page.getByLabel('هزینهٔ ویزیت (تومان)')
  await expect(fee).toHaveValue('250 000')
  await fee.fill('300000')
  const submitted = page.waitForRequest((request) => request.url().endsWith('/billing/invoices') && request.method() === 'POST')
  await page.getByRole('button', { name: 'ایجاد صورتحساب' }).click()
  expect((await submitted).postDataJSON()).toMatchObject({ prescription_id: 7, consultation_fee: 300000 })
})

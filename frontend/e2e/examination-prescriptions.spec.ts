import { expect, test } from '@playwright/test'

test('shows prescriptions inside their examination only', async ({ page }) => {
  const token = `x.${Buffer.from(JSON.stringify({ sub: '1', role: 'SUPER_ADMIN' })).toString('base64url')}.x`
  await page.addInitScript(() => sessionStorage.setItem('hakim.refresh', 'test-refresh'))
  const exam = {
    id: 7, patient_id: 4, patient_name: 'مراجع نمونه', visit_at: '2026-12-26T10:00:00Z',
    visit_type: 'IN_PERSON', status: 'FINALIZED', conditions: [], symptoms: [], treatment_recommendations: [],
  }
  await page.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    const body = path.endsWith('/auth/refresh') ? { access_token: token, refresh_token: 'test-refresh' }
      : path.endsWith('/prescriptions') && route.request().method() === 'POST' ? { id: 9 }
      : path.endsWith('/prescriptions/9') ? { id: 9, examination_id: 7, status: 'DRAFT', created_at: exam.visit_at, items: [] }
      : path.endsWith('/examinations/7') ? exam
      : path.endsWith('/examinations') ? [exam]
      : path.endsWith('/patients/4') ? { first_name: 'مراجع', last_name: 'نمونه', record_number: 'R4' }
      : path.endsWith('/prescriptions') ? [{ id: 9, created_at: exam.visit_at, status: 'DRAFT',
        items: [{ id: 1, medication_name: 'داروی نمونه', quantity: 2, dosage: 'یک واحد', frequency: 'روزانه' }] }]
      : []
    await route.fulfill({ json: body })
  })
  await page.goto('/admin/examinations')
  await expect(page.getByRole('heading', { name: 'معاینه و صدور نسخه' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'نسخه‌ها', exact: true })).toHaveCount(0)
  await page.getByRole('link', { name: 'مشاهدهٔ معاینه' }).click()
  await expect(page.getByRole('heading', { name: 'نسخه‌های این معاینه' })).toBeVisible()
  await expect(page.getByText('داروی نمونه')).toBeVisible()
  await expect(page.getByRole('link', { name: 'مشاهده و مدیریت نسخه' })).toHaveAttribute('href', '/admin/prescriptions/9')
  const created = page.waitForRequest((request) => request.url().endsWith('/api/v1/prescriptions') && request.method() === 'POST')
  await page.getByRole('button', { name: 'ایجاد نسخه' }).click()
  expect((await created).postDataJSON()).toEqual({ examination_id: 7 })
  await expect(page).toHaveURL(/\/admin\/prescriptions\/9$/)
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.getByRole('heading', { name: 'افزودن دارو' })).toBeVisible()
})

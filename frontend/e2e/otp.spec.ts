import { expect, test } from '@playwright/test'

const mobile = '09123456789'

test('registers with a pasted code and keeps form values when editing the number', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 760 })
  await page.clock.install()
  let sends = 0
  await page.route('**/api/v1/auth/patients/register/request', async (route) => {
    sends += 1
    expect(route.request().postDataJSON()).toEqual({ mobile })
    await route.fulfill({ status: 202, json: {} })
  })
  await page.route('**/api/v1/auth/patients/register', async (route) => {
    const body = route.request().postDataJSON()
    if (body.code !== '012345') {
      await route.fulfill({ status: 401, json: { detail: 'The verification code is invalid or expired.' } })
      return
    }
    expect(body.first_name).toBe('علی')
    await route.fulfill({ status: 201, json: { user: { status: 'PENDING' } } })
  })
  await page.goto('/register')
  await page.getByLabel('نام', { exact: true }).fill('علی')
  await page.getByLabel('نام خانوادگی').fill('آزمایشی')
  await page.getByLabel('شماره تلفن همراه').fill(mobile)
  await page.getByLabel('رمز عبور', { exact: true }).fill('test')
  await page.getByLabel('تکرار رمز عبور').fill('test')
  await page.getByRole('button', { name: 'دریافت کد تأیید' }).click()
  const code = page.getByLabel('کد تأیید', { exact: true })
  await expect(code).toBeFocused()
  await expect(page.getByText('ارسال دوباره تا')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
  await page.getByRole('button', { name: 'ویرایش شماره' }).click()
  await expect(page.getByLabel('نام', { exact: true })).toHaveValue('علی')
  await page.getByRole('button', { name: 'دریافت کد تأیید' }).click()
  expect(sends).toBe(1)
  await code.fill('111111')
  await page.getByRole('button', { name: 'تأیید و ثبت‌نام' }).click()
  await expect(page.getByRole('alert')).toContainText('کد تأیید اشتباه است')
  await page.clock.fastForward(61_000)
  await page.getByRole('button', { name: 'ارسال دوباره کد' }).click()
  await expect(page.getByRole('status')).toContainText('کد جدید ارسال شد')
  await expect(code).toHaveValue('')
  expect(sends).toBe(2)
  await page.keyboard.insertText('۰۱۲ ۳۴۵')
  await expect(code).toHaveValue('012345')
  await code.press('Enter')
  await expect(page).toHaveURL(/\/registration-status$/)
})

test('recovers the password with the verification panel', async ({ page }) => {
  await page.route('**/api/v1/auth/recovery/request', (route) => route.fulfill({ status: 202, json: {} }))
  await page.route('**/api/v1/auth/recovery/complete', async (route) => {
    expect(route.request().postDataJSON()).toEqual({ mobile, code: '012345', new_password: 'password-for-test' })
    await route.fulfill({ status: 204 })
  })
  await page.goto('/forgot-password')
  await page.getByLabel('شماره تلفن همراه').fill(mobile)
  await page.getByRole('button', { name: 'دریافت کد تأیید' }).click()
  await expect(page).toHaveURL(/\/reset-password$/)
  await page.getByRole('button', { name: 'ویرایش شماره' }).click()
  await expect(page.getByLabel('شماره تلفن همراه')).toHaveValue(mobile)
  await page.getByRole('button', { name: 'دریافت کد تأیید' }).click()
  await page.getByLabel('کد تأیید', { exact: true }).fill('٠١٢٣٤٥')
  await page.getByLabel('رمز عبور', { exact: true }).fill('password-for-test')
  await page.getByRole('button', { name: 'ثبت رمز جدید' }).click()
  await expect(page).toHaveURL(/\/login$/)
})

test('verifies a guest checkout without losing the shipping details', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  const category = { id: 1, name: 'عسل', active: true }
  await page.route('**/api/v1/shop/categories', (route) => route.fulfill({ json: [category] }))
  await page.route('**/api/v1/shop/products?*', (route) => route.fulfill({ json: {
    items: [{ id: 1, name: 'عسل', category, stock: 5, size: '۱ کیلوگرم', description: '', price: 120000, image_url: '' }],
    total: 1,
  } }))
  await page.route('**/api/v1/shop/orders/verify/request', (route) => route.fulfill({ status: 202, json: {} }))
  await page.route('**/api/v1/shop/orders', async (route) => {
    expect(route.request().postDataJSON()).toMatchObject({ phone: mobile, address: 'تهران', code: '012345' })
    expect(route.request().headers()['idempotency-key']).toBeTruthy()
    await route.fulfill({ status: 201, json: { id: 1, total: 120000 } })
  })
  await page.goto('/shop')
  await page.getByRole('button', { name: 'افزودن عسل به سبد' }).click()
  await page.goto('/shop/checkout')
  await page.getByLabel('نام', { exact: true }).fill('علی')
  await page.getByLabel('نام خانوادگی').fill('آزمایشی')
  await page.getByLabel('شماره تماس').fill(mobile)
  await page.getByLabel('نشانی کامل ارسال').fill('تهران')
  await page.getByRole('button', { name: 'دریافت کد تأیید' }).click()
  await page.getByRole('button', { name: 'ویرایش شماره' }).click()
  await expect(page.getByLabel('نشانی کامل ارسال')).toHaveValue('تهران')
  await page.getByRole('button', { name: 'دریافت کد تأیید' }).click()
  await page.getByLabel('کد تأیید', { exact: true }).fill('012345')
  await page.getByRole('button', { name: 'تأیید و ادامه خرید' }).click()
  await expect(page.getByRole('heading', { name: 'سفارش ثبت شد' })).toBeVisible()
})

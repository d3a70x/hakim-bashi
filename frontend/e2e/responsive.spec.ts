import { expect, test } from '@playwright/test'
import { login, screenshot } from './fixtures'

test('RTL layouts fit each requested viewport and keep screen navigation reachable', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (error) => errors.push(error.message))
  await login(page, 'admin')
  for (const width of [360, 390, 768, 1280, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    await expect(page.locator('html')).toHaveAttribute('lang', 'fa')
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
    if (width <= 900) {
      await page.getByRole('button', { name: 'باز کردن منوی مدیریت' }).click()
      await expect(page.getByRole('dialog').getByRole('link', { name: 'لیست بیماران', exact: true })).toBeVisible()
      await page.keyboard.press('Escape')
    }
    await screenshot(page, `25-dashboard-${width}`)
  }
  expect(errors).toEqual([])
})

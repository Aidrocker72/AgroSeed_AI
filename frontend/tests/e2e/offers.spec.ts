import { test, expect } from '@playwright/test'

test('preview, save, compare whole packs and reject duplicates', async ({ page }) => {
  await page.goto('/register')
  await page.locator('#name').fill('Хозяйство')
  await page.locator('#email').fill('farm@example.org')
  await page.locator('#password').fill('test-password')
  await page.locator('#confirmPassword').fill('test-password')
  await page.locator('button[type=submit]').click()
  await expect(page).toHaveURL('/login')
  await page.locator('#email').fill('farm@example.org')
  await page.locator('#password').fill('test-password')
  await page.locator('button[type=submit]').click()
  await expect(page).toHaveURL('/offers')
  await page.getByText('Импорт из файла').click()
  const template = await page.request.get('/offers-template.csv')
  expect(template.ok()).toBeTruthy()
  const file = {
    name: 'seed.csv', mimeType: 'text/csv',
    buffer: Buffer.from((await template.text()).trimEnd() +
      '\nСоя;Альфа;01.05.2026;25;3500\nСоя;Бета;01.05.2026;40;5200\nСоя;Гамма;01.05.2026;0;900'),
  }
  const input = page.locator('input[type=file]')
  await input.setInputFiles(file)
  await expect(page.getByText('К добавлению 2')).toBeVisible()
  await expect(page.getByText(/Строка 4 — Вес/)).toBeVisible()
  await page.getByText('Отменить').click()
  await expect(page.locator('tbody tr')).toHaveCount(0)
  await input.setInputFiles(file)
  await page.getByText('Добавить в прайсы (2)').click()
  await expect(page.getByText(/Добавлено предложений — 2/)).toBeVisible()
  await expect(page.locator('tbody tr').first()).toContainText('Бета')
  await page.getByLabel('Нужно закупить').fill('50')
  await expect(page.locator('tbody tr').first()).toContainText('Альфа')
  await expect(page.locator('.estimate')).toContainText('7 000,00')
  await expect(page.locator('.estimate')).toContainText('3 400,00')
  await input.setInputFiles(file)
  await expect(page.getByText('Повторы 2')).toBeVisible()
  await expect(page.getByText('Добавить в прайсы (0)')).toBeDisabled()
  await page.reload()
  await expect(page.locator('tbody tr')).toHaveCount(2)
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})

import { test, expect } from '@playwright/test'

const api = 'http://127.0.0.1:31876/api/v1'
const password = 'playwright-test-only'

test('owner can manage subscriptions and clients cannot enter the panel', async ({page,request}) => {
  const issues:string[] = []
  page.on('pageerror', e => issues.push(e.message))
  page.on('console', msg => { if (/hydration/i.test(msg.text())) issues.push(msg.text()) })
  const capture = async (name:string) => {
    if (!process.env.PREVIEW_DIR) return
    await page.evaluate(() => document.fonts.ready)
    await page.screenshot({path:process.env.PREVIEW_DIR + '/' + name + '.png', animations:'disabled'})
  }
  await page.setViewportSize({width:1440,height:940})
  const clients = [
    ['Волжское поле', 'volga'], ['Агрофирма Рассвет', 'rassvet'], ['Нива', 'niva'],
    ['Северные земли', 'north'], ['Золотой колос', 'kolos'], ['Хозяйство Луговое', 'lug'],
  ]
  for (const [company_name, alias] of clients) {
    const data = {company_name, email:alias+'@example.org',password}
    expect((await request.post(api + '/auth/register',{data})).ok()).toBeTruthy()
    if (alias === 'lug') {
      const session = await request.post(api + '/auth/login',{data})
      const token = (await session.json()).access_token
      const offers = Array.from({length:12},(_,i) => ({
        product:'Соя', supplier:'Поставщик '+i, weight_kg:25, price_rub:3500+i, offered_on:'2026-03-01',
      }))
      expect((await request.post(api + '/offers/import',{headers:{Authorization:'Bearer '+token},data:{offers}})).ok()).toBeTruthy()
    }
  }
  async function login(email:string) {
    await page.goto('/login')
    await page.fill('#email', email)
    await page.fill('#password', password)
    await page.locator('button[type=submit]').click()
  }
  await login('owner@example.test')
  await expect(page).toHaveURL('/admin')
  const client = page.locator('button.client').filter({hasText:'Хозяйство Луговое'})
  await expect(client).toContainText('12')
  await page.reload()
  await expect(client).toBeVisible()
  await page.getByRole('searchbox').fill('lug@')
  await expect(page.locator('button.client')).toHaveCount(1)
  await client.click()
  const modal = page.getByRole('dialog')
  await modal.getByText('Продлить пробный срок').click()
  await modal.getByText('Назад').click()
  await modal.getByText('Оформить подписку').click()
  await modal.getByText('90 дн.').click()
  await capture('admin-renew')
  await modal.getByText('Подтвердить').click()
  await expect(client.locator('.tag')).toHaveText('Подписка')
  await page.getByRole('searchbox').clear()
  const other = page.locator('button.client').filter({hasText:'Нива'})
  await other.click()
  await modal.getByText('Только просмотр').click()
  await modal.getByText('Подтвердить').click()
  await expect(other.locator('.tag')).toHaveText('Только просмотр')
  await page.getByRole('button',{name:/Все компании/}).click()
  await expect(client).toBeEnabled()
  await capture('admin')
  await page.locator('.stats').getByRole('button',{name:/Подписка/}).click()
  await expect(page.locator('button.client')).toHaveCount(1)
  await client.click()
  await modal.getByText('Журнал доступа').click()
  await expect(modal).toContainText('+90 дн.')
  await page.keyboard.press('Escape')
  await expect(modal).not.toBeVisible(); await page.getByRole('link',{name:'Журнал доступа'}).click()
  await expect(page.locator('article')).toHaveCount(2)
  await capture('admin-history')
  await page.getByRole('link',{name:'Компании'}).first().click()
  await expect(other).toBeVisible()
  await page.setViewportSize({width:390,height:844})
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await capture('admin-mobile')
  await other.click()
  await modal.getByText('Снять ограничение').click()
  await modal.getByText('Подтвердить').click()
  await expect(other.locator('.tag')).toHaveText('Пробный')
  await page.getByLabel('Открыть меню').click()
  await page.getByLabel('Выйти').click()
  await expect(page).toHaveURL('/login')
  await login('lug@example.org')
  await expect(page).toHaveURL('/offers')
  await page.goto('/admin')
  await expect(page).toHaveURL('/offers')
  await expect(page.locator('button.client')).toHaveCount(0)
  expect(issues).toEqual([])
})

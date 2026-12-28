import { test, expect } from '@playwright/test'

test('company prices, analytics, responsive navigation and access', async ({ page, request }) => {
  const errors: string[] = []
  page.on('pageerror', e => errors.push(e.message))
  const capture = async (name:string) => {
    if (!process.env.PREVIEW_DIR) return
    await page.evaluate(() => document.fonts.ready)
    await page.screenshot({path: process.env.PREVIEW_DIR + '/' + name + '.png', fullPage:true, animations:'disabled'})
  }
  const checkWidth = async () => {
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(page.viewportSize()!.width)
  }
  await page.setViewportSize({width:1440,height:940})
  await page.goto('/')
  await capture('home')
  await page.getByText('Войти').click()
  await expect(page).toHaveURL('/login')
  await capture('login')
  const api = 'http://127.0.0.1:31876/api/v1'
  const data = { email:'demo@example.org', password:'temporary-pass', company_name:'Агро Поле' }
  expect((await request.post(api + '/auth/register', {data})).ok()).toBeTruthy()
  await page.fill('#email', data.email)
  await page.fill('#password', data.password)
  await page.locator('button[type=submit]').click()
  await expect(page.getByText('Пока нет предложений')).toBeVisible()
  await capture('empty')
  await page.getByText('Добавить цену').click()
  await page.getByLabel('Культура и сорт').fill('Пшеница, Тимирязевка')
  await page.getByLabel('Поставщик', {exact:true}).fill('АгроСемена')
  await page.getByLabel('Дата цены').fill('2026-03-01')
  await page.getByLabel('Вес упаковки, кг').fill('25')
  await page.getByLabel('Цена упаковки, ₽').fill('3500')
  await page.getByText('Сохранить').click()
  await expect(page.locator('tbody tr')).toHaveCount(1)
  await page.getByText('Импорт из файла').click()
  const csv = ['Культура и сорт;Поставщик;Дата цены;Вес, кг;Цена упаковки, ₽']
  for (const [i, price] of [3450,3375,3475,3275,3325,3225,3150].entries()) {
    csv.push('Пшеница, Тимирязевка;' + ['Зерно Плюс','АгроСемена','Волжские поля'][i%3] + ';' + (i*4+2) + '.03.2026;25;' + price)
  }
  csv.push('Соя, Лира;Зерно Плюс;01.03.2026;20;4200','Ячмень, Грейс;Семенной дом;05.03.2026;50;5100')
  await page.locator('input[type=file]').setInputFiles({name:'quotes.csv',mimeType:'text/csv',buffer:Buffer.from(csv.join('\n'))})
  await page.getByText('Добавить в прайсы (9)').click()
  await expect(page.getByText(/Добавлено предложений — 9/)).toBeVisible()
  await page.getByLabel('Закрыть форму').click()
  await capture('prices')
  await page.getByRole('searchbox').fill('Лира')
  await expect(page.locator('tbody tr')).toHaveCount(1)
  await page.getByText('Аналитика цен').click()
  await expect(page.locator('canvas')).toBeVisible()
  await expect(page.locator('.record')).toHaveCount(8)
  await expect.poll(() => page.locator('canvas').evaluate((canvas:HTMLCanvasElement) => {
    const { width, height } = canvas
    const pixels = canvas.getContext('2d')!.getImageData(width / 2, 0, width / 2, height).data
    return pixels.some((value, i) => i % 4 === 0 && pixels[i+1] - value > 45 && pixels[i+3] > 200)
  })).toBeTruthy()
  await capture('analytics')
  await page.getByRole('combobox', {name:'Поставщик'}).selectOption('АгроСемена')
  await expect(page.locator('.record')).toHaveCount(3)
  await page.setViewportSize({width:390,height:844})
  await checkWidth()
  await capture('mobile')
  await page.getByRole('combobox', {name:'Культура и сорт'}).selectOption('Соя, Лира')
  await expect(page.locator('.record')).toHaveCount(1)
  await expect(page.getByText('Для сравнения во времени', {exact:false})).toBeVisible()
  for (const [link, heading] of [['Прогнозы','Новый прогноз'],['Сравнение культур','Сравнение культур'],['Пробный доступ','Как продлить доступ'],['Прайсы','Прайсы поставщиков']]) {
    await page.getByLabel('Открыть меню').click()
    await page.locator('aside').getByText(link,{exact:true}).click()
    await expect(page.getByRole('heading', {name:heading, exact:true})).toBeVisible()
    await checkWidth()
  }
  await expect(page.locator('tbody tr')).toHaveCount(10)
  await capture('mobile-prices')
  await page.getByLabel('Открыть меню').click()
  await page.getByLabel('Выйти').click()
  await expect(page).toHaveURL('/login')
  await page.goto('/')
  await checkWidth()
  await capture('mobile-home')
  expect(errors).toEqual([])
})

test('demo forecast and comparison display charts and export CSV', async ({ page, request, baseURL }) => {
  const api = 'http://127.0.0.1:31876/api/v1'
  const data = { email:'forecast@example.org', password:'temporary-pass', company_name:'Агро Поле' }
  await request.post(api + '/auth/register', {data})
  const { access_token } = await (await request.post(api + '/auth/login', {data})).json()
  await page.context().addCookies([{url:baseURL!, name:'auth_token', value:access_token}])
  const forecast = {
    id:17, territory_id:1, created_at:'2026-03-01',
    raw_data:{crop_name:'Пшеница',forecast_period:7},
    ai_result:{
      model_info:{ last_known_price:15000,last_known_date:'2026-03-01' },
      forecast:Array.from({length:7},(_,i) => ({ date:'2026-03-0'+(i+2), predicted_price:15100+i*20 })),
    },
  }
  await page.route('**/forecast/run?*', route => route.fulfill({ json:forecast }))
  await page.route('**/forecast/17', route => route.fulfill({ json:forecast }))
  await page.goto('/dashboard')
  await page.locator('#territory').selectOption({index:1})
  await page.getByText('7 дней',{exact:true}).click()
  await page.getByRole('button',{name:'Создать прогноз'}).click()
  await expect(page).toHaveURL('/forecast/17')
  await expect(page.getByText('Демонстрационный прогноз.')).toBeVisible()
  await expect(page.locator('canvas')).toBeVisible()
  await expect(page.locator('.table-row')).toHaveCount(7)
  const download = page.waitForEvent('download')
  await page.getByText('Скачать CSV').click()
  expect((await download).suggestedFilename()).toContain('agroseed_demo_')
  await page.getByRole('link',{name:'Сравнение культур'}).click()
  await page.locator('select').selectOption({index:1})
  await page.getByText('7 дней',{exact:true}).click()
  await page.getByRole('button',{name:'Сравнить'}).click()
  await expect(page.locator('canvas')).toBeVisible()
  await expect(page.locator('tbody tr')).toHaveCount(3)
  const compared = page.waitForEvent('download')
  await page.getByText('Скачать CSV').click()
  expect((await compared).suggestedFilename()).toContain('agroseed_demo_compare_')
})

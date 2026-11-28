import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

async function login(page, email, password) {
  await page.goto('/')
  await page.getByLabel('Логин немесе email').fill(email)
  await page.getByLabel('Құпиясөз').fill(password)
  await page.getByRole('button', { name: 'Кіру', exact: true }).click()
}

test('student applies, administrator accepts, student sees the notification', async ({ page }) => {
  const password = process.env.DEMO_PASSWORD
  expect(password?.length).toBeGreaterThanOrEqual(12)
  const email = `e2e-${randomUUID()}@example.test`
  await page.goto('/')
  await page.getByRole('button', { name: 'Студент ретінде тіркелу' }).click()
  await page.getByLabel('Аты-жөні').fill(email)
  await page.getByLabel('Логин', { exact: true }).fill(email.split('@')[0])
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Құпиясөз').fill(password)
  await page.getByRole('button', { name: 'Тіркелу', exact: true }).click()
  const card = page.getByRole('article').filter({ hasText: 'Үстел теннисі' })
  await card.getByRole('button', { name: 'Өтініш беру' }).click()
  await expect(card.getByRole('button', { name: 'Қаралуда' })).toBeDisabled()
  await page.getByRole('button', { name: 'Шығу' }).click()
  await login(page, 'admin@example.test', password)
  await page.getByRole('button', { name: 'Өтініштер', exact: true }).click()
  const row = page.getByRole('row').filter({ hasText: email })
  await row.getByLabel('Себебі').fill('Playwright тексерісі')
  await row.getByRole('button', { name: 'Қабылдау', exact: true }).click()
  await expect(row.getByText('Қабылданды', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Шығу' }).click()
  await login(page, email, password)
  await page.getByRole('button', { name: 'Хабарламалар' }).click()
  await expect(page.getByText(/Playwright тексерісі/)).toBeVisible()
})

test('administrator creates a coach who updates their own profile and password', async ({ page }) => {
  const name = `coach-${randomUUID()}`
  const nextLogin = `${name}-new`
  await login(page, 'admin@example.test', process.env.DEMO_PASSWORD)
  await page.getByRole('button', { name: 'Жаттықтырушылар', exact: true }).click()
  await page.getByLabel('Аты-жөні').fill(name)
  await page.getByLabel('Логин', { exact: true }).fill(name)
  await page.getByLabel('Email', { exact: true }).fill(`${name}@example.test`)
  await page.getByLabel('Құпиясөз', { exact: true }).fill('1234')
  await page.getByRole('button', { name: 'Аккаунт ашу' }).click()
  await expect(page.getByRole('row').filter({ hasText: name })).toBeVisible()
  await page.getByRole('button', { name: 'Шығу' }).click()
  await login(page, name, '1234')
  await page.getByRole('button', { name: 'Профиль', exact: true }).click()
  const details = page.locator('form').filter({ has: page.getByRole('heading', { name: 'Жеке деректер' }) })
  const password = page.locator('form').filter({ has: page.getByRole('heading', { name: 'Құпиясөзді ауыстыру' }) })
  await details.getByLabel('Логин', { exact: true }).fill(nextLogin)
  await details.getByLabel('Қазіргі құпиясөз').fill('1234')
  await details.getByRole('button', { name: 'Деректерді сақтау' }).click()
  await expect(details.getByLabel('Қазіргі құпиясөз')).toHaveValue('')
  await password.getByLabel('Қазіргі құпиясөз').fill('1234')
  await password.getByLabel('Жаңа құпиясөз').fill('4321')
  await password.getByRole('button', { name: 'Құпиясөзді сақтау' }).click()
  await expect(password.getByLabel('Жаңа құпиясөз')).toHaveValue('')
  await page.getByRole('button', { name: 'Шығу' }).click()
  await login(page, nextLogin, '4321')
  await expect(page.getByRole('heading', { name: 'Топтарым' })).toBeVisible()
})

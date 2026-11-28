import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

async function login(page, email, password) {
  await page.goto('/')
  await page.getByLabel('Email').fill(email)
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

import { expect, test } from '@playwright/test'

const route = '**/api/admin/project-reports?*'
const fixture = {
  id: 'test-report', repository: 'example/testing', branch: 'main',
  start: '2026-11-22', end: '2026-11-28', generated_at: '2026-11-28T16:00:00+05:00',
  kpi: { closed: 9, open: 4, commits: 3, risks: 1 }, issue_activity: { opened: 2, closed: 1 },
  commit_daily: [{ date: '2026-11-22', count: 1 }, { date: '2026-11-23', count: 2 }],
  commit_weekly: [{ date: '2026-11-16', count: 1 }, { date: '2026-11-23', count: 2 }],
  sprint: null,
  risks: [{ number: 7, title: 'Сынақ тәуекелі', labels: ['Blocked'], updated_at: '2026-11-28T12:00:00Z',
    url: 'https://github.com/example/testing/issues/7' }],
  summary: { source: 'python', lines: ['Python сынақ қорытындысы.'], error: null },
  sources: { issues: 'https://github.com/example/testing/issues' },
}

async function login(page, email) {
  await page.goto('/')
  await page.getByLabel('Логин немесе email').fill(email)
  await page.getByLabel('Құпиясөз').fill(process.env.DEMO_PASSWORD)
  await page.getByRole('button', { name: 'Кіру', exact: true }).click()
}

test('admin can refresh the selected period, switch charts and download the snapshot', async ({ page }) => {
  const requests = []
  await page.route(route, request => {
    requests.push(new URL(request.request().url()).searchParams)
    return request.fulfill({ json: fixture })
  })
  await page.route('**/api/admin/project-reports/test-report/json', request =>
    request.fulfill({ json: { fixture: true } }))
  await page.setViewportSize({ width: 390, height: 844 })
  await login(page, 'admin@example.test')
  await page.getByRole('button', { name: 'Жобалық есептер' }).click()
  await expect(page.getByText('Аяқталған тапсырмалар').locator('..')).toContainText('9')
  await expect(page.getByText('Сынақ тәуекелі')).toBeVisible()
  await expect(page.getByText('8 бағыт · 24 жұмыс пакеті · 161 сағат толық жоспар')).toBeVisible()
  await expect(page.getByText('Кейінге қалдыру ұсынысы: 42 сағ · Бекіту күтілуде')).toBeVisible()
  await expect(page.getByText('GitHub Projects спринт деректері алынбады.')).toBeVisible()
  await expect(page.locator('.recharts-bar')).toHaveCount(2)
  await expect(page.locator('.recharts-line')).toHaveCount(1)
  await page.getByLabel('Топтау').selectOption('weekly')
  await expect(page.getByLabel('Топтау')).toHaveValue('weekly')
  await page.getByLabel('Басталу күні').fill('2026-11-22')
  await page.getByLabel('Аяқталу күні').fill('2026-11-28')
  await page.getByLabel('AI қорытындысы').check()
  await page.getByRole('button', { name: 'Есепті жаңарту' }).click()
  await expect(page.getByText('Python стандартты есебі')).toBeVisible()
  expect(requests).toHaveLength(2)
  expect(Object.fromEntries(requests[1])).toEqual({ start: '2026-11-22', end: '2026-11-28', ai: 'true' })
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'JSON жүктеу' }).click(),
  ])
  expect(download.suggestedFilename()).toBe('sport-report-2026-11-22-2026-11-28.json')
})

test('unavailable API leaves the metrics empty and student navigation hides reports', async ({ page }) => {
  await page.route(route, request => request.fulfill({ status: 502, json: { detail: 'Деректер алынбады.' } }))
  await login(page, 'admin@example.test')
  await page.getByRole('button', { name: 'Жобалық есептер' }).click()
  await expect(page.getByRole('alert')).toHaveText('Деректер алынбады.')
  await expect(page.getByText('Ашық тапсырмалар').locator('..')).toContainText('—')
  await expect(page.getByText('8 бағыт · 24 жұмыс пакеті · 161 сағат толық жоспар')).toBeVisible()
  await expect(page.getByRole('button', { name: 'PDF жүктеу' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Шығу' }).click()
  await login(page, 'student1@example.test')
  await expect(page.getByRole('heading', { name: 'Секциялар' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Жобалық есептер' })).toHaveCount(0)
})

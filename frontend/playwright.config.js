import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  use: {
    baseURL: process.env.SPORT_BASE_URL || 'http://127.0.0.1:8080',
    launchOptions: { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH },
  },
  reporter: [['list'], ['html', { open: 'never' }]],
})

import { defineConfig } from '@playwright/test'

const baseURL = 'http://127.0.0.1:31875'
const api = 'http://127.0.0.1:31876'

export default defineConfig({
  testDir: './tests/e2e',
  workers: 1,
  forbidOnly: !!process.env.CI,
  reporter: 'list',
  use: { baseURL, browserName: 'chromium' },
  webServer: [
    {
      command: 'python -m tests.e2e_server',
      cwd: '../backend-api',
      url: api + '/health',
    },
    {
      command: 'node .output/server/index.mjs',
      env: { HOST: '127.0.0.1', PORT: '31875', NUXT_PUBLIC_API_BASE_URL: api + '/api/v1' },
      url: baseURL,
    },
  ],
})

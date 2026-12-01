import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { defineConfig, devices } from '../../node_modules/@playwright/test/index.mjs';

const CHROME_BIN = [
  path.join(os.homedir(), 'Library/Caches/ms-playwright/chromium-1248/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing'),
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
].find((p) => fs.existsSync(p));
const WEBKIT_BIN = path.join(os.homedir(), 'Library/Caches/ms-playwright/webkit-2370/pw_run.sh');

const REMOTE_URL = process.env.BASE_URL || '';

export default defineConfig({
  testDir: './tests',
  testMatch: '*.spec.js',
  timeout: REMOTE_URL ? 60_000 : 45_000,
  retries: 0,
  use: {
    baseURL: REMOTE_URL || 'http://127.0.0.1:4281',
    trace: 'off',
  },
  ...(REMOTE_URL
    ? {}
    : {
        webServer: {
          command: 'node tests/serve-range.mjs . 4281',
          url: 'http://127.0.0.1:4281',
          reuseExistingServer: true,
          timeout: 15_000,
        },
      }),
  projects: [
    {
      name: 'chromium-desktop',
      use: {
        ...devices['Desktop Chrome'],
        viewport: { width: 1440, height: 900 },
        launchOptions: CHROME_BIN ? { executablePath: CHROME_BIN, args: ['--no-first-run', '--disable-sync', '--disable-background-networking'] } : { channel: 'chrome' },
      },
    },
    {
      name: 'chromium-phone',
      use: {
        ...devices['Pixel 7'],
        viewport: { width: 390, height: 844 },
        hasTouch: true,
        launchOptions: CHROME_BIN ? { executablePath: CHROME_BIN, args: ['--no-first-run', '--disable-sync', '--disable-background-networking'] } : { channel: 'chrome' },
      },
    },
    {
      name: 'webkit-iphone',
      use: {
        ...devices['iPhone 14'],
        viewport: { width: 390, height: 844 },
        hasTouch: true,
        launchOptions: fs.existsSync(WEBKIT_BIN) ? { executablePath: WEBKIT_BIN } : {},
      },
    },
  ],
});

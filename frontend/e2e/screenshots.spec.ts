import { test, expect, Page } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

/**
 * Capture the 9 canonical product screens. Writes to project-audit/screenshots/.
 * Prereqs: backend up on :8023 with seed_data.py run; frontend up on :5023.
 * Run:  npm run screenshots
 */

const OUT = path.resolve(__dirname, '../../project-audit/screenshots')
const ADMIN = { email: 'admin@investigateiq.test', password: 'Admin1234567!' }

async function login(page: Page) {
  await page.goto('/login')
  await page.fill('#login-email', ADMIN.email)
  await page.fill('#login-password', ADMIN.password)
  await Promise.all([page.waitForURL(/\/dashboard/), page.click('button[type="submit"]')])
}

async function openFirstCase(page: Page) {
  await page.goto('/cases')
  await page.waitForLoadState('networkidle')
  // First card by visible heading; click anywhere on it
  await page.locator('[role="button"]').first().click()
  await page.waitForURL(/\/cases\/[0-9a-f-]+/)
  await page.waitForLoadState('networkidle')
}

async function snap(page: Page, file: string, full = true) {
  // Let every async simulation/animation settle.
  await page.waitForTimeout(900)
  await page.screenshot({ path: path.join(OUT, file), fullPage: full })
}

test.beforeEach(async ({ page }) => {
  page.on('console', m => { if (m.type() === 'error') console.warn('CONSOLE_ERR:', m.text()) })
})

test('01 login', async ({ page }) => {
  await page.goto('/login')
  await page.waitForLoadState('networkidle')
  await snap(page, '01_login.png', false)
})

test('02 dashboard', async ({ page }) => {
  await login(page)
  await page.waitForLoadState('networkidle')
  await snap(page, '02_dashboard.png', true)
})

test('03 cases list', async ({ page }) => {
  await login(page)
  await page.goto('/cases')
  await page.waitForLoadState('networkidle')
  await snap(page, '03_cases.png', true)
})

test('04 case overview', async ({ page }) => {
  await login(page)
  await openFirstCase(page)
  await snap(page, '04_case_overview.png', true)
})

test('05 case entities (D3 graph)', async ({ page }) => {
  await login(page)
  await openFirstCase(page)
  await page.getByRole('link', { name: /entities/i }).click()
  // Wait for the graph SVG and at least one circle to exist before snapshotting
  await page.waitForSelector('svg circle')
  await snap(page, '05_case_entities.png', true)
})

test('06 case timeline', async ({ page }) => {
  await login(page)
  await openFirstCase(page)
  await page.getByRole('link', { name: /timeline/i }).click()
  await page.waitForLoadState('networkidle')
  await snap(page, '06_case_timeline.png', true)
})

test('07 case documents', async ({ page }) => {
  await login(page)
  await openFirstCase(page)
  await page.getByRole('link', { name: /documents/i }).click()
  await page.waitForLoadState('networkidle')
  await snap(page, '07_case_documents.png', true)
})

test('08 case analytics (charts)', async ({ page }) => {
  await login(page)
  await openFirstCase(page)
  await page.getByRole('link', { name: /^analytics$/i }).click()
  // Wait for at least one Recharts SVG path to render
  await page.waitForSelector('.recharts-surface')
  await snap(page, '08_case_analytics.png', true)
})

test('09 case AI corroborate', async ({ page }) => {
  await login(page)
  await openFirstCase(page)
  await page.getByRole('link', { name: /corroborate/i }).click()
  await page.waitForLoadState('networkidle')
  await snap(page, '09_case_corroborate.png', true)
})

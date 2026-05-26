/**
 * TikTok Studio Uploader — Playwright Direct
 * ==========================================
 * Reusable upload script for any TikTok account.
 *
 * Usage:
 *   NODE_PATH=/opt/hermes/node_modules \
 *   VIDEO=/path/to/video.mp4 CAPTION="Title" \
 *   node /tmp/tiktok_upload.js
 *
 * Cookie file: /tmp/tiktok_cookies_cdp.json (Playwright format)
 * Chrome: /opt/hermes/.playwright/chromium_headless_shell-1217/...
 */

const { chromium } = require('playwright');
const fs = require('fs');

const VIDEO_PATH = process.env.VIDEO || process.argv[2];
const CAPTION = process.env.CAPTION || process.argv[3];
const COOKIES_PATH = process.env.COOKIES || '/tmp/tiktok_cookies_cdp.json';
const CHROME_PATH = '/opt/hermes/.playwright/chromium_headless_shell-1217/chrome-headless-shell-linux64/chrome-headless-shell';

if (!VIDEO_PATH || !CAPTION) { console.error('Usage: VIDEO=path CAPTION="text" node upload.js'); process.exit(1); }
if (!fs.existsSync(VIDEO_PATH)) { console.error('Video not found: ' + VIDEO_PATH); process.exit(1); }
if (!fs.existsSync(COOKIES_PATH)) { console.error('Cookie file not found: ' + COOKIES_PATH); process.exit(1); }

(async () => {
  const cookies = JSON.parse(fs.readFileSync(COOKIES_PATH, 'utf8'));
  const browser = await chromium.launch({
    headless: true, executablePath: CHROME_PATH,
    args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage']
  });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 1600 },
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
  });
  await context.addCookies(cookies);
  const page = await context.newPage();

  // Step 1: Navigate to upload page
  await page.goto('https://www.tiktok.com/tiktokstudio/upload', { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForTimeout(5000);

  // Step 2: Check for login redirect
  if (page.url().includes('login') || page.url().includes('auth')) {
    console.error('Cookies expired — redirected to login'); await browser.close(); process.exit(1);
  }

  // Step 3: Upload video
  const fileInput = await page.$('input[type="file"]');
  if (!fileInput) throw new Error('No file input');
  await fileInput.setInputFiles(VIDEO_PATH);
  await page.waitForTimeout(15000);

  // Step 4: Dismiss popups
  const dismiss = async () => {
    for (const text of ['Got it', 'OK', 'Cancel', 'Close']) {
      try {
        for (const btn of await page.$$('button:has-text("' + text + '")')) {
          if (await btn.isVisible()) { await btn.click({ force: true }); await page.waitForTimeout(800); }
        }
      } catch (e) {}
    }
    await page.keyboard.press('Escape'); await page.waitForTimeout(500);
  };
  await dismiss();

  // Step 5: Set caption (first line = title)
  await page.evaluate((c) => {
    const el = document.querySelector('[contenteditable="true"]');
    if (el) { el.focus(); el.textContent = c; el.dispatchEvent(new Event('input', { bubbles: true })); }
  }, CAPTION);
  await page.waitForTimeout(2000);
  await dismiss();

  // Step 6: Click Post (retry 3x)
  let posted = false;
  for (let i = 0; i < 3 && !posted; i++) {
    await page.waitForTimeout(1000);
    posted = await page.evaluate(() => {
      for (const btn of document.querySelectorAll('button')) {
        const text = btn.textContent?.trim();
        if (text === 'Post' || text?.toLowerCase() === 'post') {
          const rect = btn.getBoundingClientRect();
          if (rect.y > 1400 || !text.includes('ost')) { btn.click(); return true; }
        }
      }
      return false;
    });
  }

  if (!posted) { await page.screenshot({ path: '/tmp/tiktok_error.png' }); await browser.close(); process.exit(1); }
  await page.waitForTimeout(30000);

  // Step 7: Verify
  const url = page.url();
  const content = await page.evaluate(() => document.body?.innerText?.substring(0, 1500) || '');
  fs.writeFileSync('/tmp/tiktok_result.json', JSON.stringify({
    success: url.includes('/content'),
    url, posted_at: new Date().toISOString()
  }));
  console.log(url.includes('/content') ? 'SUCCESS' : 'UNCERTAIN');
  await browser.close();
})().catch(e => { console.error(e.message); process.exit(1); });

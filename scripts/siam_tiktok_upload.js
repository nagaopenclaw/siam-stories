/**
 * Siam Stories TikTok Uploader v4 — stealth + headless-hardened
 * =============================================================
 * 1. Upload video
 * 2. Type caption directly (ignore popups)
 * 3. Add location
 * 4. Post
 * 5. Verify public distribution state
 *
 * Stealth: uses playwright-extra + puppeteer-extra-plugin-stealth to patch
 * navigator.webdriver, chrome.runtime, plugins, WebGL vendor, permissions, etc.
 *
 * Headless strategy: attempts --headless=new with full stealth evasion.  If the
 * caller sets SIAM_TIKTOK_HEADLESS=0 the browser runs headed (use xvfb-run on
 * headless servers).  Cookies are exported back to the result file so the Python
 * orchestrator can persist them between runs.
 */
const { chromium } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth');
const fs = require('fs');
const os = require('os');
const path = require('path');

// Register all stealth evasions (navigator.webdriver, chrome.runtime,
// navigator.plugins, WebGL vendor, permissions, iframe leaks, etc.)
chromium.use(stealth());

const TMP_ROOT = process.env.SIAM_TMP_DIR || os.tmpdir();
const INFO_PATH = process.env.SIAM_INFO_PATH || path.join(TMP_ROOT, 'siam_first_post.json');
const COOKIES_PATH = process.env.TIKTOK_COOKIES_PATH || path.join(TMP_ROOT, 'tiktok_cookies_cdp.json');
const CHROME_CANDIDATES = [
  process.env.CHROME_PATH || '',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium-browser',
  '/usr/bin/chromium',
  '/opt/google/chrome/chrome',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  '/opt/hermes/.playwright/chromium_headless_shell-1217/chrome-headless-shell-linux64/chrome-headless-shell',
].filter(Boolean);
const CHROME_PATH = CHROME_CANDIDATES.find((p) => fs.existsSync(p)) || '';
const DRY_RUN = process.argv.includes('--dry-run') || process.env.DRY_RUN === '1';
const RESULT_PATH = process.env.SIAM_RESULT_PATH || path.join(TMP_ROOT, 'siam_post_result.json');
const MIDSHOT_PATH = process.env.SIAM_MIDSHOT_PATH || path.join(TMP_ROOT, 'tiktop_mid.png');
const FINALSHOT_PATH = process.env.SIAM_FINALSHOT_PATH || path.join(TMP_ROOT, 'tiktok_final.png');
const NOFILESHOT_PATH = process.env.SIAM_NOFILESHOT_PATH || path.join(TMP_ROOT, 'tiktok_no_file_input.png');
const HEADLESS_MODE = process.env.SIAM_TIKTOK_HEADLESS !== '0';
const VERIFY_TIMEOUT_MS = Number(process.env.SIAM_TIKTOK_VERIFY_TIMEOUT_MS || 4 * 60 * 1000);
const VERIFY_REFRESH_INTERVAL_MS = Number(process.env.SIAM_TIKTOK_VERIFY_REFRESH_INTERVAL_MS || 45 * 1000);
const PRE_SCROLL_ENABLED = process.env.SIAM_TIKTOK_PRE_SCROLL !== '0';
const PRE_SCROLL_MIN_MS = Number(process.env.SIAM_TIKTOK_PRE_SCROLL_MIN_MS || 45000);
const PRE_SCROLL_MAX_MS = Number(process.env.SIAM_TIKTOK_PRE_SCROLL_MAX_MS || 90000);
const PROXY_SERVER = (process.env.SIAM_TIKTOK_PROXY_SERVER || '').trim();

if (!fs.existsSync(INFO_PATH)) {
  console.error(`Missing info file: ${INFO_PATH}`);
  process.exit(1);
}
if (!fs.existsSync(COOKIES_PATH)) {
  console.error(`Missing cookies file: ${COOKIES_PATH}`);
  process.exit(1);
}

const info = JSON.parse(fs.readFileSync(INFO_PATH, 'utf8'));
const VIDEO_PATH = info.video_path;
const TITLE = info.display_name;
const CAPTION = info.caption || '';
const LOCATION_KEYWORD = info.location_keyword || info.display_name;

if (!VIDEO_PATH || !fs.existsSync(VIDEO_PATH)) {
  console.error(`Missing or invalid video_path: ${VIDEO_PATH}`);
  process.exit(1);
}
if (!CAPTION) {
  console.error('Missing caption from Caption (Social Media)');
  process.exit(1);
}

if (DRY_RUN) {
  const result = {
    success: true,
    dry_run: true,
    infoPath: INFO_PATH,
    cookiesPath: COOKIES_PATH,
    chromePath: CHROME_PATH || '(playwright default)',
    videoPath: VIDEO_PATH,
    title: TITLE,
    caption: CAPTION,
    locationKeyword: LOCATION_KEYWORD
  };
  fs.writeFileSync(RESULT_PATH, JSON.stringify(result, null, 2));
  console.log('Dry run ok: inputs validated');
  process.exit(0);
}

async function waitForUploadInput(page) {
  const input = page.locator('input[type="file"]').first();
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      await input.waitFor({ state: 'attached', timeout: 20000 });
      return input;
    } catch (e) {
      const url = page.url();
      const bodyText = await page.evaluate(() => document.body?.innerText?.slice(0, 700) || '');
      if (url.includes('login') || url.includes('auth')) {
        throw new Error('TikTok cookies expired: upload page redirected to login');
      }
      const unavailable = bodyText.toLowerCase().includes('feature unavailable');
      console.log(`Upload input missing on attempt ${attempt}; unavailable=${unavailable}; url=${url}`);
      if (attempt < 3) {
        await page.waitForTimeout(unavailable ? 7000 : 3000);
        await page.reload({ waitUntil: 'domcontentloaded', timeout: 45000 });
        await page.waitForTimeout(5000);
        continue;
      }
      await page.screenshot({ path: NOFILESHOT_PATH, fullPage: true });
      throw new Error(`TikTok upload page has no file input. URL=${url}. Body=${bodyText.replace(/\s+/g, ' ').slice(0, 240)}`);
    }
  }
  throw new Error('TikTok upload input wait ended unexpectedly');
}

function decodeJsonOrBase64Json(text) {
  if (!text) return null;
  try { return JSON.parse(text); } catch (_) {}
  try {
    const decoded = Buffer.from(text, 'base64').toString('utf8');
    return JSON.parse(decoded);
  } catch (_) {
    return null;
  }
}

function parseProxyConfig(proxyText) {
  if (!proxyText) return null;
  try {
    const parsed = new URL(proxyText);
    const server = `${parsed.protocol}//${parsed.hostname}${parsed.port ? `:${parsed.port}` : ''}`;
    return {
      server,
      username: decodeURIComponent(parsed.username || ''),
      password: decodeURIComponent(parsed.password || '')
    };
  } catch (_) {
    return { server: proxyText };
  }
}

function randomBetween(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

async function humanPause(page, minMs, maxMs) {
  await page.waitForTimeout(randomBetween(minMs, maxMs));
}

async function simulateHumanPresence(page, minMs = 3500, maxMs = 8500, label = 'human-presence') {
  const duration = randomBetween(minMs, maxMs);
  const started = Date.now();
  const totalSec = Math.max(1, Math.round(duration / 1000));
  let nextProgressMs = 15000;
  console.log(`[status] ${label}: start (${totalSec}s target)`);
  while (Date.now() - started < duration) {
    const x = randomBetween(120, 1120);
    const y = randomBetween(160, 1450);
    await page.mouse.move(x, y, { steps: randomBetween(6, 18) });
    if (Math.random() < 0.55) {
      await page.mouse.wheel(0, randomBetween(-240, 280));
    }
    await page.waitForTimeout(randomBetween(220, 900));
    const elapsedMs = Date.now() - started;
    if (elapsedMs >= nextProgressMs) {
      const elapsedSec = Math.round(elapsedMs / 1000);
      console.log(`[status] ${label}: ${elapsedSec}s elapsed`);
      nextProgressMs += 15000;
    }
  }
  console.log(`[status] ${label}: done`);
}

async function ensureToggleOnByKeywords(page, keywords) {
  return await page.evaluate((needleList) => {
    const normalize = (text) => (text || '').toLowerCase().replace(/\s+/g, ' ').trim();
    const matchesNeedle = (text) => needleList.some((needle) => text.includes(needle));

    const toggles = Array.from(document.querySelectorAll('[role="switch"], input[type="checkbox"]'));
    let changed = 0;
    for (const toggle of toggles) {
      const wrapper = toggle.closest('label, section, div, li, article') || toggle.parentElement;
      const text = normalize(wrapper?.innerText || '');
      if (!matchesNeedle(text)) continue;

      let isOn = false;
      if (toggle.getAttribute('role') === 'switch') {
        isOn = toggle.getAttribute('aria-checked') === 'true';
      } else {
        isOn = !!toggle.checked;
      }
      if (!isOn) {
        (toggle.closest('label, button') || toggle).click();
        changed += 1;
      }
    }
    return changed;
  }, keywords.map((k) => k.toLowerCase()));
}

async function setDistributionToggles(page) {
  const duetChanged = await ensureToggleOnByKeywords(page, ['duet']);
  const stitchChanged = await ensureToggleOnByKeywords(page, ['stitch']);
  const reuseChanged = await ensureToggleOnByKeywords(page, ['reuse', 'template', 'remix']);
  const changed = duetChanged + stitchChanged + reuseChanged;
  if (changed > 0) {
    console.log(`Enabled ${changed} distribution toggles (duet/stitch/reuse).`);
    await page.waitForTimeout(1200);
  }
}

async function setVisibilityEveryone(page) {
  const visibilityButton = page.locator('button[aria-haspopup="menu"], button[aria-haspopup="listbox"], button[role="combobox"], [role="combobox"]')
    .filter({ hasText: /Everyone|Only you|Friends|Followers/i })
    .first();

  if (await visibilityButton.count()) {
    await visibilityButton.click({ force: true });
    await page.waitForTimeout(1200);
    const everyoneOption = page.locator('[role="option"], [role="menuitem"], button').filter({ hasText: /^Everyone$/i }).first();
    if (await everyoneOption.count()) {
      await everyoneOption.click({ force: true });
      await page.waitForTimeout(1200);
    }
  }

  // Fallback path for text-only UI variants.
  if (!(await page.getByText(/Everyone/i).first().count())) {
    const whoCanViewLabel = page.getByText(/Who can (watch|view)/i).first();
    if (await whoCanViewLabel.count()) {
      const container = whoCanViewLabel.locator('xpath=ancestor::*[self::section or self::div][1]');
      const combo = container.locator('button, [role="combobox"]').first();
      if (await combo.count()) {
        await combo.click({ force: true });
        await page.waitForTimeout(1200);
        const everyoneOption = page.locator('[role="option"], [role="menuitem"], button').filter({ hasText: /^Everyone$/i }).first();
        if (await everyoneOption.count()) {
          await everyoneOption.click({ force: true });
          await page.waitForTimeout(1200);
        }
      }
    }
  }

  // Final gate: if the page still clearly shows non-public setting, fail early.
  const stillNonPublic = await page.evaluate(() => {
    const text = (document.body?.innerText || '').toLowerCase();
    return text.includes('only you') || text.includes('friends') || text.includes('followers');
  });
  const hasEveryone = await page.evaluate(() => {
    const text = (document.body?.innerText || '').toLowerCase();
    return text.includes('everyone');
  });
  if (stillNonPublic && !hasEveryone) {
    throw new Error('Could not confirm TikTok visibility as Everyone/Public before posting');
  }
}

function getItemState(managedItems, itemId) {
  if (!itemId) return null;
  const meta = managedItems.get(String(itemId));
  if (!meta) return null;
  return {
    raw: meta,
    status: Number(meta.status ?? -1),
    visibility: Number(meta.visibility ?? -1)
  };
}

async function refreshContentList(page) {
  const contentUrl = 'https://www.tiktok.com/tiktokstudio/content';
  if (!page.url().includes('/tiktokstudio/content')) {
    await page.goto(contentUrl, { waitUntil: 'domcontentloaded', timeout: 45000 });
  } else {
    await page.reload({ waitUntil: 'domcontentloaded', timeout: 45000 });
  }
  await page.waitForTimeout(3500);
}

async function waitForPublicState(page, managedItems, itemId, timeoutMs = 60000) {
  const started = Date.now();
  let lastState = null;
  let nextRefreshAt = started + VERIFY_REFRESH_INTERVAL_MS;
  console.log(`[status] verification: waiting for status=102 visibility=1 (timeout ${Math.round(timeoutMs / 1000)}s)`);
  while (Date.now() - started < timeoutMs) {
    const state = getItemState(managedItems, itemId);
    if (state) {
      lastState = state;
      console.log(`[status] verification: observed status=${state.status} visibility=${state.visibility}`);
      if (state.status === 102 && state.visibility === 1) {
        return { ok: true, state };
      }
    }
    if (Date.now() >= nextRefreshAt) {
      console.log('[status] verification: refreshing content list');
      await refreshContentList(page);
      nextRefreshAt = Date.now() + VERIFY_REFRESH_INTERVAL_MS;
    } else {
      await page.waitForTimeout(3000);
    }
  }
  return { ok: false, state: lastState };
}

async function tryRepairVisibilityOnContentPage(page, itemId, captionText) {
  const snippet = (captionText || '').trim().slice(0, 36);
  await refreshContentList(page);

  let openedPrivacy = false;

  // Strategy A: find row by item ID in href and click privacy/edit controls in the same row.
  if (itemId) {
    const link = page.locator(`a[href*="${itemId}"]`).first();
    if (await link.count()) {
      const row = link.locator('xpath=ancestor::*[self::tr or self::div][1]');
      const rowPrivacy = row.locator('button, a').filter({ hasText: /Privacy settings|Privacy|Edit/i }).first();
      if (await rowPrivacy.count()) {
        await rowPrivacy.click({ force: true });
        openedPrivacy = true;
      }
    }
  }

  // Strategy B: find row by caption snippet, then open privacy settings.
  if (!openedPrivacy && snippet.length >= 12) {
    const textNode = page.getByText(snippet, { exact: false }).first();
    if (await textNode.count()) {
      const row = textNode.locator('xpath=ancestor::*[self::tr or self::div][1]');
      const rowPrivacy = row.locator('button, a').filter({ hasText: /Privacy settings|Privacy|Edit/i }).first();
      if (await rowPrivacy.count()) {
        await rowPrivacy.click({ force: true });
        openedPrivacy = true;
      }
    }
  }

  // Strategy C: fallback to first visible privacy/edit button.
  if (!openedPrivacy) {
    const fallbackPrivacy = page.locator('button, a').filter({ hasText: /Privacy settings|Privacy|Edit/i }).first();
    if (await fallbackPrivacy.count()) {
      await fallbackPrivacy.click({ force: true });
      openedPrivacy = true;
    }
  }

  if (!openedPrivacy) return false;

  await page.waitForTimeout(2200);
  await setVisibilityEveryone(page);

  // Save/update changes if required by current UI route.
  const saveButton = page.locator('button').filter({ hasText: /Save|Update|Done|Apply|Confirm|Post/i }).first();
  if (await saveButton.count()) {
    await saveButton.click({ force: true });
    await page.waitForTimeout(2500);
  }

  await refreshContentList(page);
  return true;
}

(async () => {
  const cookies = JSON.parse(fs.readFileSync(COOKIES_PATH, 'utf8'));
  let postedItemId = '';
  const managedItems = new Map();

  console.log('Launching browser...');
  const launchOptions = {
    headless: HEADLESS_MODE,
    args: [
      '--no-sandbox',
      '--disable-gpu',
      '--disable-dev-shm-usage',
      '--disable-blink-features=AutomationControlled',
      '--disable-features=IsolateOrigins,site-per-process',
      '--window-size=1280,1600',
    ]
  };
  const proxy = parseProxyConfig(PROXY_SERVER);
  if (proxy?.server) {
    launchOptions.proxy = proxy;
    console.log(`Using browser proxy: ${proxy.server}`);
  }
  if (CHROME_PATH) launchOptions.executablePath = CHROME_PATH;
  if (
    !HEADLESS_MODE &&
    launchOptions.executablePath &&
    launchOptions.executablePath.toLowerCase().includes('headless-shell')
  ) {
    console.warn('Detected headless-shell in headed mode; falling back to Playwright default executable.');
    delete launchOptions.executablePath;
  }
  const browser = await chromium.launch(launchOptions);

  // Keep Playwright's default UA to match the actual browser binary version.
  const context = await browser.newContext({
    viewport: { width: 1280, height: 1600 }
  });
  // Extra stealth patches beyond what the plugin covers
  await context.addInitScript(() => {
    // Ensure navigator.webdriver is false (belt-and-suspenders with plugin)
    Object.defineProperty(navigator, 'webdriver', { get: () => false });
    // Fake Chrome runtime object
    if (!window.chrome) window.chrome = {};
    if (!window.chrome.runtime) window.chrome.runtime = { connect: () => {}, sendMessage: () => {} };
    // Fix outer dimensions (headless typically has 0)
    if (window.outerWidth === 0) Object.defineProperty(window, 'outerWidth', { get: () => 1280 });
    if (window.outerHeight === 0) Object.defineProperty(window, 'outerHeight', { get: () => 1600 });
    // Override permissions API to return realistic results
    const origQuery = window.navigator.permissions?.query;
    if (origQuery) {
      window.navigator.permissions.query = (params) =>
        params.name === 'notifications'
          ? Promise.resolve({ state: Notification.permission })
          : origQuery(params);
    }
  });

  await context.addCookies(cookies);
  const page = await context.newPage();

  page.on('response', async (response) => {
    const url = response.url();
    try {
      const body = await response.text();
      if (url.includes('/tiktok/web/project/post/v1/')) {
        const obj = decodeJsonOrBase64Json(body);
        const itemId = obj?.single_post_resp_list?.[0]?.item_id;
        if (itemId) postedItemId = String(itemId);
      }
      if (url.includes('/tiktok/creator/manage/item_list/v1/')) {
        const obj = decodeJsonOrBase64Json(body);
        const list = Array.isArray(obj?.item_list) ? obj.item_list : [];
        for (const item of list) {
          const id = String(item?.item_id || '');
          if (id) managedItems.set(id, item);
        }
      }
    } catch (_) {
      // Ignore telemetry/parse failures on optional monitoring endpoints.
    }
  });

  if (PRE_SCROLL_ENABLED) {
    console.log('Running pre-post warmup scroll on FYP...');
    await page.goto('https://www.tiktok.com/foryou', {
      waitUntil: 'domcontentloaded', timeout: 45000
    });
    await page.waitForTimeout(3500);
    await simulateHumanPresence(page, PRE_SCROLL_MIN_MS, PRE_SCROLL_MAX_MS, 'pre-scroll warmup');
  }

  // Navigate to upload
  console.log('Navigating to upload...');
  await page.goto('https://www.tiktok.com/tiktokstudio/upload', {
    waitUntil: 'domcontentloaded', timeout: 45000
  });
  await page.waitForTimeout(5000);
  await simulateHumanPresence(page, 2800, 6200, 'upload-page settle');

  const currentUrl = page.url();
  if (currentUrl.includes('login')) {
    console.error('Cookies expired');
    await browser.close();
    process.exit(1);
  }

  // 1. Upload video
  console.log('Uploading video...');
  const fileInput = await waitForUploadInput(page);
  await fileInput.setInputFiles(VIDEO_PATH);
  console.log('Video set');
  await humanPause(page, 900, 2600);

  // 2. Wait for Post button to become enabled
  console.log('Waiting for upload to process...');
  await page.waitForTimeout(15000);
  let postButtonReady = false;
  for (let i = 0; i < 75; i++) {
    await page.waitForTimeout(1000);
    const ready = await page.evaluate(() => {
      const btns = document.querySelectorAll('button');
      for (const b of btns) {
        if (b.textContent?.trim() === 'Post' && b.offsetHeight > 20 && !b.disabled) {
          const r = b.getBoundingClientRect();
          if (r.y > 1400) return r.y;
        }
      }
      return 0;
    });
    if (ready) { console.log('Post button ready after ' + (i+16) + 's'); postButtonReady = true; break; }
  }
  if (!postButtonReady) {
    await page.screenshot({ path: MIDSHOT_PATH, fullPage: true });
    throw new Error('Post button never became ready within 90 seconds after upload');
  }

  // Build realistic stay-time and interaction telemetry before editing details.
  await simulateHumanPresence(page, 2500, 5600, 'pre-caption dwell');

  // Kill the joyride overlay that blocks clicks
  await page.evaluate(() => {
    const overlay = document.querySelector('[data-test-id="overlay"], .react-joyride__overlay, #react-joyride-portal');
    if (overlay) overlay.remove();
  });
  await page.waitForTimeout(500);

  // 3. Clear default filename and set caption via keyboard (React-proof)
  console.log('Setting caption: ' + CAPTION);
  const captionEl = await page.$('[contenteditable="true"]');
  if (captionEl) {
    await captionEl.click();
    await page.waitForTimeout(500);
    // Ctrl+A to select all, Delete to clear
    await page.keyboard.press('Control+a');
    await page.waitForTimeout(200);
    await page.keyboard.press('Delete');
    await page.waitForTimeout(300);
    // Type the social caption character by character
    await page.keyboard.type(CAPTION, { delay: 30 });
    await page.waitForTimeout(500);
    console.log('Caption cleared and typed');
  }

  // Kill the joyride overlay that blocks clicks
  await page.evaluate(() => {
    const overlay = document.querySelector('[data-test-id="overlay"], .react-joyride__overlay, #react-joyride-portal');
    if (overlay) overlay.remove();
  });
  await page.waitForTimeout(500);

  // 4. Add location
  console.log('Adding location...');
  const locBtn = await page.$('button[aria-haspopup="dialog"][role="combobox"]');
  if (locBtn) {
    await locBtn.click({ force: true });
    await page.waitForTimeout(2000);
    const searchInput = await page.$('input[placeholder="Search locations"]');
    if (searchInput) {
      await searchInput.fill(LOCATION_KEYWORD);
      console.log('Searched: ' + LOCATION_KEYWORD);
      await page.waitForTimeout(3000);
      // Click first result
      await page.evaluate(() => {
        const items = document.querySelectorAll('[role="option"]');
        for (const item of items) {
          if (item.offsetHeight > 20) { item.click(); return; }
        }
      });
      console.log('Location selected');
      await page.waitForTimeout(1500);
    }
  }

  // 4.5 Force public visibility before posting
  console.log('Setting visibility to Everyone...');
  await setVisibilityEveryone(page);
  await setDistributionToggles(page);
  await humanPause(page, 1800, 4200);
  await simulateHumanPresence(page, 1800, 4200, 'pre-post review dwell');

  // 5. Click Post with fallbacks
  console.log('Posting...');
  let pageChanged = false;

  // Helper to check if URL changed to /content
  const checkUrl = () => !page.url().includes('/upload');

  for (let attempt = 0; attempt < 5 && !pageChanged; attempt++) {
    // Kill any overlay first
    await page.evaluate(() => {
      const o = document.querySelector('[data-test-id="overlay"], .react-joyride__overlay, #react-joyride-portal');
      if (o) o.remove();
    });

    // Method A: Playwright click
    try {
      const btn = await page.$('button:has-text("Post")');
      if (btn) {
        await btn.scrollIntoViewIfNeeded();
        await page.waitForTimeout(300);
        await btn.click({ force: true, timeout: 5000 });
        console.log('A: Playwright click (attempt ' + (attempt+1) + ')');
      }
    } catch(e) { console.log('A failed: ' + e.message); }

    // Wait 8s and check
    for (let w = 0; w < 8 && !pageChanged; w++) {
      await page.waitForTimeout(1000);
      pageChanged = checkUrl();
    }
    if (pageChanged) break;

    // Method B: JS dispatchEvent
    await page.evaluate(() => {
      const btns = document.querySelectorAll('button');
      for (const b of btns) {
        if (b.textContent?.trim() === 'Post' && b.offsetHeight > 20) {
          b.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
          break;
        }
      }
    });
    console.log('B: JS dispatchEvent (attempt ' + (attempt+1) + ')');

    for (let w = 0; w < 8 && !pageChanged; w++) {
      await page.waitForTimeout(1000);
      pageChanged = checkUrl();
    }
    if (pageChanged) break;

    // Method C: Look for any confirmation dialog and click through
    await page.evaluate(() => {
      const btns = document.querySelectorAll('button');
      for (const b of btns) {
        const t = b.textContent?.trim().toLowerCase();
        if (['confirm', 'post', 'ok', 'yes', 'continue', 'submit'].includes(t)) {
          b.click(); return;
        }
      }
    });
    console.log('C: Confirmation buttons clicked (attempt ' + (attempt+1) + ')');

    for (let w = 0; w < 8 && !pageChanged; w++) {
      await page.waitForTimeout(1000);
      pageChanged = checkUrl();
    }
    if (pageChanged) break;

    // Method D: Keyboard Tab+Enter
    await page.keyboard.press('Tab');
    await page.waitForTimeout(200);
    await page.keyboard.press('Tab');
    await page.waitForTimeout(200);
    await page.keyboard.press('Tab');
    await page.waitForTimeout(200);
    await page.keyboard.press('Enter');
    console.log('D: Keyboard Tab+Enter (attempt ' + (attempt+1) + ')');

    for (let w = 0; w < 5 && !pageChanged; w++) {
      await page.waitForTimeout(1000);
      pageChanged = checkUrl();
    }
  }

  // 6. Wait for result (up to 120s)
  console.log('Waiting for post result...');
  let success = false;
  let videoUrl = '';
  for (let s = 0; s < 120; s++) {
    await page.waitForTimeout(1000);
    const u = page.url();
    if (u.includes('/content')) {
      console.log('POSTED! Redirected to content after ' + (s+1) + 's');
      success = true;
      // Try to extract the video ID from the content page
      await page.waitForTimeout(3000);
      const vidInfo = await page.evaluate(() => {
        // Look for video links or IDs in the page
        const links = document.querySelectorAll('a[href*="/video/"]');
        for (const link of links) {
          const href = link.getAttribute('href');
          if (href && href.includes('/video/')) {
            return href.includes('?') ? href.split('?')[0] : href;
          }
        }
        // Try data attributes
        const items = document.querySelectorAll('[data-video-id], [data-id]');
        for (const item of items) {
          const id = item.getAttribute('data-video-id') || item.getAttribute('data-id');
          if (id) return id;
        }
        return '';
      });
      if (vidInfo) {
        if (vidInfo.startsWith('http')) {
          videoUrl = vidInfo;
        } else if (vidInfo.startsWith('/@') && vidInfo.includes('/video/')) {
          videoUrl = `https://www.tiktok.com${vidInfo}`;
        } else if (/^\d+$/.test(vidInfo)) {
          videoUrl = `https://www.tiktok.com/@siam_storiesen/video/${vidInfo}`;
        } else {
          videoUrl = `https://www.tiktok.com/${String(vidInfo).replace(/^\/+/, '')}`;
        }
        console.log('Video URL: ' + videoUrl);
      }
      break;
    }
    if (s === 60) await page.screenshot({ path: MIDSHOT_PATH, fullPage: true });
  }

  await page.screenshot({ path: FINALSHOT_PATH, fullPage: true });
  console.log('Final URL: ' + page.url());

  let postState = null;
  if (success && postedItemId) {
    const verify = await waitForPublicState(page, managedItems, postedItemId, VERIFY_TIMEOUT_MS);
    postState = verify.state;
  }

  if (success && !postState) {
    await browser.close();
    const result = {
      success: false,
      url: page.url(),
      videoUrl,
      itemId: postedItemId || '',
      error: 'Post created but manage/item_list verification payload was not captured'
    };
    fs.writeFileSync(RESULT_PATH, JSON.stringify(result, null, 2));
    console.error(result.error);
    process.exit(1);
  }

  if (success && postState) {
    let status = postState.status;
    let visibility = postState.visibility;

    if (status === 141 && visibility === 2) {
      console.log('Detected non-public state (141/2). Attempting privacy repair...');
      const repaired = await tryRepairVisibilityOnContentPage(page, postedItemId, CAPTION);
      if (repaired) {
        const reverify = await waitForPublicState(page, managedItems, postedItemId, VERIFY_TIMEOUT_MS);
        if (reverify.state) {
          status = reverify.state.status;
          visibility = reverify.state.visibility;
          postState = reverify.state;
        }
      }
    }

    if (status !== 102 || visibility !== 1) {
      await browser.close();
      const result = {
        success: false,
        url: page.url(),
        videoUrl,
        itemId: postedItemId || '',
        status,
        visibility,
        error: `Post created but not in public-distribution state (status=${status}, visibility=${visibility})`
      };
      fs.writeFileSync(RESULT_PATH, JSON.stringify(result, null, 2));
      console.error(result.error);
      process.exit(1);
    }
    console.log(`Verified public distribution state: status=${status}, visibility=${visibility}`);
  }

  // Keep a natural post-submit dwell so stay-time telemetry does not look robotic.
  await simulateHumanPresence(page, 2200, 5200, 'post-submit dwell');
  await humanPause(page, 900, 2200);

  // Export cookies so the Python orchestrator can persist them for next run
  let exportedCookies = [];
  try {
    exportedCookies = await context.cookies();
  } catch (_) {}

  const result = {
    success,
    url: page.url(),
    videoUrl,
    itemId: postedItemId || '',
    status: postState ? postState.status : null,
    visibility: postState ? postState.visibility : null,
    cookies: exportedCookies
  };
  await browser.close();
  fs.writeFileSync(RESULT_PATH, JSON.stringify(result, null, 2));

  if (success) { console.log('\n=== POSTED ==='); process.exit(0); }
  else { console.log('\n=== NOT POSTED ==='); process.exit(1); }
})().catch(e => {
  console.error('Error: ' + e.message);
  fs.writeFileSync(RESULT_PATH, JSON.stringify({ success: false, error: e.message }));
  process.exit(1);
});

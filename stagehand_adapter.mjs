import { localBrowser, Stagehand } from "@browserbasehq/stagehand";

export const STAGEHAND_SMOKE_URL = "https://example.com";

export function isAllowedStagehandSmokeUrl(url) {
  return url === STAGEHAND_SMOKE_URL;
}

export async function runLocalStagehandSmoke(url = STAGEHAND_SMOKE_URL) {
  if (!isAllowedStagehandSmokeUrl(url)) throw new Error("Stagehand smoke test is restricted to https://example.com");
  let browser;
  let stagehand;
  try {
    browser = await localBrowser.launch({ headless: true });
    stagehand = await Stagehand.create({ browser, logging: { level: "error", format: "json" } });
    const pages = await browser.context.pages();
    const page = pages[0];
    if (!page) throw new Error("Stagehand local browser did not create an initial page");
    await page.goto(STAGEHAND_SMOKE_URL, { waitUntil: "domcontentloaded", timeout: 30000 });
    const title = await page.title();
    if (title !== "Example Domain") throw new Error(`Unexpected smoke-test page title: ${title}`);
    return { status: "ok", title };
  } finally {
    if (stagehand) await stagehand.close();
    if (browser) await browser.close();
  }
}

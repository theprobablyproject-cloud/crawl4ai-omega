import { runLocalStagehandSmoke } from "../stagehand_adapter.mjs";

const result = await runLocalStagehandSmoke();
if (result.status !== "ok" || result.title !== "Example Domain") {
  throw new Error(`Stagehand local browser smoke failed: ${JSON.stringify(result)}`);
}
console.log("STAGEHAND_LOCAL_CHROMIUM_NAVIGATION_OK");

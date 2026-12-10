import test from "node:test";
import assert from "node:assert/strict";
import { isAllowedStagehandSmokeUrl } from "../stagehand_adapter.mjs";

test("allows only the fixed public smoke-test URL", () => {
  assert.equal(isAllowedStagehandSmokeUrl("https://example.com"), true);
  assert.equal(isAllowedStagehandSmokeUrl("https://example.org"), false);
  assert.equal(isAllowedStagehandSmokeUrl("https://example.com.evil.test"), false);
  assert.equal(isAllowedStagehandSmokeUrl("http://example.com"), false);
});

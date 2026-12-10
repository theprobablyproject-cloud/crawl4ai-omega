import { localBrowser, Stagehand } from "@browserbasehq/stagehand";
import { z } from "zod/v4";

const OLLAMA_URL = "http://127.0.0.1:11434/api/chat";
const MODEL = process.env.OMEGA_OLLAMA_MODEL || "qwen3:4b-instruct";
const TARGET = "http://127.0.0.1:8765/";

function toText(content) {
  const blocks = Array.isArray(content) ? content : [content];
  return blocks.map((block) => {
    if (block?.type === "text" && typeof block.text === "string") return block.text;
    throw new Error("Stagehand local-model smoke accepts text-only messages; image blocks are disabled.");
  }).join("\n");
}

async function generateWithOllama(params) {
  if (params.responseFormat?.type !== "json_schema" || !params.responseFormat.schema) {
    throw new Error("Stagehand requested a response format other than a JSON schema.");
  }
  const messages = [];
  if (params.systemPrompt) messages.push({ role: "system", content: params.systemPrompt });
  for (const message of params.messages) {
    messages.push({ role: message.role, content: toText(message.content) });
  }
  const response = await fetch(OLLAMA_URL, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      model: MODEL,
      messages,
      stream: false,
      format: params.responseFormat.schema,
      options: { temperature: 0, num_ctx: 8192 },
    }),
    signal: AbortSignal.timeout(180000),
  });
  if (!response.ok) {
    throw new Error(`Local Ollama request failed with HTTP ${response.status}`);
  }
  const payload = await response.json();
  const text = payload?.message?.content;
  if (typeof text !== "string" || !text.trim()) {
    throw new Error("Ollama returned an empty structured response.");
  }
  const structuredContent = JSON.parse(text);
  return {
    role: "assistant",
    content: { type: "text", text },
    outputFormat: "json_schema",
    structuredContent,
  };
}

async function main() {
  let browser;
  let stagehand;
  try {
    browser = await localBrowser.launch({ headless: true });
    stagehand = await Stagehand.create({
      browser,
      model: { generate: generateWithOllama },
      logging: { level: "error", format: "json" },
    });
    const page = (await browser.context.pages())[0];
    if (!page) throw new Error("Stagehand local browser did not create an initial page.");
    await page.goto(TARGET, { waitUntil: "domcontentloaded", timeout: 30000 });
    const result = await stagehand.extract(
      "Return the exact document title and the exact innerText of the first HTML h1 element. " +
      "The heading must be read from the h1 tag itself, not a paragraph, StaticText, or body text. " +
      "Do not follow links or perform actions.",
      z.object({
        title: z.string().describe("Exact document.title value."),
        heading: z.string().describe("Exact innerText of the first DOM h1 element only; never use paragraph text."),
      }),
    );
    if (result.data.title !== "Omega Agent Acceptance Fixture" || result.data.heading !== "OMEGA FIXTURE H1 - FLIGHT 09.22") {
      throw new Error(`Unexpected Stagehand evidence: ${JSON.stringify(result.data)}`);
    }
    console.log("OMEGA_STAGEHAND_AGENT_TASK_OK");
    console.log(JSON.stringify(result.data));
  } finally {
    if (stagehand) await stagehand.close();
    if (browser) await browser.close();
  }
}

await main();

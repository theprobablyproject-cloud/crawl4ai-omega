// Submit this function to POST /accounts/{account_id}/browser-run/script.
// It uses Playwright's APIRequestContext, not page JavaScript, so CORS does not
// block raw response-body capture. It performs read-only GETs only.
async ({ context }) => {
  const host = "aa5ab3e6.theprobablyproject.pages.dev";
  const paths = [
    "/image-vault.html",
    "/assets/tpp-bright-editorial-image-vault.css",
    "/about.html",
    "/contact.html",
    "/assets/tpp-bright-editorial-about-contact.css",
    "/assets/tpp-bright-editorial-calendar.css"
  ];
  const headers = {
    "Accept": "*/*",
    "Accept-Encoding": "identity",
    "Cache-Control": "no-cache, no-store",
    "Pragma": "no-cache"
  };
  const results = [];
  let stopReason = null;
  for (const path of paths) {
    const requestedUrl = "https://" + host + path + "?omega_raw_probe=flight29c";
    try {
      const response = await context.request.get(requestedUrl, {
        headers,
        timeout: 8000
      });
      const status = response.status();
      const responseHeaders = response.headers();
      const retryAfter = responseHeaders["retry-after"] || null;
      const finalUrl = response.url();
      if (new URL(finalUrl).host.toLowerCase() !== host) {
        results.push({path, requestedUrl, finalUrl, status, retryAfter, error: "Cross-host redirect"});
        stopReason = "Cross-host redirect detected; stop further requests and reject this capture";
        break;
      }
      if (status !== 200) {
        results.push({
          path,
          requestedUrl,
          finalUrl,
          status,
          retryAfter,
          contentType: responseHeaders["content-type"] || null,
          error: "HTTP " + status
        });
        if (status === 429) {
          stopReason = "HTTP 429; stop all further requests and honor Retry-After: " + (retryAfter || "not supplied");
          break;
        }
        if (status === 403 || status >= 500) {
          stopReason = "HTTP " + status + "; stop further requests and preserve the service response";
          break;
        }
        continue;
      }
      const body = new Uint8Array(await response.body());
      let binary = "";
      for (let offset = 0; offset < body.length; offset += 0x8000) {
        binary += String.fromCharCode(...body.subarray(offset, offset + 0x8000));
      }
      results.push({
        path,
        requestedUrl,
        finalUrl,
        status,
        contentType: responseHeaders["content-type"] || null,
        contentEncoding: responseHeaders["content-encoding"] || null,
        retryAfter,
        contentLength: body.length,
        bodyBase64: btoa(binary)
      });
    } catch (error) {
      results.push({
        path,
        requestedUrl,
        status: null,
        error: String(error)
      });
      stopReason = "Request error; stop further requests: " + String(error);
      break;
    }
  }
  return {
    source: "browser-run-script-playwright-api-request",
    deploymentHost: host,
    stopReason,
    results
  };
};

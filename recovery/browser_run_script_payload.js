// Submit this function to POST /accounts/{account_id}/browser-run/script.
// It uses Playwright's APIRequestContext, not page JavaScript, so CORS does not
// block raw response-body capture. It performs read-only GETs only.
async ({ context, browser }) => {
  const host = "aa5ab3e6.theprobablyproject.pages.dev";
  const paths = [
    "/image-vault.html",
    "/assets/tpp-bright-editorial-image-vault.css",
    "/about.html",
    "/contact.html",
    "/assets/tpp-bright-editorial-about-contact.css"
  ];
  const probesFor = (path) => {
    const probes = [{probeId: "literal", path}];
    if (path.toLowerCase().endsWith(".html")) {
      probes.push({probeId: "encoded-dot", path: path.slice(0, -5) + "%2Ehtml"});
      const first = path[1];
      probes.push({probeId: "encoded-first", path: "/" + "%" + first.charCodeAt(0).toString(16).padStart(2, "0") + path.slice(2)});
      probes.push({probeId: "encoded-dot-and-first", path: "/" + "%" + first.charCodeAt(0).toString(16).padStart(2, "0") + path.slice(2, -5) + "%2Ehtml"});
    } else {
      const dot = path.lastIndexOf(".");
      if (dot >= 0) {
        const last = path.slice(-1);
        probes.push({probeId: "encoded-extension", path: path.slice(0, -1) + "%" + last.charCodeAt(0).toString(16).padStart(2, "0")});
      }
    }
    return probes;
  };
  const headers = {
    "Accept": "*/*",
    "Accept-Encoding": "identity",
    "Cache-Control": "no-cache, no-store",
    "Pragma": "no-cache"
  };
  const results = [];
  let stopReason = null;
  for (const path of paths) {
    for (const probe of probesFor(path)) {
      const requestedUrl = "https://" + host + probe.path + "?omega_raw_probe=flight29c&probe=" + probe.probeId;
      try {
        let currentUrl = requestedUrl;
        let response = await context.request.get(currentUrl, {
          headers,
          timeout: 8000,
          maxRedirects: 0
        });
        let redirectError = null;
        for (let hop = 0; response.status() >= 300 && response.status() < 400 && hop < 3; hop++) {
          const location = response.headers()["location"];
          if (!location) {
            redirectError = "Redirect response has no Location header";
            break;
          }
          const nextUrl = new URL(location, currentUrl);
          if (nextUrl.protocol !== "https:" || nextUrl.host.toLowerCase() !== host) {
            currentUrl = nextUrl.toString();
            redirectError = "Cross-host redirect blocked before following";
            break;
          }
          currentUrl = nextUrl.toString();
          response = await context.request.get(currentUrl, {
            headers,
            timeout: 8000,
            maxRedirects: 0
          });
        }
        if (!redirectError && response.status() >= 300 && response.status() < 400) {
          redirectError = "Redirect chain exceeded three same-host hops";
        }
        const status = response.status();
        const responseHeaders = response.headers();
        const retryAfter = responseHeaders["retry-after"] || null;
        if (redirectError) {
          results.push({path, probeId: probe.probeId, requestedUrl, finalUrl: currentUrl, status, retryAfter, error: redirectError});
          stopReason = redirectError + "; stop further requests";
          break;
        }
        if (status !== 200) {
          results.push({
            path, probeId: probe.probeId, requestedUrl, finalUrl: currentUrl, status, retryAfter,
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
          probeId: probe.probeId,
          requestedUrl,
          finalUrl: currentUrl,
          status,
          contentType: responseHeaders["content-type"] || null,
          contentEncoding: responseHeaders["content-encoding"] || null,
          retryAfter,
          contentLength: body.length,
          bodyBase64: btoa(binary)
        });
      } catch (error) {
        results.push({path, probeId: probe.probeId, requestedUrl, status: null, error: String(error)});
        stopReason = "Request error; stop further requests: " + String(error);
        break;
      }
    }
    if (stopReason) break;
  }
  const output = {
    source: "browser-run-script-playwright-api-request",
    deploymentHost: host,
    requestedPaths: paths,
    stopReason,
    results
  };
  try { await browser.close(); } catch (_) {}
  return output;
};

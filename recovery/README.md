# Raw-byte recovery prototype

This branch contains a read-only HTTPS GET recovery prototype for the immutable Cloudflare Pages deployment listed in production-manifest-2026-12-29.json. The verifier follows Cloudflare's documented Wrangler-compatible key formula: BLAKE3(base64(file bytes) + extension without the leading dot), first 32 lowercase hex characters.

The initial baseline is scoped to 16 known assets, not the full 303-path deployment. A capsule is emitted only if every requested file matches. GitHub Actions artifacts are temporary transfer objects; Dropbox is the permanent archive target described in the architecture document. No production writes, deployments, or merge are authorized.

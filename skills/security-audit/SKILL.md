---
name: security-audit
description: Audits a JavaScript or TypeScript web app (React, Node, Express, MongoDB/MERN) for security problems and fixes them - a scanner for leaked secrets and risky code (API keys, private keys, database passwords, committed .env files, NoSQL injection, eval, unsafe JWT, cookies and bcrypt settings, XSS sinks, open CORS, missing helmet or rate limiting, vulnerable dependencies via npm audit) plus an OWASP-based checklist for authentication, authorization, input validation, uploads and AI features, with a 30-minute pass for hackathons and a full review. Use when the user asks to check security, review code for vulnerabilities, harden an API before launch or demo, handle a leaked key, add authentication safely, or prepare for a security review. Not a substitute for a professional penetration test.
---

# Security Audit

## Quick pass (30 minutes, every hackathon project before submission)

1. `python scripts/security_scan.py <project> --npm-audit`
   Fix every **high** finding; read the mediums. Exit code 1 while highs remain, so it can gate CI. Secrets are masked in the output.
2. **Leaked secret?** Rotate it first (new key in the provider dashboard, update host env vars), then remove it from code and history (`git-team-workflow` undo recipes). Removing the commit does not un-leak it.
3. Walk the top section of `references/checklist.md` ("Before any public demo"): no secrets in the repo or client bundle, input validated on writes, users can only touch their own data, CORS limited to the frontend, rate limits on login and AI endpoints, no stack traces to clients.
4. Re-run the scanner; note anything deferred in HACKATHON.md or the README's limitations.

## Full review (before real users)

Work through `references/checklist.md` section by section, recording findings as:

| Severity | Area | Location | Issue | Impact | Fix | Status |
|---|---|---|---|---|---|---|

Severity: **critical** (remote takeover, data breach, leaked production secret), **high** (auth bypass, injection, access to other users' data), **medium** (missing hardening that enables attacks: no rate limit, weak session settings, XSS sink without sanitizing), **low** (defense in depth, information leaks). Fix critical and high before launch.

## The issues that matter most in MERN apps

- **Broken access control:** every route that reads or changes a record checks that the logged-in user owns it or has the role (`{ _id: id, owner: req.user.id }`), on the server, every time. Hiding a button is not authorization.
- **NoSQL injection:** `User.findOne(req.body)` or `{ email: req.body.email }` lets an attacker send `{ "$ne": null }`. Validate types (strings are strings), build filters from known fields, enable Mongoose `sanitizeFilter` or strip `$`-keys.
- **Secrets:** only in environment variables on the host; never in the repo, Docker images or `VITE_*` (client) variables, which ship to every browser.
- **Authentication:** bcrypt (10 to 12 rounds) or argon2 for passwords; JWTs signed with a long random secret, short expiry, verified with `jwt.verify` and an explicit algorithm; tokens in httpOnly, secure, sameSite cookies for production; generic login errors; rate-limited login and reset.
- **XSS:** React escapes by default; the danger is `dangerouslySetInnerHTML`, `href={userInput}` (`javascript:` URLs) and rendering untrusted markdown/HTML without DOMPurify.
- **Configuration:** `helmet()`, CORS allow-list, JSON body size limits, no stack traces in production responses, HTTPS only.
- **Dependencies:** `npm audit --omit=dev`; update or replace packages with high/critical issues; commit lockfiles.
- **AI features:** treat model output as untrusted (escape before rendering, never execute it); keep the API key server-side; rate-limit and cap prompt size per user; system prompts are not secret and not a security boundary.

## Rules

- Fix the root cause in the shared layer (validator, middleware, repository) rather than patching one route.
- Add a test for each security fix (e.g. "returns 403 when updating someone else's task", "rejects { $ne: null } as email").
- Never disable a security control to make a demo work; scope it correctly instead (e.g. add the exact origin to CORS).
- Report honestly: list what was checked, what was not, and remaining risks.

## Files

- `scripts/security_scan.py` - secrets and risky-code scanner with optional npm audit (standard library only)
- `references/checklist.md` - OWASP-based checklist for MERN apps, with fixes and code snippets

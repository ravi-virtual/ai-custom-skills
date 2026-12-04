# Security checklist for MERN apps

Based on the OWASP Top 10 and the OWASP API Security Top 10, narrowed to what goes wrong in React + Express + MongoDB apps.

## Before any public demo (hackathon minimum)

- [ ] `security_scan.py` shows no high findings; any leaked key has been rotated.
- [ ] `.env` is in `.gitignore` and not tracked; `.env.example` lists names only.
- [ ] No secrets in `VITE_*` / `REACT_APP_*` variables (they are public in the bundle).
- [ ] Every write endpoint validates its body (types, lengths, allowed fields).
- [ ] Users can only read and change their own records (or there is a single seeded demo user and that is stated).
- [ ] CORS allows only the frontend origin(s).
- [ ] Login, signup, password reset and AI endpoints are rate-limited.
- [ ] Production responses contain no stack traces or internal error messages.
- [ ] The demo account uses a throwaway password; no real personal data in seed data.

## Access control (OWASP A01, API1/API5)

- [ ] Auth middleware on every non-public route (`hasToken -> isAuthenticated -> role check`).
- [ ] Object-level checks: queries include the owner, e.g. `Task.findOne({ _id: req.params.id, owner: req.user.id })`; return 404 (not 403) for other users' records to avoid confirming they exist.
- [ ] Function-level checks: admin routes require the admin role on the server.
- [ ] Mass assignment: never `Model.create(req.body)` or `findByIdAndUpdate(id, req.body)`; pick allowed fields (users must not set `role`, `owner`, `isVerified`).
- [ ] IDs are not guessable where it matters (UUIDs), and that is not the only protection.

## Injection (A03)

- [ ] No request objects passed directly as Mongo filters; strings coerced or validated (`zod`, `joi`, `express-validator`).
- [ ] `mongoose.set('sanitizeFilter', true)` or a sanitizer that strips keys starting with `$` or containing `.`.
- [ ] No `$where`, `eval`, `new Function`, or `child_process.exec` with user input (use `execFile` with an argument array).
- [ ] Regex search input escaped (`q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')`) and length-limited (ReDoS).
- [ ] SQL (if any) uses parameterized queries.

## Authentication and sessions (A07, API2)

- [ ] Passwords hashed with bcrypt (cost 10 to 12) or argon2; minimum length 8+, check against common passwords for real products.
- [ ] JWT: secret of 32+ random bytes from env; `expiresIn` set (15 min to 1 day); `jwt.verify(token, secret, { algorithms: ['HS256'] })`; never `jwt.decode` for auth.
- [ ] Cookies for tokens: `httpOnly: true, secure: true, sameSite: 'lax'` (or `'strict'`); CSRF protection if cookies authenticate state-changing requests cross-site.
- [ ] Login errors are generic ("Invalid email or password"); account lockout or backoff after repeated failures.
- [ ] Password reset tokens: random (`crypto.randomBytes(32)`), hashed in the database, single use, expire in under an hour.
- [ ] Logout invalidates refresh tokens server-side if refresh tokens exist.

## Data exposure (A02, API3)

- [ ] Responses never include password hashes, tokens, internal flags (`toJSON` transform or explicit `select`).
- [ ] HTTPS everywhere; HSTS via helmet in production.
- [ ] Logs exclude passwords, tokens, full card numbers and personal data.
- [ ] Database not publicly reachable with default or no credentials.

## Configuration (A05, API8)

- [ ] `app.use(helmet())`; `app.disable('x-powered-by')` (helmet does this).
- [ ] CORS: `cors({ origin: allowedOrigins, credentials: true })` only when cookies are used; never `*` with credentials.
- [ ] Body limits: `express.json({ limit: '1mb' })`; upload size limits.
- [ ] Production error handler returns generic messages; `NODE_ENV=production` on the host.
- [ ] Debug routes, seed endpoints and admin tools are disabled or protected in production.

## Rate limiting and resource use (API4)

```js
const rateLimit = require('express-rate-limit');
app.use('/api/auth', rateLimit({ windowMs: 15 * 60 * 1000, limit: 20, standardHeaders: true, legacyHeaders: false }));
app.use('/api/ai', rateLimit({ windowMs: 60 * 1000, limit: 10 }));
```
- [ ] Pagination with a maximum page size on list endpoints.
- [ ] Timeouts on outbound calls (AI, third-party APIs).

## File uploads

- [ ] Size limit, MIME type and extension allow-list (check magic bytes for images if it matters).
- [ ] Random server-side file names; never use the client's path.
- [ ] Store in object storage, not the web root; serve with `Content-Disposition` for downloads.
- [ ] SVG and HTML uploads treated as dangerous (XSS) or converted.

## Frontend (XSS, A03)

- [ ] No `dangerouslySetInnerHTML` with untrusted content without `DOMPurify.sanitize`.
- [ ] User-supplied URLs validated to `http(s):` before use in `href`/`src`.
- [ ] Markdown rendered with a sanitizing renderer.
- [ ] Content-Security-Policy considered for production (helmet's CSP, adjusted for the app's sources).

## Server-side request forgery (A10, API7)

- [ ] Endpoints that fetch user-supplied URLs (link previews, webhooks, image import) allow-list hosts or block private IP ranges and metadata addresses (169.254.169.254).

## Dependencies and supply chain (A06)

- [ ] `npm audit --omit=dev` clean of high/critical, or each exception documented.
- [ ] Lockfiles committed; `npm ci` in CI and Docker.
- [ ] Dependabot or Renovate enabled for real projects; GitHub secret scanning and push protection on.
- [ ] Packages checked for typosquats before install (exact name, download counts, repository).

## AI and LLM features

- [ ] API keys only on the server; never in client code or `VITE_*`.
- [ ] Model output escaped before rendering; never executed as code, SQL, shell or HTML.
- [ ] Prompt injection assumed: tools the model can call are limited to what the user may do anyway, with server-side authorization on each call.
- [ ] Per-user rate limits and maximum prompt length; cost alerts on the provider account.
- [ ] Users told when content is AI-generated; no sensitive personal data sent without need.

## Logging and monitoring (A09)

- [ ] Auth failures, permission denials and server errors are logged with request IDs (no secrets).
- [ ] Alerts or at least uptime checks on production.

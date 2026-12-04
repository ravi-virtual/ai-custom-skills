---
name: deploy-web-app
description: Deploys web apps fast and safely - picks a host (Vercel or Netlify for React/Vite frontends, Render or Railway for Node/Express APIs, MongoDB Atlas for the database, or one Docker service), runs a pre-deploy check for the usual first-deploy failures (hardcoded localhost URLs, PORT not from env, committed .env, missing SPA rewrite, open CORS, missing start or build scripts, env vars not documented), then walks through env vars, CORS, health checks, custom domains, cold starts and rollback. Use when the user wants to deploy, host, publish or ship an app, put a hackathon project online, connect a frontend to a deployed API, fix a deploy that builds but fails at runtime (blank page, CORS error, 404 on refresh, cannot connect to database, app crashes on start), or set up preview deploys and rollbacks.
---

# Deploy Web App

**Deploy a hello world first, then redeploy after every merge.** A deploy found broken at hour 2 costs minutes; at hour 23 it costs the demo.

## 1. Check before you push

`python scripts/predeploy_check.py [project-dir]`
It finds the client and server packages and reports errors (fix before deploying) and warnings. Exit code 1 on errors, so it can run in CI.

## 2. Choose hosts (defaults that work for most MERN and hackathon apps)

| Part | Default | Why | Alternatives |
|---|---|---|---|
| Frontend (Vite/React) | Vercel | Git push deploys, preview URL per PR, free | Netlify, Cloudflare Pages, GitHub Pages (static only) |
| API (Express/Node) | Render web service | Free tier, `render.yaml` blueprint, deploy hooks | Railway (fast, usage-billed), Fly.io (containers), Vercel serverless functions (rewrite needed) |
| Database | MongoDB Atlas free cluster | Managed, no ops | Railway or Render Postgres, Supabase, Neon |
| Everything in one | Render or Railway with Docker (`docker-containerization`) | One service and URL | VPS with Docker Compose and Caddy |

Free API tiers sleep when idle (Render free: first request after idle can take tens of seconds). **Before judging or a demo, open the API health URL to wake it**, or use a paid instance for the event.

## 3. Deploy the API (Render)

1. New, Web Service (or Blueprint if `render.yaml` exists), connect the GitHub repo.
2. Root directory `server`, build `npm install` (or `npm ci`), start `npm start`, health check path `/api/health`.
3. Environment: `NODE_ENV=production`, `MONGODB_URI` (Atlas connection string), `CLIENT_URL` (the frontend URL, comma-separated for several, add the Vercel preview domain if needed), plus app secrets (`JWT_SECRET`, `ANTHROPIC_API_KEY`, ...). Hosts set `PORT`.
4. Open `https://<api>/api/health` and see `200`.

## 4. Database (Atlas)

Create a free cluster, a database user with a generated password, and network access. Hosts like Render have changing outbound IPs, so either allow `0.0.0.0/0` with a strong password (fine for hackathons) or use the host's static outbound IPs on paid plans. Copy the `mongodb+srv://...` string into `MONGODB_URI` with the database name before the `?`. Run the seed script once against it.

## 5. Deploy the frontend (Vercel)

1. New Project, import the repo, root directory `client`, framework Vite (build `npm run build`, output `dist`).
2. Environment variable `VITE_API_URL=https://<api>/api` for Production (and Preview). `VITE_*` values are baked in at build time: **redeploy after changing them**, and never put secrets in them.
3. SPA routing: `client/vercel.json` with a rewrite to `/index.html` (Netlify: `public/_redirects` with `/* /index.html 200`).
4. Open the site, check the browser console and Network tab, run the demo path.

## 6. Verify (every deploy)

- Health URL returns 200; the frontend shows data from the API; no CORS errors in the console.
- Refresh on a deep route (`/tasks`) works.
- Create, update and delete work against the production database.
- Logs (host dashboard) show no errors on startup.

## Rollback and safety

Vercel, Netlify and Render keep previous deploys: use "Promote" or "Rollback" to the last good one instead of debugging live during an event. Keep `main` deployable (`git-team-workflow`), let CI gate deploys (`github-actions-ci --deploy-hook`), and keep secrets only in host settings (`security-audit`).

## First-deploy failures

| Symptom | Cause | Fix |
|---|---|---|
| Blank page, console `Failed to load module` / 404 for assets | Wrong output dir or base path | Output `dist`; for sub-path hosting set Vite `base` |
| Frontend calls `localhost` | Hardcoded URL or `VITE_API_URL` unset at build | Set the env var on the frontend host and redeploy |
| CORS error | API does not allow the frontend origin | Add the exact origin (scheme + host, no trailing slash) to `CLIENT_URL`; redeploy the API |
| 404 on refresh of a client route | No SPA rewrite | `vercel.json` rewrite or `_redirects` |
| API crashes on start: `Cannot find module` | Dependency in devDependencies, or wrong root directory | Move to dependencies; set root directory `server` |
| API "port scan timeout" / not reachable | Hardcoded port, or listening on `localhost` only | `app.listen(process.env.PORT)`; default host is fine in Express |
| `MongooseServerSelectionError` | Atlas network access or wrong URI/password | Allow the host's IPs (or 0.0.0.0/0), URL-encode special characters in the password |
| Works, then first request is very slow | Free instance sleeping | Warm up before demos; upgrade for the event |
| Mixed content blocked | HTTPS site calling an `http://` API | Use the `https://` API URL |

More host specifics (Netlify, Railway, Fly.io, Vercel serverless API, custom domains, preview environments): `references/platform-guides.md`.

## Files

- `scripts/predeploy_check.py` - deploy-readiness checks for client and server packages (standard library only)
- `references/platform-guides.md` - step-by-step notes per host, custom domains, previews

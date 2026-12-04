# Platform guides

Dashboards change often; the settings named here are stable concepts. Check the host's docs when a label differs.

## Netlify (frontend)

- Base directory `client`, build command `npm run build`, publish directory `client/dist`.
- SPA: `client/public/_redirects` containing `/*  /index.html  200` (copied into `dist` by Vite), or in `netlify.toml`:
  ```toml
  [[redirects]]
  from = "/*"
  to = "/index.html"
  status = 200
  ```
- Environment variables: Site configuration, Environment variables; then "Clear cache and deploy" after changing `VITE_*`.
- Proxy the API to avoid CORS (optional): `/api/*  https://<api-host>/api/:splat  200` above the SPA rule; then `VITE_API_URL=/api`.

## Vercel (frontend, or API as functions)

- Frontend: root directory `client`, framework preset Vite. Preview deployments for every PR come free; add the preview domain pattern to the API's allowed origins if previews must call the production API, or point previews at a staging API.
- Express as a serverless function is possible (`api/index.js` exporting the app) but long-running connections, WebSockets and file uploads to disk do not fit. For hackathons, a separate Render/Railway API is simpler.

## Render (API, static sites, Postgres)

- Web Service: root `server`, build `npm ci`, start `npm start`, health check `/api/health`, auto-deploy on push to main (or "after CI checks pass").
- Blueprint (`render.yaml`) recreates the service from the repo; `sync: false` env vars are entered in the dashboard.
- Deploy hook: Settings, Deploy Hook URL; store it as the `RENDER_DEPLOY_HOOK_URL` GitHub secret for CI-gated deploys.
- Free instances sleep after idle; the first request wakes them slowly. Logs: the service's Logs tab.

## Railway (API, databases)

- New Project, Deploy from GitHub repo, set the service root directory to `server`. Railway detects Node and runs `npm start`.
- Add a MongoDB or Postgres plugin and reference its variables (`${{MongoDB.MONGO_URL}}`) in the service's variables.
- Generate a public domain under Settings, Networking. Usage-billed: set a usage limit.

## Fly.io (containers)

- `fly launch` in the folder with the Dockerfile (from `docker-containerization`), `fly secrets set MONGODB_URI=... CLIENT_URL=...`, `fly deploy`.
- Set `internal_port` to the app's `PORT`; add an HTTP health check on `/api/health`.

## MongoDB Atlas

- Free cluster; Database Access: user with "Read and write to any database"; Network Access: host IPs or `0.0.0.0/0` for hackathons.
- Connection string: `mongodb+srv://USER:PASSWORD@cluster0.xxxxx.mongodb.net/DBNAME?retryWrites=true&w=majority`. URL-encode special characters in the password (`@` is `%40`).
- Seed once: `MONGODB_URI=... npm run seed --prefix server` from your machine.

## Custom domains

- Frontend: add the domain in the host, create the DNS record it asks for (CNAME for subdomains, A/ALIAS for the apex), wait for HTTPS.
- API: `api.example.com` as a CNAME to the API host; update `VITE_API_URL` and `CLIENT_URL` to the new domains; redeploy both.

## Environments

| Environment | Frontend | API | Database |
|---|---|---|---|
| Local | Vite dev server, proxy `/api` | `npm run dev` | in-memory or local MongoDB |
| Preview (per PR) | Vercel/Netlify preview URL | staging API (optional) | staging database |
| Production | main branch deploy | main branch deploy | production cluster |

Never point local or preview environments at the production database during a hackathon demo day.

## Monitoring basics

- Host logs and metrics dashboards; set up an uptime check on `/api/health` (UptimeRobot, Better Stack, host's own) to catch sleeping or crashed services.
- Frontend errors: browser console during rehearsals; add Sentry only if time allows.

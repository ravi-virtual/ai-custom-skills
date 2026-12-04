---
name: hackathon-mvp-scaffold
description: Generates a runnable, tested, deploy-ready MERN MVP in minutes for a hackathon or prototype - React 19 + Vite client with routing, API layer and loading/empty/error states; Express 5 API with health check, CRUD, validation, a standard response envelope and an in-memory store with seed data so the demo needs no database; optional AI endpoint using the Anthropic SDK with an offline mock mode; tests, CI, Render and Vercel/Netlify config and a README. Use when the user needs to start a hackathon project, spin up a full-stack prototype fast, wants a MERN starter or boilerplate, or asks how to add a new resource or an AI feature to the generated app. Follows backend-expressjs conventions; deploy with deploy-web-app.
---

# Hackathon MVP Scaffold

Goal: go from empty folder to **a deployed app the whole team can build on** within the first 1 to 2 hours.

## 1. Generate

```bash
python scripts/scaffold_mern_mvp.py --name my-app --resource Task [--with-ai]
```

- `--resource` is the core entity of the demo, singular PascalCase (`Report`, `Listing`, `Idea`). It becomes the model, routes (`/api/tasks`), API module, page and tests.
- `--with-ai` adds `POST /api/ai/generate` and an "Ask AI" page. It uses the official Anthropic SDK, model `claude-opus-5-5` by default (`AI_MODEL`), effort `medium` (`AI_EFFORT`), and the server-side refusal fallback. Without `ANTHROPIC_API_KEY` it answers in **mock mode**, so the demo never breaks on a missing key or a rate limit (`AI_MOCK=true|false|auto`).
- Existing files are never overwritten unless you pass `--force`.

## 2. Run and verify (5 minutes)

```bash
cd my-app && npm install
cp server/.env.example server/.env && cp client/.env.example client/.env
npm test        # 6 server tests (node:test + Supertest), 4 client tests (Vitest + Testing Library)
npm run dev     # API http://localhost:5000, web http://localhost:5173 (Vite proxies /api)
```

The header badge shows "API online" and whether data is in `memory` or `mongodb`. This scaffold was generated, installed, tested, built and run end to end before publishing; the MongoDB code path was checked offline (model, JSON shape, query options) but not against a live database.

## 3. Commit and deploy immediately

`git init`, push to GitHub, then deploy before writing features (see `deploy-web-app`): API on Render (`render.yaml` included) with `MONGODB_URI` and `CLIENT_URL`; client on Vercel or Netlify with root `client` and `VITE_API_URL=https://<api>/api`. CI (`.github/workflows/ci.yml`) runs tests and the build on every push.

## What you get

| Area | Details |
|---|---|
| API | Express 5, helmet, CORS allow-list from `CLIENT_URL` (comma-separated), JSON limit, morgan, 404 and error handlers, graceful shutdown |
| Contract | `{ success, status, message, data }`; errors add `error: { code, details }` (same as `backend-expressjs`) |
| Data | Mongoose model with UUID ids, soft delete and timestamps; repository switches to an in-memory store with seed data when `MONGODB_URI` is empty; `npm run seed` fills MongoDB |
| Client | Axios instance that unwraps the envelope and normalises errors; per-resource API module; page with create, status toggle, delete, loading/empty/error states; health badge; SPA rewrites for Vercel and Netlify |
| Config | Every env var read only in `server/src/config/constants.js`; `.env.example` files list them all |
| Single host option | `SERVE_CLIENT=true` serves `client/dist` from the API for one-service deploys |

## Extending during the build

Work in vertical slices (one demo step through UI, API and data). Recipes in `references/extending.md`:

- add another resource (copy the five server files and the API module, register the route, add a test)
- add relations, search, file uploads, quick demo auth, real-time updates, or a streaming AI response
- switch the seed data to tell the demo story

Rules while extending: keep the envelope, validate every write, add one test per new endpoint, and keep `npm test` green before each merge.

## Files

- `scripts/scaffold_mern_mvp.py` - the generator (standard library only; pins current package versions)
- `references/extending.md` - recipes for the most common hackathon additions

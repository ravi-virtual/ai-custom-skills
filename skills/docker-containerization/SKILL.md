---
name: docker-containerization
description: Containerizes Node.js, Express, React/Vite and MERN apps with production-grade Dockerfiles and Docker Compose - multi-stage builds, production-only dependencies, non-root user, health checks, .dockerignore, nginx serving the SPA with an /api proxy, a compose stack with MongoDB and health-gated startup - plus fixes for common Docker errors. Use when the user wants to Dockerize an app, write or review a Dockerfile or docker-compose file, run the full stack locally with one command, shrink an image, deploy a container to Render, Railway, Fly.io or a VPS, or debug a container that will not build, start, connect to the database or serve routes.
---

# Docker Containerization

## Generate

```bash
python scripts/scaffold_docker.py [project-dir] [--port 5000] [--health-path /api/health] [--node 24]
```

- **client/ + server/ (MERN):** `server/Dockerfile`, `client/Dockerfile` + `client/nginx.conf`, both `.dockerignore` files, and `compose.prod.yaml` (MongoDB, API, web). Run `docker compose -f compose.prod.yaml up --build` and open http://localhost:8080. nginx serves the built SPA, falls back to `index.html` for client routes, caches hashed assets, and proxies `/api/` to the API container, so the browser sees one origin and CORS is not involved.
- **Single Node app:** a root `Dockerfile` with a build stage when `npm run build` exists.
- The start command comes from the `start` script. Existing files are kept unless `--force`.

Generated files were checked for structure (compose parsed, health-check command run against a live server); the images themselves were not built in this repository's test environment, so run `docker compose ... up --build` once before relying on them.

## What makes these images production-grade

| Practice | Why |
|---|---|
| Multi-stage build; `npm ci --omit=dev` | Small image, no build tools or devDependencies in production |
| `COPY package*.json` before the source | Dependency layer is cached until the lockfile changes: rebuilds take seconds |
| `.dockerignore` (node_modules, .env, .git, tests) | Faster builds; secrets and host-built binaries never enter the image |
| `USER node` | A compromised process is not root |
| `HEALTHCHECK` hitting `/api/health` | Compose and orchestrators wait for a healthy API and restart a broken one |
| Config via environment (`PORT`, `MONGODB_URI`, ...) | One image for every environment; secrets injected at run time, never baked in |
| `node:<version>-alpine` pinned to a major | Reproducible and small; switch to `-slim` (Debian) if a native module fails on Alpine |

## Rules

- Never `COPY .env` or put secrets in `ARG`/`ENV`: they persist in image layers. Pass them at run time (`--env-file`, compose `env_file`, the host's secret settings).
- `VITE_*` variables are compiled into the client bundle at **build** time; they are public. Pass them as build args, never secrets.
- Bind the server to `0.0.0.0` (Express does by default) and read `PORT` from the environment; hosts set it.
- Use service names, not `localhost`, between containers: `mongodb://mongo:27017/app`, `http://server:5000`.
- Persist database data in a named volume; containers are disposable.
- One process per container. Use compose for several services, not a process manager inside one image.
- Rebuild after dependency changes: `docker compose up --build`.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `npm ci` fails in the build | No or outdated `package-lock.json` | Commit an up-to-date lockfile; the generator falls back to `npm install` only when none exists |
| `Cannot find module` at start | Module in devDependencies, or a build output not copied | Move it to dependencies, or copy the build stage output |
| API cannot reach MongoDB (`ECONNREFUSED 127.0.0.1:27017`) | `localhost` inside a container means the container itself | Use `mongodb://mongo:27017/...`; wait for health with `depends_on: condition: service_healthy` |
| Page refresh on `/tasks` returns 404 | Server does not fall back to `index.html` | `try_files $uri $uri/ /index.html` (in the generated nginx.conf) |
| Frontend calls `localhost:5000` in production | `VITE_API_URL` baked in at build time | Rebuild with the right build arg (`/api` behind nginx, or the public API URL) |
| Works locally, `exec format error` on the server | Image built for a different CPU (Apple Silicon vs x86) | `docker buildx build --platform linux/amd64 ...` |
| Native module (bcrypt, sharp) fails on Alpine | musl vs glibc | Use `node:<v>-slim`, or `bcryptjs` instead of `bcrypt` |
| Image is huge | devDependencies, no `.dockerignore`, single stage | Use the generated multi-stage files; check with `docker image ls` and `docker history` |
| Container exits immediately | Crash at startup | `docker compose logs server`; run `docker run -it --entrypoint sh <image>` to inspect |

## Deploying containers

Render, Railway and Fly.io build from the Dockerfile directly (point the service at `server/` or the repo root). On a VPS: install Docker, copy the repo or pull images from a registry, run `docker compose -f compose.prod.yaml up -d`, and put a reverse proxy with HTTPS (Caddy is simplest) in front. More in `references/compose-and-deploy.md`.

## Files

- `scripts/scaffold_docker.py` - Dockerfiles, nginx config, compose stack, .dockerignore (standard library only)
- `references/compose-and-deploy.md` - dev compose with hot reload, registries, VPS with Caddy, image size and security scanning

#!/usr/bin/env python3
"""scaffold_docker.py - production Dockerfiles and a compose stack for Node / MERN projects.

Usage:
  python scaffold_docker.py [PROJECT_DIR] [--server-dir server] [--client-dir client]
                            [--port 5000] [--health-path /api/health] [--node 24] [--force]

Layouts:
  client + server folders  -> server/Dockerfile (Node API), client/Dockerfile (Vite build served by
                              nginx with SPA fallback and /api proxied to the server),
                              compose.prod.yaml (mongo + server + client), .dockerignore files
  single Node app (root)   -> Dockerfile + .dockerignore at the root (build step if a build script exists)
Start command comes from the package.json "start" script. Images run as the non-root node user,
install production dependencies only, and have a HEALTHCHECK. Never overwrites without --force.
Standard library only.
"""
import argparse
import json
import os
import shlex
import sys

DOCKERIGNORE = """node_modules
npm-debug.log*
.env
.env.*
!.env.example
.git
.gitignore
Dockerfile*
.dockerignore
coverage
dist
tests
test
**/*.test.*
**/*.spec.*
playwright-report
test-results
.DS_Store
"""

CLIENT_DOCKERIGNORE = DOCKERIGNORE.replace("dist\n", "")


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def start_cmd(pkg, fallback="node src/server.js"):
    start = (pkg or {}).get("scripts", {}).get("start", "") or fallback
    parts = shlex.split(start)
    if parts and parts[0] in ("node", "npm", "npx"):
        return json.dumps(parts)
    return json.dumps(["npm", "start"])


def install_line(d, prod=True):
    has_lock = os.path.exists(os.path.join(d, "package-lock.json"))
    if has_lock:
        return "RUN npm ci --omit=dev" if prod else "RUN npm ci"
    return "RUN npm install --omit=dev" if prod else "RUN npm install"


def healthcheck(port, path):
    return ('HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \\\n'
            f'  CMD node -e "fetch(\'http://localhost:\'+(process.env.PORT||{port})+\'{path}\')'
            '.then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"')


def server_dockerfile(d, node, port, health_path):
    pkg = load(os.path.join(d, "package.json"))
    return f"""# syntax=docker/dockerfile:1
# API image: production dependencies only, non-root user, health check.
FROM node:{node}-alpine AS deps
WORKDIR /app
COPY package*.json ./
{install_line(d)}

FROM node:{node}-alpine
ENV NODE_ENV=production PORT={port}
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY --chown=node:node . .
USER node
EXPOSE {port}
{healthcheck(port, health_path)}
CMD {start_cmd(pkg)}
"""


def client_dockerfile(d, node):
    return f"""# syntax=docker/dockerfile:1
# Build the Vite app, then serve the static files with nginx.
FROM node:{node}-alpine AS build
WORKDIR /app
COPY package*.json ./
{install_line(d, prod=False)}
COPY . .
# Baked in at build time. "/api" works behind the nginx proxy below; pass a full URL for a separate API host.
ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -qO- http://localhost/ >/dev/null || exit 1
"""


def nginx_conf(port):
    return f"""server {{
  listen 80;
  server_name _;
  root /usr/share/nginx/html;
  index index.html;

  # API requests go to the server container (same origin: no CORS needed).
  location /api/ {{
    proxy_pass http://server:{port};
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 60s;
  }}

  # Hashed build assets can be cached for a long time.
  location /assets/ {{
    expires 1y;
    add_header Cache-Control "public, immutable";
    try_files $uri =404;
  }}

  # SPA fallback: unknown paths serve index.html so client-side routes work on refresh.
  location / {{
    try_files $uri $uri/ /index.html;
  }}

  gzip on;
  gzip_types text/plain text/css application/javascript application/json image/svg+xml;
}}
"""


def compose(server_dir, client_dir, port, health_path, app):
    return f"""# Full stack: docker compose -f compose.prod.yaml up --build   then open http://localhost:8080
services:
  mongo:
    image: mongo:8
    restart: unless-stopped
    volumes:
      - mongo-data:/data/db
    healthcheck:
      test: ["CMD", "mongosh", "--quiet", "--eval", "db.runCommand({{ ping: 1 }})"]
      interval: 5s
      timeout: 5s
      retries: 20

  server:
    build: ./{server_dir}
    restart: unless-stopped
    environment:
      NODE_ENV: production
      PORT: "{port}"
      MONGODB_URI: mongodb://mongo:27017/{app}
      CLIENT_URL: http://localhost:8080
    env_file:
      - path: ./{server_dir}/.env
        required: false
    depends_on:
      mongo:
        condition: service_healthy
    ports:
      - "{port}:{port}"

  client:
    build:
      context: ./{client_dir}
      args:
        VITE_API_URL: /api
    restart: unless-stopped
    depends_on:
      server:
        condition: service_healthy
    ports:
      - "8080:80"

volumes:
  mongo-data:
"""


def single_dockerfile(d, node, port, health_path):
    pkg = load(os.path.join(d, "package.json")) or {}
    has_build = "build" in pkg.get("scripts", {})
    build_stage = f"""FROM node:{node}-alpine AS build
WORKDIR /app
COPY package*.json ./
{install_line(d, prod=False)}
COPY . .
RUN npm run build

""" if has_build else ""
    copy_build = "COPY --from=build --chown=node:node /app/dist ./dist\n" if has_build else ""
    return f"""# syntax=docker/dockerfile:1
{build_stage}FROM node:{node}-alpine AS deps
WORKDIR /app
COPY package*.json ./
{install_line(d)}

FROM node:{node}-alpine
ENV NODE_ENV=production PORT={port}
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY --chown=node:node . .
{copy_build}USER node
EXPOSE {port}
{healthcheck(port, health_path)}
CMD {start_cmd(pkg, "node index.js")}
"""


def write(path, content, force, written, skipped):
    if os.path.exists(path) and not force:
        skipped.append(path)
        return
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    written.append(path)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("project", nargs="?", default=".")
    p.add_argument("--server-dir", default="server")
    p.add_argument("--client-dir", default="client")
    p.add_argument("--port", type=int, default=5000)
    p.add_argument("--health-path", default="/api/health")
    p.add_argument("--node", default="24")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)

    root = os.path.abspath(a.project)
    if not os.path.isfile(os.path.join(root, "package.json")) and not os.path.isdir(os.path.join(root, a.server_dir)):
        print(f"error: no package.json or {a.server_dir}/ in {root}", file=sys.stderr)
        sys.exit(1)
    sdir, cdir = os.path.join(root, a.server_dir), os.path.join(root, a.client_dir)
    written, skipped = [], []
    app = os.path.basename(root).lower().replace(" ", "-") or "app"

    if os.path.isfile(os.path.join(sdir, "package.json")):
        write(os.path.join(sdir, "Dockerfile"), server_dockerfile(sdir, a.node, a.port, a.health_path), a.force, written, skipped)
        write(os.path.join(sdir, ".dockerignore"), DOCKERIGNORE, a.force, written, skipped)
        if os.path.isfile(os.path.join(cdir, "package.json")):
            write(os.path.join(cdir, "Dockerfile"), client_dockerfile(cdir, a.node), a.force, written, skipped)
            write(os.path.join(cdir, "nginx.conf"), nginx_conf(a.port), a.force, written, skipped)
            write(os.path.join(cdir, ".dockerignore"), CLIENT_DOCKERIGNORE, a.force, written, skipped)
            write(os.path.join(root, "compose.prod.yaml"), compose(a.server_dir, a.client_dir, a.port, a.health_path, app),
                  a.force, written, skipped)
        mode = "client + server" if os.path.isfile(os.path.join(cdir, "package.json")) else "server only"
    else:
        write(os.path.join(root, "Dockerfile"), single_dockerfile(root, a.node, a.port, a.health_path), a.force, written, skipped)
        write(os.path.join(root, ".dockerignore"), DOCKERIGNORE, a.force, written, skipped)
        mode = "single app"

    print(f"Layout: {mode}")
    for w in written:
        print(f"  wrote {os.path.relpath(w, root)}")
    for s in skipped:
        print(f"  kept  {os.path.relpath(s, root)} (exists; --force to overwrite)")
    if mode == "client + server":
        print("\nRun: docker compose -f compose.prod.yaml up --build   ->  http://localhost:8080")
    else:
        print(f"\nRun: docker build -t {app} . && docker run --rm -p {a.port}:{a.port} --env-file .env {app}")


if __name__ == "__main__":
    main()

# Compose and container deployment

## Development compose with hot reload

Production images are for deploys. For development, mount the source and run the dev server:

```yaml
# compose.dev.yaml   docker compose -f compose.dev.yaml up
services:
  mongo:
    image: mongo:8
    ports: ["27017:27017"]
    volumes: [mongo-data:/data/db]
  server:
    image: node:24-alpine
    working_dir: /app
    command: sh -c "npm install && npm run dev"
    volumes: [./server:/app, server-node-modules:/app/node_modules]
    environment:
      MONGODB_URI: mongodb://mongo:27017/dev
      CLIENT_URL: http://localhost:5173
    ports: ["5000:5000"]
    depends_on: [mongo]
  client:
    image: node:24-alpine
    working_dir: /app
    command: sh -c "npm install && npm run dev -- --host 0.0.0.0"
    volumes: [./client:/app, client-node-modules:/app/node_modules]
    environment:
      VITE_PROXY_TARGET: http://server:5000
    ports: ["5173:5173"]
volumes: { mongo-data: {}, server-node-modules: {}, client-node-modules: {} }
```
The named volumes for `node_modules` keep Linux-built modules separate from the host's. In a hackathon, running Node directly on the laptop is usually faster; use this when teammates' setups differ.

## Useful commands

```bash
docker compose -f compose.prod.yaml up --build -d    # build and start in the background
docker compose -f compose.prod.yaml ps                # status and health
docker compose -f compose.prod.yaml logs -f server    # follow logs
docker compose -f compose.prod.yaml exec server sh    # shell inside the API container
docker compose -f compose.prod.yaml down              # stop (add -v to delete the database volume)
docker image ls && docker history <image>             # size and layers
docker system prune                                   # reclaim disk (careful: removes stopped containers and dangling images)
```

## Registries

```bash
# GitHub Container Registry
echo "$GITHUB_TOKEN" | docker login ghcr.io -u <user> --password-stdin
docker build -t ghcr.io/<user>/<app>-api:1.0.0 server
docker push ghcr.io/<user>/<app>-api:1.0.0
```
In GitHub Actions use `docker/login-action`, `docker/build-push-action` with `cache-from: type=gha` and `permissions: packages: write`.

## VPS with HTTPS (Caddy)

Add to the compose file and point a domain's A record at the server:

```yaml
  caddy:
    image: caddy:2
    ports: ["80:80", "443:443"]
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - caddy-data:/data
    depends_on: [client]
```
```
# Caddyfile
app.example.com {
  reverse_proxy client:80
}
```
Caddy obtains and renews certificates automatically. Remove the public `ports` from `server` and `mongo` so only Caddy is exposed, and add `caddy-data` to `volumes`.

## Security checks

- Scan images: `docker scout cves <image>` or `trivy image <image>`.
- Keep base images updated (rebuild regularly); pin majors, not `latest`.
- Do not expose MongoDB's port publicly; set a root user and password (`MONGO_INITDB_ROOT_USERNAME/PASSWORD`) when it is reachable from anywhere but the compose network.
- Read-only filesystem where possible (`read_only: true` plus a `tmpfs` for `/tmp`).

## Image size targets

Node API on Alpine with production dependencies: typically 150 to 250 MB. nginx with a built SPA: about 50 MB. Much larger usually means devDependencies or the build context leaked in.

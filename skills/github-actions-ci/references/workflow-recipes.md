# Workflow recipes

Add these to the generated workflow as needed.

## MongoDB or Postgres service for integration tests

```yaml
  server:
    runs-on: ubuntu-latest
    services:
      mongo:
        image: mongo:8
        ports: ['27017:27017']
        options: >-
          --health-cmd "mongosh --quiet --eval 'db.runCommand({ ping: 1 })'"
          --health-interval 5s --health-timeout 5s --health-retries 10
    env:
      MONGODB_URI: mongodb://localhost:27017/test
```

```yaml
    services:
      postgres:
        image: postgres:17
        env: { POSTGRES_PASSWORD: postgres, POSTGRES_DB: test }
        ports: ['5432:5432']
        options: --health-cmd pg_isready --health-interval 5s --health-timeout 5s --health-retries 10
    env:
      DATABASE_URL: postgres://postgres:postgres@localhost:5432/test
```

## Node version matrix (libraries)

```yaml
    strategy:
      fail-fast: false
      matrix:
        node: [20, 22, 24]
    steps:
      - uses: actions/setup-node@v4
        with: { node-version: '${{ matrix.node }}', cache: npm }
```

## Extra caches

```yaml
      - uses: actions/cache@v4            # Playwright browsers
        with:
          path: ~/.cache/ms-playwright
          key: pw-${{ runner.os }}-${{ hashFiles('**/package-lock.json') }}
      - uses: actions/cache@v4            # mongodb-memory-server binaries
        with:
          path: ~/.cache/mongodb-binaries
          key: mongo-bin-${{ runner.os }}
```

## Run a job only when its folder changes

```yaml
on:
  pull_request:
    paths: ['client/**', '.github/workflows/ci.yml']
```
Path filters on required checks can block merges (a skipped required job never reports). For monorepos, prefer `dorny/paths-filter` inside one workflow, or keep jobs unfiltered if they are fast.

## Upload test artifacts on failure

```yaml
      - if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: test-output-${{ github.job }}
          path: |
            coverage/
            playwright-report/
          retention-days: 7
```

## Scheduled run (nightly e2e, dependency audit)

```yaml
on:
  schedule:
    - cron: '17 3 * * *'   # 03:17 UTC daily; avoid minute 0
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 24 }
      - run: npm audit --omit=dev --audit-level=high
```

## Release on tag

```yaml
on:
  push:
    tags: ['v*.*.*']
permissions:
  contents: write
jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - run: python3 path/to/changelog.py --since "$(git describe --tags --abbrev=0 HEAD^)" --version "${GITHUB_REF_NAME}" > notes.md
      - run: gh release create "$GITHUB_REF_NAME" --notes-file notes.md
        env:
          GH_TOKEN: ${{ github.token }}
```
`changelog.py` is in the `git-team-workflow` skill.

## Reusable workflow

```yaml
# .github/workflows/node-check.yml
on:
  workflow_call:
    inputs:
      dir: { type: string, required: true }
jobs:
  check:
    runs-on: ubuntu-latest
    defaults: { run: { working-directory: '${{ inputs.dir }}' } }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 24, cache: npm, cache-dependency-path: '${{ inputs.dir }}/package-lock.json' }
      - run: npm ci
      - run: npm test
# caller: jobs: { server: { uses: ./.github/workflows/node-check.yml, with: { dir: server } } }
```

## Debugging a run

- Re-run with debug logging: "Re-run jobs", tick "Enable debug logging" (sets `ACTIONS_STEP_DEBUG`).
- Reproduce locally with the same Node version and `CI=true npm ci && npm test`.
- `act` (nektos/act) can run workflows in Docker locally for quick YAML checks.

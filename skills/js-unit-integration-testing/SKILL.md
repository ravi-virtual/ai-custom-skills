---
name: js-unit-integration-testing
description: Writes and fixes fast unit and integration tests for JavaScript and TypeScript web apps - Vitest or Jest for logic, React Testing Library for components and hooks, Supertest for Express APIs, mongodb-memory-server or an in-memory repository for database tests, MSW or module mocks for network calls - plus a gap report that lists source files and Express routes with no tests. Use when the user wants to add tests to a React, Node, Express or MERN project, asks what to test, needs a test for a component, hook, reducer, controller or endpoint, has a failing or flaky unit test, wants coverage, or wants to work test-first. For browser end-to-end tests use playwright-e2e-testing; for test planning use qa-test-strategy.
---

# JS Unit and Integration Testing

Most confidence per minute comes from **API integration tests** (Supertest against the real Express app) and **component tests** of the screens on the demo path; keep pure unit tests for logic with branches. Browser e2e tests are a thin top layer (`playwright-e2e-testing`).

## Workflow

1. **Find the gaps:** `python scripts/test_gap_report.py <project-dir>` lists source files without a matching test file and Express routes (`router.get('/path')`) never mentioned in any test. Start with routes and screens on the demo path.
2. **Pick the runner the project already has.** New projects: Vitest for Vite/React and ESM code; `node:test` or Vitest for CommonJS Express. Do not add a second runner.
3. **Write the test first when fixing a bug:** reproduce it as a failing test, fix, watch it pass.
4. **Run:** `npx vitest` (watch), `npx vitest run --coverage`, `node --test`, or `npm test`. Run the single file while iterating.
5. **Keep them fast and isolated:** each test sets up its own data; no test depends on order; no real network or shared database.

## What to test where

| Layer | Tool | Test |
|---|---|---|
| Express routes | Supertest on the exported `app` (not a listening server) | Status, envelope shape, validation errors (400 with details), not found (404), auth (401/403), the happy path round trip |
| Controllers/services with logic | Unit test with the repository mocked | Branches and edge cases: empty, boundary values, error from the data layer |
| Database queries | mongodb-memory-server or a test database; or the app's in-memory repository | Filters, sorting, soft delete, unique indexes. Reset data in `beforeEach`. |
| React components | React Testing Library | What the user sees and does: render, find by role/label, type, click, expect text. Loading, empty and error states. |
| Hooks | `renderHook` from Testing Library | Returned state over time, with the API mocked |
| Redux slices / reducers | Plain unit tests | `reducer(state, action)` outputs; thunks with a mocked API |
| Pure utilities | Unit tests, table-driven (`it.each`) | Inputs and outputs incl. edge cases |

## Rules

- **Query like a user:** `getByRole('button', { name: 'Save' })` > `getByLabelText` > `getByText` > `getByTestId`. Use `findBy...` for async UI; never fixed sleeps.
- **Mock at the boundary:** mock the API module (`vi.mock('../api/taskApi')`) or the network (MSW), not React internals or your own component's functions. In Express tests, mock third-party services (payments, email, AI), not your own routes.
- **Assert behaviour, not implementation:** output, rendered text, HTTP response, stored data. No assertions on private state or call order unless that is the contract.
- **One reason to fail per test**, with a name that says the behaviour: `returns 400 when title is missing`.
- **Clean state:** `vi.resetAllMocks()` / `beforeEach` resets; unique test data; fake timers (`vi.useFakeTimers()`) for time logic and restore them.
- **Coverage is a flashlight, not a target:** look at uncovered branches on critical code; do not write tests for getters to raise a number. A reasonable gate: 70% lines on `server/src` and the feature folders.
- **Flaky test?** Look for shared state, real timers, unawaited promises (`act` warnings), random data without a seed, or real network. Fix the cause; do not add retries to unit tests.

## Snippets

Copy-ready setups and examples (Vitest config, RTL with router and Redux providers, MSW handlers, Supertest with auth, mongodb-memory-server, Jest for CommonJS, coverage settings, fake timers, testing file uploads) are in `references/patterns.md`.

## Files

- `scripts/test_gap_report.py` - untested source files and Express routes with no test mention (standard library only)
- `references/patterns.md` - copy-ready test setups and examples

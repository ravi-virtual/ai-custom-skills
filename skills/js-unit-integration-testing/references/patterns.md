# Test patterns (copy-ready)

Install only what the project needs. Versions current at the time of writing: vitest 5, @testing-library/react 16, jsdom 31, supertest 7, msw 2, mongodb-memory-server 11.

## Vitest for a Vite + React client

```bash
npm i -D vitest jsdom @testing-library/react @testing-library/jest-dom @testing-library/user-event
```

```js
// vite.config.js
export default defineConfig({
  plugins: [react()],
  test: { environment: 'jsdom', setupFiles: './src/test/setup.js', globals: true,
          coverage: { provider: 'v8', include: ['src/**/*.{js,jsx,ts,tsx}'], thresholds: { lines: 70 } } },
});
// src/test/setup.js
import '@testing-library/jest-dom/vitest';
```

Scripts: `"test": "vitest run"`, `"test:watch": "vitest"`, `"coverage": "vitest run --coverage"` (needs `@vitest/coverage-v8`).

## Component test with user events

```jsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import LoginForm from './LoginForm';

it('shows an error for a wrong password', async () => {
  const user = userEvent.setup();
  const onSubmit = vi.fn().mockRejectedValue(new Error('Invalid credentials'));
  render(<LoginForm onSubmit={onSubmit} />);
  await user.type(screen.getByLabelText('Email'), 'a@b.co');
  await user.type(screen.getByLabelText('Password'), 'wrong');
  await user.click(screen.getByRole('button', { name: 'Log in' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Invalid credentials');
});
```

## Render with providers (router, Redux)

```jsx
// src/test/render.jsx
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import rootReducer from '../store/rootReducer';

export function renderWithProviders(ui, { route = '/', preloadedState } = {}) {
  const store = configureStore({ reducer: rootReducer, preloadedState });
  return { store, ...render(<Provider store={store}><MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter></Provider>) };
}
```

## Mocking the API layer

Module mock (simplest):
```js
import * as api from '../api/taskApi';
vi.mock('../api/taskApi');
beforeEach(() => vi.resetAllMocks());
api.listTasks.mockResolvedValue([{ id: '1', title: 'A', status: 'todo' }]);
```

Network mock with MSW (tests the Axios layer too):
```js
// src/test/server.js
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';
export const server = setupServer(
  http.get('/api/tasks', () => HttpResponse.json({ success: true, status: 200, message: 'ok', data: { tasks: [] } })),
);
// setup.js
beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
// in a test: server.use(http.get('/api/tasks', () => HttpResponse.json({ success: false, message: 'Boom' }, { status: 500 })));
```
In jsdom, relative URLs need a base: set `axios.create({ baseURL: 'http://localhost/api' })` in tests, or match the full URL in handlers.

## Hook test

```js
import { renderHook, waitFor } from '@testing-library/react';
const { result } = renderHook(() => useTasks());
await waitFor(() => expect(result.current.loading).toBe(false));
expect(result.current.items).toHaveLength(2);
```

## Redux Toolkit slice and thunk

```js
expect(tasksReducer(undefined, { type: '@@INIT' })).toEqual({ items: [], loading: false, error: null });
const store = configureStore({ reducer: { tasks: tasksReducer } });
api.listTasks.mockResolvedValue([{ id: '1' }]);
await store.dispatch(fetchTasks());
expect(store.getState().tasks.items).toHaveLength(1);
```

## Express API with Supertest

Export the app without calling `listen` (`module.exports = app`; `server.js` listens). Then:

```js
const request = require('supertest');
const app = require('../src/app');

test('POST /api/tasks validates input', async () => {
  const res = await request(app).post('/api/tasks').send({}).expect(400);
  assert.equal(res.body.error.code, 'VALIDATION_ERROR');
});

test('protected route needs a token', async () => {
  await request(app).get('/api/me').expect(401);
  const token = signTestToken({ id: 'u1', role: 'user' }); // helper using the test JWT secret
  await request(app).get('/api/me').set('Authorization', `Bearer ${token}`).expect(200);
});

test('file upload', async () => {
  await request(app).post('/api/files').attach('file', Buffer.from('a,b\n1,2'), 'data.csv').expect(201);
});
```

Runner choice: `node:test` + `node:assert/strict` needs no dependency (CommonJS friendly, `node --test`). Jest: `npm i -D jest`, `"test": "jest"`, use `expect`. Vitest works for ESM servers (`"type": "module"`).

## MongoDB integration tests

```js
const { MongoMemoryServer } = require('mongodb-memory-server');
const mongoose = require('mongoose');
let mongo;
before(async () => { mongo = await MongoMemoryServer.create(); await mongoose.connect(mongo.getUri()); });
beforeEach(async () => { await Promise.all(Object.values(mongoose.connection.collections).map((c) => c.deleteMany({}))); });
after(async () => { await mongoose.disconnect(); await mongo.stop(); });
```
It downloads a MongoDB binary on first run (cache it in CI with `actions/cache` on `~/.cache/mongodb-binaries`). If downloads are blocked, use a `mongo` service container in CI or the app's in-memory repository for route tests.

## Time, randomness and environment

```js
vi.useFakeTimers(); vi.setSystemTime(new Date('2026-01-01T10:00:00Z')); /* ... */ vi.useRealTimers();
vi.spyOn(Math, 'random').mockReturnValue(0.42);
vi.stubEnv('VITE_API_URL', 'http://test/api');   // restore with vi.unstubAllEnvs()
```

## Table-driven unit tests

```js
it.each([
  ['', false], ['a@b.co', true], ['no-at-sign', false], ['x@y', false],
])('isEmail(%j) is %s', (input, expected) => expect(isEmail(input)).toBe(expected));
```

## Common failures

| Symptom | Fix |
|---|---|
| `act(...)` warning | Await the UI change with `findBy...` or `waitFor`; don't leave promises resolving after the test ends |
| Test passes alone, fails in the suite | Shared module state or mocks: `vi.resetAllMocks()`, reset stores and in-memory data in `beforeEach` |
| `ReferenceError: document is not defined` | Set `environment: 'jsdom'` (or `// @vitest-environment jsdom` at the top of the file) |
| Jest cannot parse `import` / JSX | Use Vitest for Vite projects, or configure Babel/`ts-jest` for Jest |
| Supertest hangs / open handles | Test the exported `app`, not a listening server; close DB connections in `after` |
| Mongoose "buffering timed out" | The test never connected: connect in `before`, or use the in-memory repository |

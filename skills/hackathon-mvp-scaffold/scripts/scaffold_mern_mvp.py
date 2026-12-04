#!/usr/bin/env python3
"""scaffold_mern_mvp.py - generate a runnable, tested, deploy-ready MERN MVP for a hackathon.

Usage:
  python scaffold_mern_mvp.py --name my-app [--resource Task] [--with-ai] [--out DIR] [--force]

Creates DIR (default ./<name>) with:
  client/   React 19 + Vite + React Router + Axios; list/create/update/delete page with
            loading, empty and error states; Vitest + Testing Library test; vercel.json and
            Netlify _redirects for SPA routing
  server/   Express 5 + Mongoose; /api/health and full CRUD for the resource; standard
            { success, status, message, data } envelope; validation; error handler;
            in-memory store with seed data when MONGODB_URI is empty (demo never needs a DB);
            node:test + Supertest tests; render.yaml blueprint
  --with-ai adds POST /api/ai/generate (Anthropic SDK, mock mode without a key) and an AI page
  Root: npm scripts (dev runs both), CI workflow, docker-compose for local MongoDB, README.

Never overwrites existing files unless --force. Standard library only.
"""
import argparse
import os
import re
import sys

VERSIONS = {
    "express": "^5.3.0", "mongoose": "^9.13.2", "cors": "^2.8.6", "helmet": "^8.3.0",
    "morgan": "^1.12.1", "supertest": "^7.3.2", "@anthropic-ai/sdk": "^1.17.0",
    "react": "^19.3.1", "react-dom": "^19.3.1", "react-router-dom": "^7.18.7", "axios": "^1.22.0",
    "vite": "^8.4.1", "@vitejs/plugin-react": "^6.3.1", "vitest": "^5.1.2", "jsdom": "^31.0.1",
    "@testing-library/react": "^16.3.3", "@testing-library/jest-dom": "^8.0.0",
    "concurrently": "^10.1.0",
}


def plural(word):
    if re.search(r"(s|x|z|ch|sh)$", word):
        return word + "es"
    if re.search(r"[^aeiou]y$", word):
        return word[:-1] + "ies"
    return word + "s"


def deps(*names):
    return ",\n".join(f'    "{n}": "{VERSIONS[n]}"' for n in names)


# ---------------------------------------------------------------- root files
ROOT = {
"package.json": '''{
  "name": "__APP__",
  "private": true,
  "version": "0.1.0",
  "scripts": {
    "postinstall": "npm install --prefix server && npm install --prefix client",
    "dev": "concurrently -n api,web -c blue,magenta \\"npm run dev --prefix server\\" \\"npm run dev --prefix client\\"",
    "build": "npm run build --prefix client",
    "start": "npm start --prefix server",
    "test": "npm test --prefix server && npm test --prefix client",
    "seed": "npm run seed --prefix server"
  },
  "devDependencies": {
__ROOTDEPS__
  },
  "engines": { "node": ">=20.12" }
}
''',
".gitignore": '''node_modules/
dist/
coverage/
.env
.env.local
*.log
.DS_Store
playwright-report/
test-results/
''',
".nvmrc": "lts/*\n",
"docker-compose.yml": '''# Local MongoDB for development (optional: without MONGODB_URI the API uses an in-memory store).
# Start: docker compose up -d   then set MONGODB_URI=mongodb://localhost:27017/__APP__ in server/.env
services:
  mongo:
    image: mongo:8
    ports:
      - "27017:27017"
    volumes:
      - mongo-data:/data/db
volumes:
  mongo-data:
''',
"render.yaml": '''# Render blueprint for the API (Dashboard: New > Blueprint, pick this repo).
services:
  - type: web
    name: __APP__-api
    runtime: node
    rootDir: server
    buildCommand: npm install
    startCommand: npm start
    healthCheckPath: /api/health
    envVars:
      - key: NODE_ENV
        value: production
      - key: MONGODB_URI
        sync: false
      - key: CLIENT_URL
        sync: false
__RENDER_AI__''',
".github/workflows/ci.yml": '''name: CI

on:
  push:
    branches: [main]
  pull_request:

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test-and-build:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 24
          cache: npm
          cache-dependency-path: |
            package-lock.json
            server/package-lock.json
            client/package-lock.json
      - run: npm ci --ignore-scripts
      - run: npm ci --prefix server
      - run: npm ci --prefix client
      - run: npm test
      - run: npm run build
''',
"README.md": '''# __APP__

> One-line pitch: For [who], __APP__ [does what] so that [outcome].

## Demo

- Live app: [frontend URL]
- API health: [API URL]/api/health
- Video: [backup video link]

## Run locally

Requires Node 20.12 or newer.

```bash
npm install          # installs root, server and client
cp server/.env.example server/.env
cp client/.env.example client/.env
npm run dev          # API on http://localhost:5000, web on http://localhost:5173
npm test             # server + client tests
```

Without `MONGODB_URI` the API keeps data in memory and starts with seed data, so the demo works with no database. For MongoDB, run `docker compose up -d` and set `MONGODB_URI=mongodb://localhost:27017/__APP__` in `server/.env`, then `npm run seed`.

## API

All responses use `{ success, status, message, data }`; errors add `error: { code, details }`.

| Method | Path | Body |
|---|---|---|
| GET | /api/health | - |
| GET | /api/__resources__?status=todo | - |
| GET | /api/__resources__/:id | - |
| POST | /api/__resources__ | `{ title, description?, status? }` |
| PATCH | /api/__resources__/:id | any of `{ title, description, status }` |
| DELETE | /api/__resources__/:id | - |
__README_AI__
## Deploy

- **API (Render):** New > Blueprint with `render.yaml`, or a Web Service with root `server`, build `npm install`, start `npm start`. Set `MONGODB_URI` (MongoDB Atlas) and `CLIENT_URL` (your frontend URL).
- **Frontend (Vercel or Netlify):** root `client`, build `npm run build`, output `dist`. Set `VITE_API_URL` to `https://<your-api>/api`. SPA routing is handled by `client/vercel.json` and `client/public/_redirects`.

## Tech

React 19, Vite, React Router, Axios, Express 5, Mongoose, Node test runner, Vitest, Testing Library.

## Team

- [Name] - [role]
''',
}

# ---------------------------------------------------------------- server files
SERVER = {
"package.json": '''{
  "name": "__APP__-server",
  "private": true,
  "version": "0.1.0",
  "main": "src/server.js",
  "scripts": {
    "dev": "node --watch src/server.js",
    "start": "node src/server.js",
    "test": "node --test",
    "seed": "node src/seed/seed.js"
  },
  "dependencies": {
__SERVERDEPS__
  },
  "devDependencies": {
__SERVERDEVDEPS__
  },
  "engines": { "node": ">=20.12" }
}
''',
".env.example": '''PORT=5000
NODE_ENV=development
# Leave empty to use the in-memory store with seed data (fine for demos).
MONGODB_URI=
# Comma-separated list of allowed frontend origins.
CLIENT_URL=http://localhost:5173
# true: the API also serves client/dist (single-service deploy after npm run build).
SERVE_CLIENT=false
__ENV_AI__''',
"src/config/constants.js": '''const path = require('path');

// Load server/.env when present (Node 20.12+). Hosts inject env vars directly.
try {
  process.loadEnvFile(path.join(__dirname, '..', '..', '.env'));
} catch {
  /* no .env file: use the real environment */
}

const env = process.env;

// The only place that reads process.env.
const config = Object.freeze({
  NODE_ENV: env.NODE_ENV || 'development',
  IS_TEST: env.NODE_ENV === 'test',
  PORT: Number(env.PORT) || 5000,
  MONGODB_URI: env.MONGODB_URI || '',
  CLIENT_URLS: (env.CLIENT_URL || 'http://localhost:5173').split(',').map((u) => u.trim()).filter(Boolean),
  SERVE_CLIENT: env.SERVE_CLIENT === 'true',
__CONFIG_AI__});

const ResponseCodes = Object.freeze({
  OK: 200, CREATED: 201, BAD_REQUEST: 400, NOT_FOUND: 404,
  UNPROCESSABLE: 422, TOO_MANY_REQUESTS: 429, SERVER_ERROR: 500, BAD_GATEWAY: 502,
});

const ErrorCodes = Object.freeze({
  VALIDATION_ERROR: 'VALIDATION_ERROR', NOT_FOUND: 'NOT_FOUND', SERVER_ERROR: 'SERVER_ERROR',
  BAD_JSON: 'BAD_JSON', AI_ERROR: 'AI_ERROR', AI_REFUSED: 'AI_REFUSED', RATE_LIMITED: 'RATE_LIMITED',
});

const __RESOURCE___STATUSES = Object.freeze(['todo', 'doing', 'done']);

module.exports = { config, ResponseCodes, ErrorCodes, __RESOURCE___STATUSES };
''',
"src/config/db.js": '''const mongoose = require('mongoose');
const { config } = require('./constants');

/** Connects to MongoDB when MONGODB_URI is set. Returns true if connected, false for in-memory mode. */
async function connectDB() {
  if (!config.MONGODB_URI) {
    console.log('[db] MONGODB_URI not set: using the in-memory store with seed data');
    return false;
  }
  await mongoose.connect(config.MONGODB_URI, { serverSelectionTimeoutMS: 8000 });
  console.log('[db] connected to MongoDB');
  return true;
}

async function disconnectDB() {
  if (mongoose.connection.readyState !== 0) await mongoose.disconnect();
}

module.exports = { connectDB, disconnectDB };
''',
"src/utils/apiResponse.js": '''const { ResponseCodes, ErrorCodes } = require('../config/constants');

class ApiResponse {
  constructor(statusCode, message, data = {}) {
    this.statusCode = statusCode;
    this.success = statusCode < 400;
    this.message = message;
    this.data = data;
  }

  send(res) {
    return res.status(this.statusCode).json({
      success: this.success,
      status: this.statusCode,
      message: this.message,
      data: this.data,
    });
  }
}

const sendError = (res, {
  statusCode = ResponseCodes.SERVER_ERROR,
  message = 'Something went wrong',
  code = ErrorCodes.SERVER_ERROR,
  details = [],
} = {}) => res.status(statusCode).json({
  success: false,
  status: statusCode,
  message,
  error: { code, details },
});

/** Error with an HTTP status, thrown by services and turned into a response by the error handler. */
class AppError extends Error {
  constructor(statusCode, message, code = ErrorCodes.SERVER_ERROR, details = []) {
    super(message);
    this.statusCode = statusCode;
    this.code = code;
    this.details = details;
  }
}

module.exports = { ApiResponse, sendError, AppError };
''',
"src/models/__Resource__.js": '''const crypto = require('crypto');
const mongoose = require('mongoose');
const { __RESOURCE___STATUSES } = require('../config/constants');

const __resource__Schema = new mongoose.Schema(
  {
    _id: { type: String, default: () => crypto.randomUUID() },
    title: { type: String, required: true, trim: true, maxlength: 200 },
    description: { type: String, trim: true, maxlength: 2000, default: '' },
    status: { type: String, enum: __RESOURCE___STATUSES, default: 'todo', index: true },
    isDeleted: { type: Boolean, default: false, index: true },
  },
  {
    timestamps: true,
    versionKey: false,
    toJSON: {
      transform: (_doc, ret) => {
        ret.id = ret._id;
        delete ret._id;
        delete ret.isDeleted;
        return ret;
      },
    },
  },
);

module.exports = mongoose.models.__Resource__ || mongoose.model('__Resource__', __resource__Schema);
''',
"src/repositories/__resource__Repository.js": '''/*
 * Data access for __resources__. Uses MongoDB when connected, otherwise an in-memory store,
 * so the app runs (and demos) without a database. Controllers never touch Mongoose directly.
 */
const crypto = require('crypto');
const mongoose = require('mongoose');
const __Resource__ = require('../models/__Resource__');
const seed = require('../seed/seedData');

const memory = new Map();
const useMongo = () => mongoose.connection.readyState === 1;
const now = () => new Date().toISOString();
// Drop undefined fields so they never overwrite defaults or stored values.
const defined = (obj) => Object.fromEntries(Object.entries(obj).filter(([, v]) => v !== undefined));

function seedMemory() {
  memory.clear();
  for (const item of seed) {
    const id = crypto.randomUUID();
    memory.set(id, { id, description: '', status: 'todo', ...item, createdAt: now(), updatedAt: now() });
  }
}

function resetMemory() {
  memory.clear();
}

async function list({ status } = {}) {
  if (useMongo()) {
    const filter = { isDeleted: false, ...(status && { status }) };
    const docs = await __Resource__.find(filter).sort({ createdAt: -1 });
    return docs.map((d) => d.toJSON());
  }
  return [...memory.values()]
    .filter((x) => !status || x.status === status)
    .sort((a, b) => b.createdAt.localeCompare(a.createdAt));
}

async function getById(id) {
  if (useMongo()) {
    const doc = await __Resource__.findOne({ _id: id, isDeleted: false });
    return doc ? doc.toJSON() : null;
  }
  return memory.get(id) || null;
}

async function create(data) {
  if (useMongo()) return (await __Resource__.create(defined(data))).toJSON();
  const id = crypto.randomUUID();
  const item = { id, description: '', status: 'todo', ...defined(data), createdAt: now(), updatedAt: now() };
  memory.set(id, item);
  return item;
}

async function update(id, data) {
  if (useMongo()) {
    const doc = await __Resource__.findOneAndUpdate({ _id: id, isDeleted: false }, data, { returnDocument: 'after', runValidators: true });
    return doc ? doc.toJSON() : null;
  }
  const item = memory.get(id);
  if (!item) return null;
  const updated = { ...item, ...defined(data), updatedAt: now() };
  memory.set(id, updated);
  return updated;
}

async function remove(id) {
  if (useMongo()) {
    const doc = await __Resource__.findOneAndUpdate({ _id: id, isDeleted: false }, { isDeleted: true });
    return Boolean(doc);
  }
  return memory.delete(id);
}

module.exports = { list, getById, create, update, remove, seedMemory, resetMemory };
''',
"src/validators/__resource__Validator.js": '''const { __RESOURCE___STATUSES } = require('../config/constants');

const isStr = (v) => typeof v === 'string';

/** Returns a list of { field, message }; empty means valid. */
function validate__Resource__(body, { partial = false } = {}) {
  const errors = [];
  const allowed = ['title', 'description', 'status'];
  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return [{ field: 'body', message: 'Body must be a JSON object' }];
  }
  for (const key of Object.keys(body)) {
    if (!allowed.includes(key)) errors.push({ field: key, message: 'Unknown field' });
  }
  if (!partial || body.title !== undefined) {
    if (!isStr(body.title) || !body.title.trim()) errors.push({ field: 'title', message: 'Title is required' });
    else if (body.title.length > 200) errors.push({ field: 'title', message: 'Title must be at most 200 characters' });
  }
  if (body.description !== undefined && (!isStr(body.description) || body.description.length > 2000)) {
    errors.push({ field: 'description', message: 'Description must be text of at most 2000 characters' });
  }
  if (body.status !== undefined && !__RESOURCE___STATUSES.includes(body.status)) {
    errors.push({ field: 'status', message: `Status must be one of: ${__RESOURCE___STATUSES.join(', ')}` });
  }
  if (partial && Object.keys(body).length === 0) errors.push({ field: 'body', message: 'Nothing to update' });
  return errors;
}

module.exports = {
  validateCreate: (body) => validate__Resource__(body),
  validateUpdate: (body) => validate__Resource__(body, { partial: true }),
};
''',
"src/middleware/validate.js": '''const { sendError } = require('../utils/apiResponse');
const { ResponseCodes, ErrorCodes } = require('../config/constants');

/** Runs a validator (body => errors[]) and stops the request with 400 when it fails. */
const validate = (validator) => (req, res, next) => {
  const errors = validator(req.body);
  if (errors.length) {
    return sendError(res, {
      statusCode: ResponseCodes.BAD_REQUEST,
      message: 'Validation failed',
      code: ErrorCodes.VALIDATION_ERROR,
      details: errors,
    });
  }
  return next();
};

module.exports = validate;
''',
"src/middleware/notFound.js": '''const { sendError } = require('../utils/apiResponse');
const { ResponseCodes, ErrorCodes } = require('../config/constants');

module.exports = (req, res) => sendError(res, {
  statusCode: ResponseCodes.NOT_FOUND,
  message: `Route not found: ${req.method} ${req.originalUrl}`,
  code: ErrorCodes.NOT_FOUND,
});
''',
"src/middleware/errorHandler.js": '''const { sendError, AppError } = require('../utils/apiResponse');
const { ResponseCodes, ErrorCodes, config } = require('../config/constants');

// Express error handler: must keep four arguments and be registered last.
// eslint-disable-next-line no-unused-vars
module.exports = (err, req, res, next) => {
  if (err instanceof AppError) {
    return sendError(res, { statusCode: err.statusCode, message: err.message, code: err.code, details: err.details });
  }
  if (err.type === 'entity.parse.failed') {
    return sendError(res, { statusCode: ResponseCodes.BAD_REQUEST, message: 'Malformed JSON body', code: ErrorCodes.BAD_JSON });
  }
  if (err.name === 'ValidationError') {
    const details = Object.values(err.errors || {}).map((e) => ({ field: e.path, message: e.message }));
    return sendError(res, { statusCode: ResponseCodes.BAD_REQUEST, message: 'Validation failed', code: ErrorCodes.VALIDATION_ERROR, details });
  }
  if (!config.IS_TEST) console.error('[error]', err);
  return sendError(res, {
    statusCode: ResponseCodes.SERVER_ERROR,
    message: config.NODE_ENV === 'production' ? 'Something went wrong' : err.message,
  });
};
''',
"src/controllers/__Resource__Controller.js": '''const repo = require('../repositories/__resource__Repository');
const { ApiResponse, sendError } = require('../utils/apiResponse');
const { ResponseCodes, ErrorCodes, __RESOURCE___STATUSES } = require('../config/constants');

const notFound = (res) => sendError(res, {
  statusCode: ResponseCodes.NOT_FOUND, message: '__Resource__ not found', code: ErrorCodes.NOT_FOUND,
});

module.exports = {
  /** GET /api/__resources__?status= */
  async list(req, res, next) {
    try {
      const { status } = req.query;
      if (status && !__RESOURCE___STATUSES.includes(status)) {
        return sendError(res, { statusCode: ResponseCodes.BAD_REQUEST, message: 'Unknown status', code: ErrorCodes.VALIDATION_ERROR });
      }
      const __resources__ = await repo.list({ status });
      return new ApiResponse(ResponseCodes.OK, '__Resources__ fetched', { __resources__ }).send(res);
    } catch (err) {
      return next(err);
    }
  },

  /** GET /api/__resources__/:id */
  async get(req, res, next) {
    try {
      const __resource__ = await repo.getById(req.params.id);
      if (!__resource__) return notFound(res);
      return new ApiResponse(ResponseCodes.OK, '__Resource__ fetched', { __resource__ }).send(res);
    } catch (err) {
      return next(err);
    }
  },

  /** POST /api/__resources__ */
  async create(req, res, next) {
    try {
      const { title, description, status } = req.body;
      const __resource__ = await repo.create({ title: title.trim(), description, status });
      return new ApiResponse(ResponseCodes.CREATED, '__Resource__ created', { __resource__ }).send(res);
    } catch (err) {
      return next(err);
    }
  },

  /** PATCH /api/__resources__/:id */
  async update(req, res, next) {
    try {
      const data = { ...req.body };
      if (data.title) data.title = data.title.trim();
      const __resource__ = await repo.update(req.params.id, data);
      if (!__resource__) return notFound(res);
      return new ApiResponse(ResponseCodes.OK, '__Resource__ updated', { __resource__ }).send(res);
    } catch (err) {
      return next(err);
    }
  },

  /** DELETE /api/__resources__/:id */
  async remove(req, res, next) {
    try {
      const removed = await repo.remove(req.params.id);
      if (!removed) return notFound(res);
      return new ApiResponse(ResponseCodes.OK, '__Resource__ deleted', { id: req.params.id }).send(res);
    } catch (err) {
      return next(err);
    }
  },
};
''',
"src/routes/__resource__Routes.js": '''const express = require('express');
const controller = require('../controllers/__Resource__Controller');
const validate = require('../middleware/validate');
const { validateCreate, validateUpdate } = require('../validators/__resource__Validator');

const router = express.Router();

router.get('/', controller.list);
router.get('/:id', controller.get);
router.post('/', validate(validateCreate), controller.create);
router.patch('/:id', validate(validateUpdate), controller.update);
router.delete('/:id', controller.remove);

module.exports = router;
''',
"src/routes/index.js": '''const express = require('express');
const mongoose = require('mongoose');
const { ApiResponse } = require('../utils/apiResponse');
const { ResponseCodes } = require('../config/constants');
const __resource__Routes = require('./__resource__Routes');
__ROUTES_AI_IMPORT__
const router = express.Router();

router.get('/health', (req, res) => new ApiResponse(ResponseCodes.OK, 'OK', {
  status: 'ok',
  db: mongoose.connection.readyState === 1 ? 'mongodb' : 'memory',
  uptime: Math.round(process.uptime()),
}).send(res));

router.use('/__resources__', __resource__Routes);
__ROUTES_AI_USE__
module.exports = router;
''',
"src/app.js": '''const fs = require('fs');
const path = require('path');
const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const morgan = require('morgan');
const { config } = require('./config/constants');
const routes = require('./routes');
const notFound = require('./middleware/notFound');
const errorHandler = require('./middleware/errorHandler');

const app = express();

app.set('trust proxy', 1); // behind the host's proxy (Render, Railway, ...)
app.use(cors({
  origin(origin, cb) {
    // Allow tools without an Origin header (curl, health checks) and the listed frontends.
    if (!origin || config.CLIENT_URLS.includes(origin)) return cb(null, true);
    return cb(null, false);
  },
}));
app.use(helmet());
app.use(express.json({ limit: '1mb' }));
if (!config.IS_TEST) app.use(morgan(config.NODE_ENV === 'production' ? 'combined' : 'dev'));

app.use('/api', routes);

// Optional single-service deploy: serve the built client from the API (SERVE_CLIENT=true).
const clientDist = path.join(__dirname, '..', '..', 'client', 'dist');
if (config.SERVE_CLIENT && fs.existsSync(clientDist)) {
  app.use(express.static(clientDist));
  app.get(/^\\/(?!api\\/).*/, (req, res) => res.sendFile(path.join(clientDist, 'index.html')));
}

app.use(notFound);
app.use(errorHandler);

module.exports = app;
''',
"src/server.js": '''const app = require('./app');
const { config } = require('./config/constants');
const { connectDB, disconnectDB } = require('./config/db');
const repo = require('./repositories/__resource__Repository');

async function start() {
  const usingMongo = await connectDB();
  if (!usingMongo) repo.seedMemory();
  const server = app.listen(config.PORT, () => {
    console.log(`[api] listening on http://localhost:${config.PORT} (${config.NODE_ENV})`);
  });

  const shutdown = (signal) => {
    console.log(`[api] ${signal} received, shutting down`);
    server.close(async () => {
      await disconnectDB();
      process.exit(0);
    });
    setTimeout(() => process.exit(1), 10000).unref();
  };
  process.on('SIGTERM', () => shutdown('SIGTERM'));
  process.on('SIGINT', () => shutdown('SIGINT'));
}

start().catch((err) => {
  console.error('[api] failed to start:', err.message);
  process.exit(1);
});
''',
"src/seed/seedData.js": '''// Demo data: make it tell your story (real-looking names, numbers and states).
module.exports = [
  { title: 'Collect sample data for the demo', description: 'Realistic records that show the problem', status: 'done' },
  { title: 'Build the core flow', description: 'The 3 to 5 steps the judges will see', status: 'doing' },
  { title: 'Record the backup demo video', description: 'Upload unlisted and link it in the submission', status: 'todo' },
];
''',
"src/seed/seed.js": '''// Seeds MongoDB (requires MONGODB_URI). The in-memory store seeds itself on start.
const mongoose = require('mongoose');
const { connectDB, disconnectDB } = require('../config/db');
const __Resource__ = require('../models/__Resource__');
const seed = require('./seedData');

(async () => {
  const connected = await connectDB();
  if (!connected) {
    console.log('Set MONGODB_URI in server/.env to seed MongoDB.');
    process.exit(1);
  }
  await __Resource__.deleteMany({});
  await __Resource__.insertMany(seed);
  console.log(`Seeded ${seed.length} __resources__.`);
  await disconnectDB();
})().catch(async (err) => {
  console.error(err);
  if (mongoose.connection.readyState) await disconnectDB();
  process.exit(1);
});
''',
"tests/__resources__.test.js": '''process.env.NODE_ENV = 'test';
process.env.MONGODB_URI = '';

const { test, beforeEach } = require('node:test');
const assert = require('node:assert/strict');
const request = require('supertest');
const app = require('../src/app');
const repo = require('../src/repositories/__resource__Repository');

beforeEach(() => repo.resetMemory());

test('GET /api/health reports ok', async () => {
  const res = await request(app).get('/api/health').expect(200);
  assert.equal(res.body.success, true);
  assert.equal(res.body.data.status, 'ok');
});

test('__resource__ CRUD round trip', async () => {
  const created = await request(app).post('/api/__resources__').send({ title: '  First  ' }).expect(201);
  const { id, title, status } = created.body.data.__resource__;
  assert.equal(title, 'First');
  assert.equal(status, 'todo');

  const list = await request(app).get('/api/__resources__').expect(200);
  assert.equal(list.body.data.__resources__.length, 1);

  await request(app).get(`/api/__resources__/${id}`).expect(200);

  const updated = await request(app).patch(`/api/__resources__/${id}`).send({ status: 'done' }).expect(200);
  assert.equal(updated.body.data.__resource__.status, 'done');

  const filtered = await request(app).get('/api/__resources__?status=todo').expect(200);
  assert.equal(filtered.body.data.__resources__.length, 0);

  await request(app).delete(`/api/__resources__/${id}`).expect(200);
  await request(app).get(`/api/__resources__/${id}`).expect(404);
});

test('validation errors return 400 with details', async () => {
  const res = await request(app).post('/api/__resources__').send({ title: '', status: 'nope', extra: 1 }).expect(400);
  assert.equal(res.body.success, false);
  assert.equal(res.body.error.code, 'VALIDATION_ERROR');
  const fields = res.body.error.details.map((d) => d.field).sort();
  assert.deepEqual(fields, ['extra', 'status', 'title']);
});

test('malformed JSON and unknown routes are handled', async () => {
  await request(app).post('/api/__resources__').set('Content-Type', 'application/json').send('{bad').expect(400);
  const res = await request(app).get('/api/nope').expect(404);
  assert.equal(res.body.error.code, 'NOT_FOUND');
});
''',
}

SERVER_AI = {
"src/services/aiService.js": '''/*
 * Calls Claude through the official Anthropic SDK.
 * Mock mode (AI_MOCK=true, or "auto" with no ANTHROPIC_API_KEY) returns a canned
 * answer so the demo works offline. Set AI_MOCK=false to force real calls (e.g. after `ant auth login`).
 */
const Anthropic = require('@anthropic-ai/sdk');
const { config, ResponseCodes, ErrorCodes } = require('../config/constants');
const { AppError } = require('../utils/apiResponse');

const SYSTEM_PROMPT = 'You are the assistant inside a hackathon demo app. Answer clearly and briefly, in plain text.';

let client;
const getClient = () => {
  if (!client) client = new Anthropic();
  return client;
};

async function generate({ prompt }) {
  if (config.AI_MOCK) {
    return { text: `Mock answer for: "${prompt.slice(0, 80)}". Set ANTHROPIC_API_KEY to get real answers.`, model: 'mock', mocked: true };
  }
  try {
    const response = await getClient().beta.messages.create({
      model: config.AI_MODEL,
      max_tokens: 16000,
      output_config: { effort: config.AI_EFFORT },
      // On a policy decline, the API retries on a fallback model inside the same call.
      betas: ['server-side-fallback-2026-07-01'],
      fallbacks: 'default',
      system: SYSTEM_PROMPT,
      messages: [{ role: 'user', content: prompt }],
    });
    if (response.stop_reason === 'refusal') {
      throw new AppError(ResponseCodes.UNPROCESSABLE, 'The AI declined this request. Try rephrasing it.', ErrorCodes.AI_REFUSED);
    }
    const text = response.content.filter((b) => b.type === 'text').map((b) => b.text).join('').trim();
    return { text, model: response.model, mocked: false };
  } catch (err) {
    if (err instanceof AppError) throw err;
    if (err instanceof Anthropic.RateLimitError) {
      throw new AppError(ResponseCodes.TOO_MANY_REQUESTS, 'AI rate limit reached, try again shortly', ErrorCodes.RATE_LIMITED);
    }
    if (err instanceof Anthropic.AuthenticationError) {
      throw new AppError(ResponseCodes.BAD_GATEWAY, 'AI provider rejected the credentials: check ANTHROPIC_API_KEY', ErrorCodes.AI_ERROR);
    }
    if (err instanceof Anthropic.APIError) {
      throw new AppError(ResponseCodes.BAD_GATEWAY, `AI provider error (${err.status ?? 'network'})`, ErrorCodes.AI_ERROR);
    }
    throw err;
  }
}

module.exports = { generate };
''',
"src/controllers/AiController.js": '''const ai = require('../services/aiService');
const { ApiResponse } = require('../utils/apiResponse');
const { ResponseCodes } = require('../config/constants');

module.exports = {
  /** POST /api/ai/generate { prompt } */
  async generate(req, res, next) {
    try {
      const result = await ai.generate({ prompt: req.body.prompt.trim() });
      return new ApiResponse(ResponseCodes.OK, 'Generated', result).send(res);
    } catch (err) {
      return next(err);
    }
  },
};
''',
"src/validators/aiValidator.js": '''module.exports = {
  validateGenerate(body) {
    const p = body && body.prompt;
    if (typeof p !== 'string' || !p.trim()) return [{ field: 'prompt', message: 'Prompt is required' }];
    if (p.length > 8000) return [{ field: 'prompt', message: 'Prompt must be at most 8000 characters' }];
    return [];
  },
};
''',
"src/routes/aiRoutes.js": '''const express = require('express');
const controller = require('../controllers/AiController');
const validate = require('../middleware/validate');
const { validateGenerate } = require('../validators/aiValidator');

const router = express.Router();

router.post('/generate', validate(validateGenerate), controller.generate);

module.exports = router;
''',
"tests/ai.test.js": '''process.env.NODE_ENV = 'test';
process.env.AI_MOCK = 'true';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const request = require('supertest');
const app = require('../src/app');

test('POST /api/ai/generate answers in mock mode', async () => {
  const res = await request(app).post('/api/ai/generate').send({ prompt: 'Hello' }).expect(200);
  assert.equal(res.body.data.mocked, true);
  assert.match(res.body.data.text, /Hello/);
});

test('POST /api/ai/generate validates the prompt', async () => {
  await request(app).post('/api/ai/generate').send({ prompt: '  ' }).expect(400);
});
''',
}

# ---------------------------------------------------------------- client files
CLIENT = {
"package.json": '''{
  "name": "__APP__-client",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "test": "vitest run"
  },
  "dependencies": {
__CLIENTDEPS__
  },
  "devDependencies": {
__CLIENTDEVDEPS__
  }
}
''',
".env.example": '''# Empty in development: requests go to /api and Vite proxies them to the API.
# In production set the full API base, e.g. https://__APP__-api.onrender.com/api
VITE_API_URL=
''',
"vite.config.js": '''import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': process.env.VITE_PROXY_TARGET || 'http://localhost:5000' },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.js',
    globals: true,
  },
});
''',
"vercel.json": '''{
  "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]
}
''',
"public/_redirects": "/*    /index.html   200\n",
"index.html": '''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="description" content="__APP__" />
    <title>__APP__</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
''',
"src/main.jsx": '''import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App.jsx';
import './styles.css';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
);
''',
"src/App.jsx": '''import { Route, Routes } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import HomePage from './pages/HomePage.jsx';
import __Resources__Page from './pages/__Resources__Page.jsx';
__APP_AI_IMPORT__
function NotFound() {
  return <p className="muted">Page not found.</p>;
}

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/__resources__" element={<__Resources__Page />} />
__APP_AI_ROUTE__        <Route path="*" element={<NotFound />} />
      </Routes>
    </Layout>
  );
}
''',
"src/api/axiosInstance.js": '''import axios from 'axios';

const axiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// Unwrap the { success, status, message, data } envelope and normalise errors to Error(message).
axiosInstance.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const body = error.response?.data;
    const message = body?.message || (error.response ? `Request failed (${error.response.status})` : 'Cannot reach the server');
    const err = new Error(message);
    err.status = error.response?.status;
    err.details = body?.error?.details || [];
    return Promise.reject(err);
  },
);

export default axiosInstance;
''',
"src/api/__resource__Api.js": '''import axiosInstance from './axiosInstance';

export const list__Resources__ = async (params) => (await axiosInstance.get('/__resources__', { params })).data.__resources__;
export const create__Resource__ = async (body) => (await axiosInstance.post('/__resources__', body)).data.__resource__;
export const update__Resource__ = async (id, body) => (await axiosInstance.patch(`/__resources__/${id}`, body)).data.__resource__;
export const delete__Resource__ = async (id) => axiosInstance.delete(`/__resources__/${id}`);
export const getHealth = async () => (await axiosInstance.get('/health')).data;
''',
"src/components/Layout.jsx": '''import { NavLink } from 'react-router-dom';
import HealthBadge from './HealthBadge.jsx';

export default function Layout({ children }) {
  return (
    <div className="app">
      <header className="header">
        <NavLink to="/" className="brand">__APP__</NavLink>
        <nav>
          <NavLink to="/__resources__">__Resources__</NavLink>
__NAV_AI__        </nav>
        <HealthBadge />
      </header>
      <main className="main">{children}</main>
    </div>
  );
}
''',
"src/components/HealthBadge.jsx": '''import { useEffect, useState } from 'react';
import { getHealth } from '../api/__resource__Api';

export default function HealthBadge() {
  const [state, setState] = useState({ ok: null, db: '' });

  useEffect(() => {
    let alive = true;
    getHealth()
      .then((h) => alive && setState({ ok: true, db: h.db }))
      .catch(() => alive && setState({ ok: false, db: '' }));
    return () => { alive = false; };
  }, []);

  if (state.ok === null) return <span className="badge">API...</span>;
  return state.ok
    ? <span className="badge ok" title={`Data: ${state.db}`}>API online</span>
    : <span className="badge bad">API offline</span>;
}
''',
"src/pages/HomePage.jsx": '''import { Link } from 'react-router-dom';

export default function HomePage() {
  return (
    <section className="hero">
      <h1>__APP__</h1>
      <p className="lead">Your one-line pitch goes here: for whom, what it does, and the outcome.</p>
      <Link className="button" to="/__resources__">Start the demo</Link>
    </section>
  );
}
''',
"src/pages/__Resources__Page.jsx": '''import { useCallback, useEffect, useState } from 'react';
import { create__Resource__, delete__Resource__, list__Resources__, update__Resource__ } from '../api/__resource__Api';

const NEXT = { todo: 'doing', doing: 'done', done: 'todo' };

export default function __Resources__Page() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [title, setTitle] = useState('');
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setItems(await list__Resources__());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function onCreate(e) {
    e.preventDefault();
    if (!title.trim()) return;
    setSaving(true);
    try {
      const created = await create__Resource__({ title });
      setItems((prev) => [created, ...prev]);
      setTitle('');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function onAdvance(item) {
    try {
      const updated = await update__Resource__(item.id, { status: NEXT[item.status] });
      setItems((prev) => prev.map((x) => (x.id === item.id ? updated : x)));
    } catch (err) {
      setError(err.message);
    }
  }

  async function onDelete(item) {
    try {
      await delete__Resource__(item.id);
      setItems((prev) => prev.filter((x) => x.id !== item.id));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section>
      <h1>__Resources__</h1>
      <form className="row" onSubmit={onCreate}>
        <label className="sr-only" htmlFor="title">Title</label>
        <input id="title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Add a __resource__" maxLength={200} />
        <button type="submit" disabled={saving || !title.trim()}>{saving ? 'Adding...' : 'Add'}</button>
      </form>

      {error && <p role="alert" className="error">{error} <button type="button" onClick={load}>Retry</button></p>}
      {loading && <p className="muted">Loading...</p>}
      {!loading && !error && items.length === 0 && <p className="muted">Nothing yet. Add the first one above.</p>}

      <ul className="list">
        {items.map((item) => (
          <li key={item.id} className="card">
            <div>
              <strong>{item.title}</strong>
              {item.description && <p className="muted">{item.description}</p>}
            </div>
            <div className="actions">
              <button type="button" className={`status ${item.status}`} onClick={() => onAdvance(item)} title="Change status">{item.status}</button>
              <button type="button" className="ghost" onClick={() => onDelete(item)} aria-label={`Delete ${item.title}`}>Delete</button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
''',
"src/pages/__Resources__Page.test.jsx": '''import { render, screen, fireEvent } from '@testing-library/react';
import { vi } from 'vitest';
import __Resources__Page from './__Resources__Page.jsx';
import * as api from '../api/__resource__Api';

vi.mock('../api/__resource__Api');

describe('__Resources__Page', () => {
  beforeEach(() => vi.resetAllMocks());

  it('shows items from the API', async () => {
    api.list__Resources__.mockResolvedValue([{ id: '1', title: 'Seeded item', status: 'todo' }]);
    render(<__Resources__Page />);
    expect(await screen.findByText('Seeded item')).toBeInTheDocument();
  });

  it('shows the empty state', async () => {
    api.list__Resources__.mockResolvedValue([]);
    render(<__Resources__Page />);
    expect(await screen.findByText(/Nothing yet/)).toBeInTheDocument();
  });

  it('shows an error with retry', async () => {
    api.list__Resources__.mockRejectedValue(new Error('Cannot reach the server'));
    render(<__Resources__Page />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Cannot reach the server');
  });

  it('adds an item', async () => {
    api.list__Resources__.mockResolvedValue([]);
    api.create__Resource__.mockResolvedValue({ id: '2', title: 'New one', status: 'todo' });
    render(<__Resources__Page />);
    await screen.findByText(/Nothing yet/);
    fireEvent.change(screen.getByLabelText('Title'), { target: { value: 'New one' } });
    fireEvent.click(screen.getByRole('button', { name: 'Add' }));
    expect(await screen.findByText('New one')).toBeInTheDocument();
    expect(api.create__Resource__).toHaveBeenCalledWith({ title: 'New one' });
  });
});
''',
"src/test/setup.js": "import '@testing-library/jest-dom/vitest';\n",
"src/styles.css": ''':root {
  --bg: #0f1115; --panel: #171a21; --text: #e8eaf0; --muted: #9aa3b2;
  --accent: #6c8cff; --ok: #3ecf8e; --bad: #ff6b6b; --warn: #f5b83d; --radius: 10px;
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  color: var(--text); background: var(--bg); line-height: 1.5;
}
* { box-sizing: border-box; }
body { margin: 0; }
a { color: var(--accent); text-decoration: none; }
.app { max-width: 960px; margin: 0 auto; padding: 0 20px 48px; }
.header { display: flex; align-items: center; gap: 24px; padding: 18px 0; border-bottom: 1px solid #262b36; }
.header nav { display: flex; gap: 16px; flex: 1; }
.header nav a.active { color: var(--text); font-weight: 600; }
.brand { font-weight: 800; font-size: 1.2rem; color: var(--text); }
.main { padding-top: 28px; }
.hero { padding: 64px 0; }
.hero h1 { font-size: clamp(2rem, 5vw, 3.2rem); margin: 0 0 12px; }
.lead { font-size: 1.2rem; color: var(--muted); max-width: 640px; }
.button, button { background: var(--accent); color: #fff; border: 0; border-radius: var(--radius); padding: 10px 16px; font: inherit; cursor: pointer; display: inline-block; }
button:disabled { opacity: .5; cursor: not-allowed; }
button.ghost { background: transparent; color: var(--muted); border: 1px solid #2c3240; }
input, textarea { flex: 1; background: var(--panel); color: var(--text); border: 1px solid #2c3240; border-radius: var(--radius); padding: 10px 12px; font: inherit; }
.row { display: flex; gap: 10px; margin: 16px 0; }
.list { list-style: none; padding: 0; display: grid; gap: 10px; }
.card { background: var(--panel); border-radius: var(--radius); padding: 14px 16px; display: flex; justify-content: space-between; gap: 16px; align-items: center; }
.card p { margin: 4px 0 0; }
.actions { display: flex; gap: 8px; }
.status { text-transform: capitalize; min-width: 72px; }
.status.todo { background: #3a4152; } .status.doing { background: var(--warn); color: #111; } .status.done { background: var(--ok); color: #111; }
.muted { color: var(--muted); }
.error { color: var(--bad); }
.badge { font-size: .8rem; padding: 4px 10px; border-radius: 999px; background: #262b36; color: var(--muted); }
.badge.ok { color: var(--ok); } .badge.bad { color: var(--bad); }
.result { white-space: pre-wrap; background: var(--panel); padding: 16px; border-radius: var(--radius); }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
''',
}

CLIENT_AI = {
"src/api/aiApi.js": '''import axiosInstance from './axiosInstance';

export const generate = async (prompt) => (await axiosInstance.post('/ai/generate', { prompt })).data;
''',
"src/pages/AiPage.jsx": '''import { useState } from 'react';
import { generate } from '../api/aiApi';

export default function AiPage() {
  const [prompt, setPrompt] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function onSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      setResult(await generate(prompt));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section>
      <h1>Ask AI</h1>
      <form onSubmit={onSubmit}>
        <label className="sr-only" htmlFor="prompt">Prompt</label>
        <textarea id="prompt" rows={4} style={{ width: '100%' }} value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Describe what you need..." />
        <p><button type="submit" disabled={loading || !prompt.trim()}>{loading ? 'Thinking...' : 'Generate'}</button></p>
      </form>
      {error && <p role="alert" className="error">{error}</p>}
      {result && (
        <>
          <div className="result">{result.text}</div>
          <p className="muted">{result.mocked ? 'Mock mode: set ANTHROPIC_API_KEY on the API for real answers.' : `Model: ${result.model}`}</p>
        </>
      )}
    </section>
  );
}
''',
}


def render(text, t):
    for k, v in t.items():
        text = text.replace(k, v)
    return text


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--name", required=True, help="project and folder name, lowercase-with-hyphens")
    p.add_argument("--resource", default="Task", help="example resource, singular PascalCase (default Task)")
    p.add_argument("--with-ai", action="store_true", help="add an AI endpoint and page (Anthropic SDK)")
    p.add_argument("--out", help="target directory (default ./<name>)")
    p.add_argument("--force", action="store_true", help="overwrite existing files")
    a = p.parse_args(argv)

    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.name):
        p.error("--name must be lowercase letters, digits and hyphens")
    if not re.fullmatch(r"[A-Z][A-Za-z]+", a.resource):
        p.error("--resource must be PascalCase letters, e.g. Task or Idea")

    R = a.resource
    r = R[0].lower() + R[1:]
    t = {
        "__APP__": a.name,
        "__RESOURCE__": re.sub(r"(?<!^)(?=[A-Z])", "_", R).upper(),
        "__Resources__": plural(R), "__resources__": plural(r),
        "__Resource__": R, "__resource__": r,
        "__ROOTDEPS__": deps("concurrently"),
        "__SERVERDEPS__": deps(*(["@anthropic-ai/sdk"] if a.with_ai else []), "cors", "express", "helmet", "mongoose", "morgan"),
        "__SERVERDEVDEPS__": deps("supertest"),
        "__CLIENTDEPS__": deps("axios", "react", "react-dom", "react-router-dom"),
        "__CLIENTDEVDEPS__": deps("@testing-library/jest-dom", "@testing-library/react", "@vitejs/plugin-react", "jsdom", "vite", "vitest"),
    }
    if a.with_ai:
        t.update({
            "__RENDER_AI__": "      - key: ANTHROPIC_API_KEY\n        sync: false\n",
            "__ENV_AI__": "# AI: get a key from the Claude Console. AI_MOCK=auto mocks when no key is set; false forces real calls.\n"
                          "ANTHROPIC_API_KEY=\nAI_MODEL=claude-opus-5-5\nAI_EFFORT=medium\nAI_MOCK=auto\n",
            "__CONFIG_AI__": "  AI_MODEL: env.AI_MODEL || 'claude-opus-5-5',\n"
                             "  AI_EFFORT: env.AI_EFFORT || 'medium',\n"
                             "  AI_MOCK: env.AI_MOCK === 'true' || ((env.AI_MOCK || 'auto') === 'auto' && !env.ANTHROPIC_API_KEY),\n",
            "__ROUTES_AI_IMPORT__": "const aiRoutes = require('./aiRoutes');\n",
            "__ROUTES_AI_USE__": "router.use('/ai', aiRoutes);\n",
            "__APP_AI_IMPORT__": "import AiPage from './pages/AiPage.jsx';\n",
            "__APP_AI_ROUTE__": '        <Route path="/ai" element={<AiPage />} />\n',
            "__NAV_AI__": '          <NavLink to="/ai">Ask AI</NavLink>\n',
            "__README_AI__": "| POST | /api/ai/generate | `{ prompt }` (mock answers until `ANTHROPIC_API_KEY` is set) |\n",
        })
    else:
        for k in ("__RENDER_AI__", "__ENV_AI__", "__CONFIG_AI__", "__ROUTES_AI_IMPORT__", "__ROUTES_AI_USE__",
                  "__APP_AI_IMPORT__", "__APP_AI_ROUTE__", "__NAV_AI__", "__README_AI__"):
            t[k] = ""

    out = os.path.abspath(a.out or a.name)
    files = {}
    files.update({k: v for k, v in ROOT.items()})
    files.update({f"server/{k}": v for k, v in SERVER.items()})
    files.update({f"client/{k}": v for k, v in CLIENT.items()})
    if a.with_ai:
        files.update({f"server/{k}": v for k, v in SERVER_AI.items()})
        files.update({f"client/{k}": v for k, v in CLIENT_AI.items()})

    written, skipped = 0, []
    for rel, content in files.items():
        rel = render(rel, t)
        path = os.path.join(out, rel)
        if os.path.exists(path) and not a.force:
            skipped.append(rel)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(render(content, t))
        written += 1

    leftover = [rel for rel in files if "__" in render(files[rel], t) and re.search(r"__[A-Z_]+__", render(files[rel], t))]
    if leftover:
        print(f"internal error: unreplaced tokens in {leftover}", file=sys.stderr)
        sys.exit(2)

    print(f"Created {written} file(s) in {out}" + (f"; skipped {len(skipped)} existing (use --force)" if skipped else ""))
    print(f"""
Next:
  cd {os.path.relpath(out)}
  npm install                      # root + server + client
  cp server/.env.example server/.env && cp client/.env.example client/.env
  npm test                         # server and client tests
  npm run dev                      # API :5000, web :5173 (in-memory data, no DB needed)
  git init && git add -A && git commit -m "chore: scaffold MVP"
Then deploy immediately (see README "Deploy" and the deploy-web-app skill).""")


if __name__ == "__main__":
    main()

# Extending the scaffold

Paths below assume `--resource Task`; replace with your names.

## Add another resource (about 20 minutes)

1. Copy and rename in `server/src/`: `models/Task.js`, `repositories/taskRepository.js`, `validators/taskValidator.js`, `controllers/TaskController.js`, `routes/taskRoutes.js`. Change fields in the model, the validator's `allowed` list and rules, and the seed data.
2. Register it in `server/src/routes/index.js`: `router.use('/notes', require('./noteRoutes'));`
3. Copy `server/tests/tasks.test.js` to a new test and adjust the payloads. Run `npm test --prefix server`.
4. Client: copy `src/api/taskApi.js` and the page, add a `<Route>` in `App.jsx` and a `NavLink` in `Layout.jsx`.

Faster option for the AI assistant: "Following the Task files exactly, add a Note resource with fields title, body, taskId. Include the repository memory mode, validator, routes, test, API module and page."

## Relations

Store the parent id as a string field (`taskId: { type: String, index: true }`), filter with `?taskId=` in `list`, and validate that the parent exists in the controller before creating. Avoid `populate` chains in a hackathon; two requests are fine.

## Search and filters

Add query params to `list` (`?q=`), validate them, and filter: in Mongo with `{ title: { $regex: escapeRegex(q), $options: 'i' } }` (escape user input), in memory with `includes`. For real full-text search, add a text index and `$text`.

## File uploads

Use `multer` with memory storage and a size limit (`limits: { fileSize: 5 * 1024 * 1024 }`), check the MIME type, and upload to object storage (Cloudinary, S3, Supabase Storage) rather than the API's disk, which hosts wipe on redeploy. Return the public URL and store it on the record.

## Quick demo auth

If the demo is not about accounts, skip auth: use a seeded demo user and say so. If it needs users, add JWT auth following `backend-expressjs` (bcrypt password hash, short-lived token, `hasToken -> isAuthenticated` middleware), and keep a "Log in as demo user" button for judges.

## Real-time updates

Polling every 3 to 5 seconds with `setInterval` and the existing API is the hackathon default. Use Socket.IO only when live updates are the point of the demo; emit after each successful write in the controller.

## Streaming AI responses

The scaffold returns the full answer at once. To stream, use the SDK's `client.messages.stream(...)` in the service, set `Content-Type: text/event-stream`, write each text delta as an SSE `data:` line, and read it in the client with `fetch` and a `ReadableStream` reader. Keep the mock mode path for offline demos. See the `claude-api` reference for the exact streaming calls before writing them.

## Make the seed data tell the story

Replace `server/src/seed/seedData.js` with records that show the problem and the result: real-looking names, places, amounts and dates, and enough items (10 to 30) that lists, charts and filters look alive. Seed data is part of the demo.

## Before each merge

`npm test` green, `npm run build` passes, the demo path still works locally, then merge and check the deployed URL.

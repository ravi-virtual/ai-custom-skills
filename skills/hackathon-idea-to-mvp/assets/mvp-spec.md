# MVP spec: [product name]

## Pitch

**For** [who] **[product]** [does what] **so that** [outcome], **unlike** [current way].

**Problem:** [one sentence, with a number: "Small grocers throw away 8% of fresh stock every week."]

## Demo path (what the judges see, in order)

1. [Start state - e.g. "Owner opens the dashboard with this week's stock"]
2. [Action - e.g. "Uploads today's sales CSV"]
3. [System does the clever part - e.g. "Items at risk are ranked with a reason"]
4. **Wow moment:** [the result - e.g. "One click creates discount labels; money saved: Rs 12,400"]

## Scope

| Must (max 5; demo breaks without it) | Done when (checked on the deployed URL) | Owner |
|---|---|---|
| | | |

| Should (only after all Must items work deployed) | Owner |
|---|---|
| | |

| Mocked or seeded (say so in the pitch) | How |
|---|---|
| | |

**Cut (do not reopen):**

-

## Data model (only what the demo touches)

| Entity | Fields | Notes |
|---|---|---|
| | | |

## API contract

All responses: `{ "success": true|false, "data": ..., "message": "..." }`. Errors use HTTP status codes plus `success: false`.

| Method | Path | Body | Response `data` | Used by demo step |
|---|---|---|---|---|
| GET | /api/health | - | `{ "status": "ok" }` | deploy check |
| | | | | |

## Risks and fallbacks

| Risk | Spike (first build hour) | Fallback if it fails |
|---|---|---|
| | | |

## Vertical slices (task order)

| # | Slice (UI + API + data) | Owner | Est. hours | Done when |
|---|---|---|---|---|
| 0 | Walking skeleton: screen 1 shows seeded data from the deployed API | | 1 | Deployed URL shows the data |
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

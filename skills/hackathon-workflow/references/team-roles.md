# Team roles and hand-offs

## Role splits

| Team | Split |
|---|---|
| Solo | Do the demo path UI first with mocked data, then the real API, then persistence, then the pitch. Timebox each; use the AI assistant for boilerplate, seed data and the README. |
| 2 | A: frontend + pitch/design. B: backend/data + deploy + integration. |
| 3 | A: frontend (demo screens). B: backend/data + deploy. C: integration/AI/third-party + pitch, video, submission. |
| 4 | A: frontend. B: backend/data. C: integration/AI + deploy/CI. D: product: board, seed data, QA, slides, video, submission. |
| 5 | Two frontend (screens + UX polish), one backend, one integration/AI + deploy, one product/pitch. |
| 6+ | Pairs per area; one integrator owns main, merges and deploys. More people rarely means more features: spend them on polish, data and the pitch. |

The **product/pitch role is not optional** from team size 3: a strong pitch on a smaller app beats a big app nobody understood.

## Owner rules

- Each demo step and each area has one owner. The owner decides within their area.
- The lead (often the integrator) owns main, the cut list and tie-breaks. Ties are decided in under five minutes.
- Anyone blocked for 30 minutes says so in the channel and on the board; the lead pairs or reassigns.

## Contracts that let people work in parallel

Agree these in phase 1, write them in HACKATHON.md, change them only together:

1. **API list:** method, path, request body, response shape. Use one envelope, e.g. `{ success, data, message }`.
2. **Data model:** collections/tables and fields used by the demo.
3. **Mock first:** the frontend codes against a mock (static JSON or a stub route) that returns the agreed shape, so it never waits for the backend.

## Hand-offs

- Hand-off note in the PR or board: what works, how to run or test it, what is left, known issues.
- Before sleeping or a break: push your branch, update the board, never leave main broken.
- Shift changes at night (if staggered): the leaving person demos their slice to the arriving person on the deployed URL.

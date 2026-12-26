# NDR Rescue architecture

## How one change reaches the courier

~~~mermaid
flowchart TD
    A[Optional TMS poll] --> C[Open case]
    B[Evaluation start] --> C
    C --> D[Consent and greeting]
    D --> E[Customer chat]
    E --> F{Decision}
    F -->|STOP| G[Suppress contact and opt out]
    F -->|Human| H[Ops takeover]
    F -->|Details| I[Validate and propose]
    I -->|Correction| E
    I -->|Confirmed| J[Save pending action in SQLite]
    J --> K[Write with stable action ID]
    K -->|Accepted| L[Update timeline and metrics]
    K -->|Unknown| M[Retry same action]
    M --> K
~~~

A browser workspace uses the same decision logic with simulated writes. Sandbox starts look up the open NDR by AWB using the supplied key and verify opt-out before the first greeting. Practice rooms cannot open sandbox cases. The protected desk uses a separate token. The browser polls the desk every five seconds. A timer checks inactivity every ten seconds. One reminder goes out after 30 minutes without a first reply. Another 30 minutes of silence hands the case to ops. Override the two delays in the environment to demonstrate this faster.

## Data model

SQLite table cases has id, room, changed and body. The body is encrypted with Fernet. The key comes from STORAGE_KEY or a local private file in data/. For hosting, keep the key separate from the data. A case contains its NDR ID, AWB, reason, original city, language, brand, TMS key, owner state, message history and timestamps. A proposal holds an action and fields. A confirmed action adds an immutable ID, payload and retry count before the first network call. The history contains customer, bot, operator and system events. It records application decisions, not the entire upstream courier audit log.

Case IDs use tenant key, NDR ID and shipment reference for stable lookup. Practice IDs are random. A per-case lock serialises replies, reminders and takeover. A write that succeeds with a lost response is retried with the same Idempotency-Key. HTTP 429 respects numeric Retry-After. Network errors and 5xx use bounded exponential backoff. After repeated unresolved attempts the timeline requires manual review. Do not create a second booking based on a timeout. STOP takes priority over human takeover and can suppress further local sends even if the opt-out request fails.

## Trade-offs and safety

A single process keeps the SQLite model and the sliding 30-request window simple. More workers would need shared locking, quota tracking and a proper job queue. Polling a large historical backlog is slow and has no guaranteed 30-minute SLA. For production use a webhook with polling reconciliation and prioritise fresh failures. The local classifier compares character triples against a small set of hand-written examples. Rules extract dates, slots and addresses. No prompts or third-party model calls are made. Customer text stays inside the app except for required structured TMS fields. Encrypting message storage does not replace authorisation, retention limits, customer-level consent or operational review.

Contacted counts cases with at least one bot message. Resolved counts confirmed outcomes including returns. The rescue proxy counts accepted reattempt, address and prepaid changes divided by contacted cases. Median resolution time runs from case creation to accepted action. The desk does not claim verified delivery. A real pilot needs delivered and returned outcomes joined to the NDR cohort.

## Walkthrough practice

For a wrong booking, pause automation, check the customer confirmation, action ID and actual courier timeline, then ask ops to correct the existing booking. Inform the customer only after verification. Review whether date parsing, a stale confirmation or a duplicate write caused the error. Add the failing example to the regression tests. In week one track contact delay, repeat bookings, opt-out failures, PIN rejections, handovers, verified delivery, RTO and cost per verified rescue.

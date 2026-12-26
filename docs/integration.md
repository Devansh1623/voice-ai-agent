# Integration design: plugging into an existing booking platform

```mermaid
flowchart LR
    P[Booking platform] -->|1. visit.booked, visit.changed webhooks| W[Webhook receiver]
    W --> J[(Job queue)]
    J --> G[Voice agent<br/>LangGraph worker]
    G <-->|2. place call| T[Twilio or Exotel]
    T -->|3. keypress, speech, call status webhooks| W
    G --> PG[(PostgreSQL)]
    G --> M[(MongoDB)]
    G -->|4. PATCH visit| P
    G -->|5. open case| H[Support desk]
    H -->|6. case.resolved webhook| W
```

**APIs**

| Direction | Call | Purpose |
|---|---|---|
| We call the platform | `GET /visits?date=` | Nightly load, and a check for missed webhooks |
| We call the platform | `PATCH /visits/{id}` with `Idempotency-Key` | Send confirmed, moved, cancelled or on hold |
| We offer | `POST /call-runs` | Start calls for a date |
| We offer | `GET /schedule?date=` | Final schedule by technician |

**Webhooks**

| Event | From | What we do |
|---|---|---|
| `visit.booked`, `visit.changed` | Platform | Add or update the visit |
| `call.input`, `call.status` | Telephony | Continue that call's graph, or save no answer |
| `case.resolved` | Support desk | Apply the human's decision to the visit |

Each webhook is checked for a valid signature, saved with its event id, answered with 200, then processed from the queue.

**Tables**

- PostgreSQL: the tables in `db/schema.sql`, plus `platform_visit_id` on `visits`, `webhook_events (event_id PRIMARY KEY, received_at)` and `outbox (id, payload, sent_at)`.
- MongoDB: `transcripts`, `extractions`, `decisions`.

**Failure handling**

| Failure | Handling |
|---|---|
| Same webhook sent twice | `event_id` is a primary key, so the second one is ignored |
| Platform API is down | The change waits in `outbox`, saved in the same transaction as the booking, and is retried with growing delays |
| Two bookings want one slot | The UNIQUE rule refuses the second; the customer is offered another time |
| Platform and our copy disagree | The platform wins. The visit goes to a human if the customer was already told a time |
| Model is down or returns bad JSON | No guess: the visit is held and a human calls |
| Call drops halfway | Graph state is saved with a LangGraph PostgreSQL checkpointer, keyed by call id, and the call is retried once |
| MongoDB is down | The booking still goes ahead; the log is queued and written later |

**Privacy:** calls only in allowed hours, the do-not-call flag is checked before every call, phone numbers are masked in logs, and transcripts are deleted after a fixed period.

This page is a design. The queue, webhooks, outbox and checkpointer are not in the code.

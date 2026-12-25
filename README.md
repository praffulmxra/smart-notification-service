# Smart Notification Service

An asynchronous, fault-tolerant notification service built with **FastAPI**, **PostgreSQL**, **Redis (RQ)**, and a lightweight **scikit-learn** ML router that dynamically selects the best delivery channel based on message intent.

## Key Features
- **Async Task Queueing:** `POST /send` persists requests to PostgreSQL, enqueues jobs into Redis (RQ), and immediately returns `202 Accepted`.
- **Idempotency with Payload Fingerprinting:** Uses a database-level unique constraint on `idempotency_key` (with `IntegrityError` rollback for concurrent requests) plus a canonical SHA-256 `request_hash` of the payload.
  - Same key + same payload → returns the existing notification ID (`202 Accepted`)
  - Same key + different payload → returns `409 Conflict`
- **Queue Failure Safety:** If PostgreSQL commits but Redis enqueue fails, the notification record is updated to `status = "failed"` (avoiding stranded `"queued"` rows) and the API returns `503 Service Unavailable`.
- **Strategy Pattern for Channels:** Extensible `BaseChannel` interface with `email`, `sms`, and `push` providers registered in `app/channels/`.
- **Reliability & Fallbacks:** Exponential backoff retries per channel (`2s` base delay → `2s`, `4s`, `8s` backoff schedule) with automatic fallback across remaining channels.
- **ML-Based Routing:** A `TF-IDF + LogisticRegression` pipeline classifies messages into `urgent`, `info`, or `promo` to pick the optimal channel order:
  - `urgent` → `sms → push → email`
  - `info` → `push → email → sms`
  - `promo` → `email → push → sms`

## Architecture

```text
Client (POST /send)
        │
        ▼
  FastAPI (app/main.py)
   ├─ Compute SHA-256 request_hash (recipient, message, type)
   ├─ Duplicate idempotency_key + same hash?      ──► Return existing ID (202)
   ├─ Duplicate idempotency_key + different hash? ──► Return 409 Conflict
   │
   ▼
  PostgreSQL (status = "queued", request_hash)
   │
   ▼
  Redis / RQ Queue (my-redis:6379)
   ├─ Enqueue fails? ──► Mark DB status = "failed" & return 503
   └─ Enqueue succeeds ──► Return 202 Accepted
        │
        ▼
  RQ Worker (app/worker.py)
   ├─ Predict intent via ml/model.joblib (app/router.py)
   ├─ Try channels in predicted order (retries with exponential backoff)
   └─ Update PostgreSQL (status = "sent" / "failed", channel, attempts)
```

## API Examples

### `POST /send` — Accepted (`202`)
**Request:**
```json
{
  "recipient": "user@example.com",
  "message": "Your OTP is 123456",
  "type": "otp",
  "idempotency_key": "req-001"
}
```
*(Valid `type` values: `"otp"`, `"order"`, `"promo"`, `"alert"`)*

**Response (`202 Accepted`):**
```json
{
  "notification_id": "86054477-1e40-4f00-a392-eb3519a9d9...",
  "status": "queued"
}
```

### `POST /send` — Idempotency Mismatch (`409 Conflict`)
Returned when an existing `idempotency_key` is reused with a different `recipient`, `message`, or `type`:
```json
{
  "detail": "Idempotency key already used with a different request payload."
}
```

### `POST /send` — Queue Unavailable (`503 Service Unavailable`)
Returned when PostgreSQL succeeds but Redis is unreachable during enqueue (the DB row is marked `failed`):
```json
{
  "detail": "Notification queue is currently unavailable. Please retry later."
}
```
> **Recovery semantics:** A `503` response means PostgreSQL saved the notification as `status = "failed"`, but enqueueing to Redis failed. Because `idempotency_key` is strictly bound to that record, retrying later with the **same** key returns the existing `failed` record (`202 Accepted`) without re-enqueueing. To attempt delivery again after Redis recovers, clients must send a **new** `idempotency_key`.

### `GET /status/{notification_id}` — Check Status (`200 OK`)
```json
{
  "notification_id": "86054477-1e40-4f00-a392-eb3519a9d9...",
  "status": "sent",
  "channel": "sms"
}
```

## Setup & Running Locally

### 1. Prerequisites
- Python 3.10+
- PostgreSQL running locally
- Docker Desktop (for Redis)

### 2. Install Dependencies
```bash
python -m venv venv
# Windows PowerShell:
venv\Scripts\Activate.ps1
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Environment Variables
Create a `.env` file (based on `.env.example`):
```env
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/notifications
REDIS_URL=redis://localhost:6379/0
```

### 4. Start Redis (Docker)
```bash
docker start my-redis
# Or first time:
docker run -d --name my-redis -p 6379:6379 redis
```

### 5. Run Database Migrations
Apply the Alembic schema migration to create the `notifications` table (including `request_hash`):
```bash
alembic upgrade head
```

### 6. Train the ML Router
```bash
python -m ml.train
```

### 7. Run the Service (2 Terminals)
**Terminal 1 — FastAPI:**
```bash
uvicorn app.main:app --reload
```

**Terminal 2 — RQ Worker:**
```bash
python -m app.worker
```

Open **`http://127.0.0.1:8000/docs`** to test `POST /send` and `GET /status/{notification_id}`.

## Testing

### Unit Tests
```bash
python -m pytest -v
```

### Integration & Failure Scenarios Verified
- **Concurrent duplicate requests:** 5 simultaneous `POST /send` requests with the same `idempotency_key` all returned `202` and collapsed to **1 unique `notification_id`**.
- **Payload mismatch:** Reusing an `idempotency_key` with a modified message returned `409 Conflict`.
- **Redis outage:** Stopping Redis during enqueue returned `503 Service Unavailable` and marked the PostgreSQL row `status = "failed"`.
- **Manual fallback testing:** Include `[fail-email]`, `[fail-sms]`, or `[fail-push]` in the message body via `/docs` to trigger retry/fallback paths.

## ML Router Evaluation
The classifier uses a balanced **150-row CSV dataset** (`50` `info`, `50` `promo`, `50` `urgent`) with a `TfidfVectorizer` (unigrams + bigrams, `sublinear_tf=True`) → `LogisticRegression` pipeline and a stratified train/test split.

- **5-fold CV accuracy:** `0.81 (+/- 0.07)`
- **Holdout test split accuracy:** `0.68` (38 rows)
- **Majority-class baseline (`DummyClassifier`):** `0.32` (`31.6%`)

| Class | Precision | Recall | F1-score | Support |
|---|---|---|---|---|
| `info` | 0.58 | 0.58 | 0.58 | 12 |
| `promo` | 0.90 | 0.69 | 0.78 | 13 |
| `urgent` | 0.62 | 0.77 | 0.69 | 13 |
| **macro avg** | **0.70** | **0.68** | **0.69** | **38** |

**Confusion matrix** (`rows = actual`, `cols = predicted`, order = `['info', 'promo', 'urgent']`):
```text
[[ 7  1  4]
 [ 2  9  2]
 [ 3  0 10]]
```

*Note:* The dataset is compact and synthetically written, so expanding it with real-world, noisy messages (typos, abbreviations, mixed language) will improve generalization—especially on overlapping `info` and `urgent` notifications.

## Known Limitations & Future Improvements
- **Mock providers:** `email`, `sms`, and `push` channels currently simulate delivery rather than integrating with real third-party APIs (e.g., SendGrid, Twilio, FCM).
- **Worker crash recovery:** Retries run inside the active worker process using backoff sleeps; if the worker stops mid-retry, an in-flight job can remain stuck in `queued`. Switching to non-blocking delayed jobs (`enqueue_in`) and a stale-job reaper would resolve this.
- **Transactional Outbox:** Catching Redis failures prevents silent ghost rows, but a full Transactional Outbox Pattern would allow automatic asynchronous replay after Redis recovers.
- **Security & Observability:** API key authentication, rate limiting, structured JSON logging, and dead-letter queues are out of scope for this version.
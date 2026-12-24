# Smart Notification Service

An asynchronous, fault-tolerant notification service built with **FastAPI**, **PostgreSQL**, **Redis (RQ)**, and a lightweight **scikit-learn** ML router that dynamically selects the best delivery channel based on message intent.

## Key Features
- **Async Task Queueing:** `POST /send` persists requests to PostgreSQL, enqueues jobs into Redis (RQ), and immediately returns `202 Accepted`.
- **Idempotency Guarantees:** Pre-checks and database-level unique constraints (`IntegrityError` rollback) prevent duplicate notifications on client retries.
- **Strategy Pattern for Channels:** Extensible `BaseChannel` interface with `email`, `sms`, and `push` providers registered in `app/channels/`.
- **Reliability & Fallbacks:** Exponential backoff retries per channel (`2s` base delay) with automatic fallback across remaining channels.
- **ML-Based Routing:** A `TF-IDF + LogisticRegression` pipeline classifies messages into `urgent`, `info`, or `promo` to pick the optimal channel order:
  - `urgent` → `sms → push → email`
  - `info` → `push → email → sms`
  - `promo` → `email → push → sms`

## Architecture

```text
Client (POST /send)
        │
        ▼
  FastAPI (app/main.py) ── Duplicate idempotency_key? ──► Return existing ID
        │
        ▼
  PostgreSQL (status = "queued")
        │
        ▼
  Redis / RQ Queue (my-redis:6379)  ◄── FastAPI returns 202 Accepted
        │
        ▼
  RQ Worker (app/worker.py)
   ├─ Predict intent via ml/model.joblib (app/router.py)
   ├─ Try channels in predicted order (2 retries each, exponential backoff)
   └─ Update PostgreSQL (status = "sent" / "failed", channel, attempts)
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

### 5. Train the ML Router
```bash
python -m ml.train
```

### 6. Run the Service (2 Terminals)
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
```bash
python -m pytest -v
```
To test retries and fallbacks manually via `/docs`, include `[fail-email]`, `[fail-sms]`, or `[fail-push]` in the message body.

## Note on the ML Model
The included classifier is trained on a compact 150-sample dataset to demonstrate end-to-end ML pipeline integration (`TfidfVectorizer` → `LogisticRegression` → `joblib`). Expanding the labeled dataset will directly improve accuracy on ambiguous `urgent`/`info` messages.
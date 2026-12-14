# NIRVAA — AI-Powered, Privacy-Preserving Personal Safety Platform for Women

**Your Journey. Your Privacy. Your Safety.**

NIRVAA is an end-to-end personal safety web application combining a multi-stage journey state machine, privacy-preserving state-scoped location disclosure, explainable hybrid Rule + Random Forest risk assessment, an interactive Leaflet/OpenStreetMap GPS simulator, ML-independent SOS & Discreet Distress escalation, and offline event queue resilience.

---

## Architecture Overview

- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, React Router, Lucide React, Leaflet + React Leaflet (OpenStreetMap), Recharts.
- **Backend (`backend/app/`)**: FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Argon2 password hashing, PyJWT authentication, WebSockets with per-recipient backend privacy filtering.
- **Database**: SQLite (`sqlite:///./nirvaa.db`) for local development; PostgreSQL-compatible SQLAlchemy models & Alembic migrations (`postgresql+psycopg://...`) for production.
- **AI/ML (`backend/ml/`)**: Reproducible Scikit-learn `RandomForestClassifier` training & evaluation pipeline (`joblib` artifact + JSON evaluation metadata), integrated alongside a deterministic rule engine (`rule_risk_engine.py`) and hybrid aggregator (`hybrid_risk_aggregator.py`).

### Key Safety & Privacy Invariants

1. **Separated Journey Stage vs. Lifecycle Status**:
   - Journey stages strictly progress `TRAVEL → ARRIVAL → MEETUP → RETURN → COMPLETED`.
   - Lifecycle statuses (`CREATED`, `ACTIVE`, `PAUSED`, `WARNING`, `EMERGENCY`, `COMPLETED`, `CANCELLED`) track monitoring & risk state.
2. **ML-Independent Emergency Path**:
   - `MANUAL_SOS` and `DISCREET_DISTRESS` work independently of the ML engine (even if the `.joblib` model is missing or disabled). ML predictions can never independently trigger `EMERGENCY`.
3. **GPS Unreliability Rule**:
   - Missing or inaccurate GPS lowers `gps_reliability` and `model_confidence` without automatically inflating danger assessment.
4. **Backend-Enforced Privacy**:
   - Disclosure policies (`NORMAL`, `WARNING`, `EMERGENCY`, `COMPLETED`) and hashed temporary sharing tokens (`HMAC-SHA256`) are enforced in backend REST and WebSocket layers and recorded in `access_logs`.
5. **Honest Simulation & Limitations**:
   - Simulated GPS events (`is_simulated=true`), simulated SMS channels (`is_simulated=true`), synthetic ML evaluation metrics, and nearby assistance sources include explicit disclaimers and never claim unverified real-world emergency dispatch.

---

## Environment Configuration

Copy `.env.example` to `.env` at the repository root and customize values for non-local environments:

```env
APP_NAME=NIRVAA
ENVIRONMENT=development
DATABASE_URL=sqlite:///./nirvaa.db
# Production PostgreSQL example:
# DATABASE_URL=postgresql+psycopg://nirvaa:password@localhost:5432/nirvaa
JWT_SECRET_KEY=replace-with-strong-random-32-plus-byte-secret
SHARE_TOKEN_PEPPER=replace-with-strong-random-pepper
NEARBY_ASSISTANCE_PROVIDER=sample   # or "overpass" for live OpenStreetMap Overpass queries
```

---

## Installation & Execution

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Run database migrations:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

Train & evaluate the Random Forest model (generates `artifacts/models/rf_risk_model.joblib` and `rf_risk_metadata.json`):

```powershell
.\.venv\Scripts\python.exe -m ml.train
.\.venv\Scripts\python.exe -m ml.evaluate
```

Start the FastAPI backend server:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser (Vite proxies `/api` and `/ws` to `http://127.0.0.1:8000`).

---

## Running Tests

### Backend Tests (Pytest)

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

Includes:
- `tests/test_security_and_privacy.py`: Authentication, trusted-contact consent/revocation, state-dependent location redaction, hashed temporary links, expiry/revocation, access logs, WebSocket auth & filtering.
- `tests/test_state_machine_and_ml_invariants.py`: Exact stage transitions, invalid jump rejection (`409`), GPS-loss confidence reduction without danger inflation, ML-outage SOS independence.
- `tests/test_seven_scenarios_and_evaluation.py`: All 7 demonstration scenarios (normal ride, route deviation, unexpected long stop, missed check-in, discreet distress, meetup safety, connectivity failure/offline idempotency) + ML evaluation verification.

### Frontend Tests & Production Build

```powershell
cd frontend
npm test
npm run build
```

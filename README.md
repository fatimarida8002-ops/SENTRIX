# SENTRIX

SENTRIX is an early, evidence-linked multilingual conversation safety prototype. The current vertical slice accepts pasted text and returns possible tactic signals, a cautious context-based risk level, a transcript-order timeline, unverified claims, and safety recommendations.

## Current architecture

- `backend/main.py`: FastAPI routes, request validation, and local development CORS policy.
- `backend/analysis.py`: modular phrase rules, tactic evidence, language heuristic, risk bands, claims, and timeline.
- `frontend/src/App.jsx`: responsive text-analysis interface.
- `frontend/src/services/api.js`: HTTP request and error handling.
- `frontend/vite.config.js`: proxies `/api` requests to the local FastAPI backend during development.

The analyzer is a transparent phrase-and-sequence baseline. It is **not a trained ML model**, has no dataset or accuracy metrics, and does not use an LLM. Phrase matching can miss or misinterpret context. A risk score is an explainable system indicator, not a probability or verified fraud finding. The service does not verify a caller's identity, police/court claims, or account status.

## Requirements

- Python 3.10 or newer
- Node.js 18 or newer and npm

## Install

From the SENTRIX project root:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
cd frontend
npm install
cd ..
```

## Start the backend

From the project root, with `.venv` activated:

```bash
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

FastAPI docs are available at http://127.0.0.1:8000/docs. Local development CORS permits the Vite origins `http://localhost:5173` and `http://127.0.0.1:5173`. Override this with comma-separated exact origins in `CORS_ORIGINS` when needed.

## Start the frontend

In a second terminal:

```bash
cd /home/rida/sentrix/frontend
npm run dev -- --host 127.0.0.1
```

Open http://127.0.0.1:5173. The Vite dev server proxies `/api` to `http://127.0.0.1:8000`. For a separate API host, set `VITE_API_URL` to its origin when starting/building Vite and configure the backend CORS allowlist accordingly.

## API examples

Health:

```bash
curl http://127.0.0.1:8000/api/health
```

Text analysis:

```bash
curl -X POST http://127.0.0.1:8000/api/analyze/text \
  -H 'Content-Type: application/json' \
  -d '{"text":"Your son has been arrested. Do not disconnect or inform anyone. Transfer the money immediately."}'
```

The response includes `risk_level`, `risk_score`, `risk_assessment` (signals and scoring reason), `findings` with verbatim excerpts and segment numbers, an ordered `timeline`, `unverified_claims`, and `recommendations`. Empty/whitespace-only, shorter-than-three-character, oversized (over 50,000 characters), and malformed requests should return HTTP 422 validation errors.

## Tests and build

From the project root:

```bash
. .venv/bin/activate
python -m pytest -q backend/tests
cd frontend
npm test
npm run build
```

Tests cover input validation, English, Hindi, Latin-script Hinglish, long text, neutral conversations, financial coercion, isolation, multiple tactics, evidence links, timeline order, and endpoint function response contracts. Frontend tests cover the submitted request and rendering of returned results/errors.

## Known limitations and not implemented

- Language identification is a small heuristic and language support is limited to selected English, Hindi, and Hinglish phrases.
- Rule patterns are not validated against an independent labelled dataset. False positives and false negatives are expected.
- Sentence splitting and pattern scope can lose conversational nuance; speaker attribution is not implemented.
- No audio upload/transcription, authentication, database-backed cases/history, PDF reports, trusted-contact sharing, trained classifier/evaluation, or Android client.
- Text is processed in memory and not persisted. There is no production access control or deployment hardening.
- The existing `/home/rida/Desktop/cs` PhishGuard URL-analysis project is separate and was not modified.

Do not submit sensitive recordings or deploy this service publicly without adding appropriate authentication, retention controls, rate limits, and user-specific authorization. For suspected cyber financial fraud in India, 1930 and https://cybercrime.gov.in/ are references; SENTRIX does not submit reports.

# 🏛 Kunda Land Registry Platform

> The Digital Land Infrastructure for The Gambia — a national property operating system.

Kunda is a **state-backed property ledger** built for trust, auditability, and scale. It mirrors the service groups of HM Land Registry: **Information Services**, **Guaranteed Queries**, and **Register Change Services** — with a unique focus on fraud protection, trust scoring, and developer integration.

## Architecture

```
land-registry-platform/
│
├── services/                     ← Independently deployable microservices
│   ├── api-gateway/              # Routing, auth, rate limiting (port 8000)
│   ├── auth-service/             # Login, JWT, RBAC, sessions (8001)
│   ├── registry-service/         # Properties, titles, ownership ★ (8002)
│   ├── parcel-service/           # GIS, polygons, spatial queries (8003)
│   ├── verification-service/     # Agents, scoring, evidence (8005)
│   ├── trust-service/            # Digital signatures, trust scores (8006)
│   ├── transfer-service/         # Escrow, transfers, workflows (8007)
│   ├── document-service/         # Uploads, OCR, certificates (8008)
│   ├── fraud-service/            # Watchlists, alerts, detection (8009)
│   ├── notification-service/     # Webhooks, email, SMS (8010)
│   └── analytics-service/        # Stats, metrics, reporting (8011)
│
├── shared/                       ← Shared library
│   ├── contracts/                # Events, commands, responses, enums
│   ├── sdk/                      # Client libraries for each service
│   ├── observability/            # Metrics, logging, tracing
│   └── security/                 # JWT, encryption, RBAC hierarchy
│
├── infrastructure/               # Docker, Kubernetes, Terraform
├── frontend/                     # Web dashboard, public portal, field app
└── tests/                        # Platform, performance, load, security
```

Each service follows **hexagonal architecture**:
```
service/
├── api/v1/routes/          ← HTTP layer (thin route handlers)
├── domain/                 ← Domain logic, entities, events
├── application/            ← Use cases, workflows, orchestrators
├── infrastructure/         ← Database, messaging, external adapters
└── schemas/                ← Request/response models
```

## API Endpoints

### Public Information (free, rate-limited)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/public/properties/{lr_number}` | Basic property info |
| GET | `/api/v1/public/parcels/{id}` | Basic parcel lookup |
| GET | `/api/v1/public/titles/{title_number}` | Verify title existence |
| GET | `/api/v1/public/developer/trust/{id}` | Public trust score |

### Registry Services (authenticated)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/registry/properties/{lr_number}` | Full property title lookup |
| GET | `/api/v1/registry/titles/{title_number}` | Certified title lookup |
| POST | `/api/v1/registry/ownership/verify` | Certified ownership verification |
| POST | `/api/v1/registry/official-documents/orders` | Order official title copy |

### Register Change Services
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/transfers/` | Initiate ownership transfer |
| POST | `/api/v1/transfers/{id}/complete` | Complete transfer with title creation |
| POST | `/api/v1/charges/` | Register a mortgage/charge |
| PATCH | `/api/v1/charges/{id}/discharge` | Discharge a charge |

### Verification & Fraud
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/verifications/` | Create verification request |
| GET | `/api/v1/verifications/{id}/score` | Preview trust score |
| POST | `/api/v1/fraud/watchlist/properties` | Watch a property |
| GET | `/api/v1/fraud/alerts` | Get fraud alerts |

## Quick Start

```powershell
# 1. Create virtual environment
python -m venv .venv
.\.venv\Scripts\activate

# 2. Install dependencies
pip install -r services/api-gateway/requirements.txt

# 3. Set up environment
copy .env.example .env

# 4. Run the API
uvicorn services.backend.main:app --reload --port 8000

# 5. Open API docs
start http://127.0.0.1:8000/docs
```

## Docker

```powershell
docker compose up --build
```

Starts 11 microservices + PostGIS + Redis. Each service runs independently on its own port.

## Development Credentials

| Username | Role | Password |
|----------|------|----------|
| admin | Admin | password |
| registrar | Registrar | password |
| surveyor | Surveyor | password |
| clerk | Clerk | password |
| auditor | Auditor | password |

```powershell
# Get a token
curl -X POST http://localhost:8000/api/v1.0.0/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "password"}'
```

## Tests

```powershell
.\.venv\Scripts\python -m pytest tests/ -v
```

32 tests covering auth, docs, API contracts, workflow state machines, GIS utilities, verification scoring, and webhook dispatch — all run without a local PostgreSQL instance.

## Health Checks

| Endpoint | Purpose |
|----------|---------|
| `GET /healthz` | Process health (no DB required) |
| `GET /readyz` | Database connectivity |
| `GET /api/v1.0.0/observability/health` | Versioned service metadata |

## Design Principles

1. **Registry-first mindset** — every operation creates a permanent, auditable record
2. **Free vs Certified** — public information is free; legal guarantees require authentication + payment
3. **Immutable history** — data is never overwritten, always appended with versioning
4. **Evidence-centered** — all changes backed by documents, signatures, timestamps
5. **Legal language** — proprietor, charge, discharge, encumbrance, easement, freehold, leasehold
6. **Audit-focused** — every state-changing request logged with who, what, when, where, why

## License

Proprietary — All rights reserved. © 2026 Kunda Land Registry.

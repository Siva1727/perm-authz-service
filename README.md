# Permission Authorization Service (FastAPI + SQLite)

A small service that **validates OAuth2 access tokens** and **enforces fine‑grained permissions** using a SQLite database. 
Designed to be simple to run locally but flexible enough to plug into a real OIDC provider (Auth0, Cognito, Ory).

> Unique bits: the permission matcher handles **hierarchical resources** (parent → child propagation), **wildcards**,
> and uses a **specificity score** so the most specific rule wins. **Deny** always beats **allow** at the same specificity.

---

## Features
- `/authorize` endpoint accepts `{ access_token, method, path }` and returns `ALLOW/DENY` with reasoning.
- **Two token validation modes**:
  - `stub` (default) to reproduce the sample inputs instantly (no external setup)
  - `jwks` for real OIDC (uses issuer’s `/.well-known/jwks.json`)
- SQLite with a single table `user_permissions (user_id, action, resource, effect)`
- Clean separation: token validation, resource mapping, permission matching
- Tests with `pytest` that cover the sample scenarios
- Optional audit logs and simple in-memory caching (commented, easy to enable)

---

## Project Layout
```
perm-authz-service/
├─ app/
│  ├─ main.py
│  ├─ config.py
│  ├─ db.py
│  ├─ models.py
│  ├─ auth/
│  │  ├─ __init__.py
│  │  └─ token_validator.py
│  └─ permissions/
│     ├─ __init__.py
│     └─ matcher.py
├─ scripts/
│  └─ seed_db.sql
├─ tests/
│  └─ test_authorize.py
├─ requirements.txt
└─ README.md
```

---

## Quick Start (Local, no external provider)
1. Create & activate a virtual env, then install deps:
   ```bash
   python -m venv .venv
   . .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Seed a local SQLite file:
   ```bash
   sqlite3 authz.db < scripts/seed_db.sql
   ```
3. Run the API (stub token mode):
   ```bash
   export AUTH_PROVIDER=stub          # Windows: set AUTH_PROVIDER=stub
   uvicorn app.main:app --reload --port 8080
   ```

### Try Sample Scenarios (match the assignment)
Replace the tokens with the given samples:
```bash
curl -s -X POST localhost:8080/authorize -H "Content-Type: application/json" -d '{
  "access_token": "valid_token_for_user123",
  "method": "GET",
  "path": "/transactions"
}' | jq

curl -s -X POST localhost:8080/authorize -H "Content-Type: application/json" -d '{
  "access_token": "valid_token_for_user123",
  "method": "DELETE",
  "path": "/transactions/txn-456"
}' | jq

curl -s -X POST localhost:8080/authorize -H "Content-Type: application/json" -d '{
  "access_token": "valid_token_for_user456",
  "method": "GET",
  "path": "/wallets/wallet-789/transactions"
}' | jq

curl -s -X POST localhost:8080/authorize -H "Content-Type: application/json" -d '{
  "access_token": "valid_token_for_user789",
  "method": "POST",
  "path": "/wallets/wallet-456/transactions/txn-999"
}' | jq

curl -s -X POST localhost:8080/authorize -H "Content-Type: application/json" -d '{
  "access_token": "valid_token_for_user456",
  "method": "POST",
  "path": "/wallets/wallet-789/transactions"
}' | jq

curl -s -X POST localhost:8080/authorize -H "Content-Type: application/json" -d '{
  "access_token": "valid_token_for_admin789",
  "method": "DELETE",
  "path": "/accounts/acc-123/settings"
}' | jq
```

---

## Real OIDC / JWKS Mode
If you want to validate real JWTs issued by an identity provider:

1. Set env vars:
   ```bash
   export AUTH_PROVIDER=jwks
   export OIDC_ISSUER="https://YOUR_TENANT/.well-known/openid-configuration"  # issuer discovery URL OR base issuer (see config)
   export OIDC_AUDIENCE="your-api-audience"
   ```
2. Run:
   ```bash
   uvicorn app.main:app --reload --port 8080
   ```

The service will fetch the provider’s JWKS and verify signatures, `exp`, and `aud`. 
We extract `user_id` from `sub` by default; override via env `USER_ID_CLAIM` if your provider differs.

---

## Design Decisions (High Level)
- **Resource mapping**: we normalize the HTTP method to an action (`GET->read`, `POST|PUT|PATCH->write`, `DELETE->delete`) and strip leading slashes from the path to generate a resource key, e.g. `/wallets/wallet-789/transactions` → `wallets/wallet-789/transactions`.
- **Matcher**: to support parent→child inheritance and wildcards:
  - A DB rule like `wallets/wallet-789` applies to deeper resources under the same prefix.
  - A rule `wallets/*/transactions/*` matches any wallet id and any transaction id.
  - We compute a **specificity score** that prefers longer and more exact patterns over broad ones.
  - At the **highest specificity**, **deny beats allow**. If nothing matches, default is **DENY**.
- **Safety & performance**: parameterized queries, input validation, clear error responses; caching hooks for JWKS and DB reads can be toggled later.

---

## Testing
Run all tests:
```bash
pytest -q
```

Tests default to `AUTH_PROVIDER=stub` and use the same seed data to reproduce the assignment’s examples.

---

## Assumptions & Notes
- `user_id` is pulled from `sub` by default. Change via `USER_ID_CLAIM` if needed.
- Sample tokens like `valid_token_for_user123` are **only accepted in `stub` mode** to match the exercise’s examples.
- You can extend `scripts/seed_db.sql` with additional rows to explore more edge cases.
- For production, enable persistent logging and caching of JWKS for key rotation.

---

## Future Improvements
- Redis cache for permission rows per user to avoid repeated scans
- Rate limiting (token bucket) per IP / per `user_id`
- Structured audit logs (JSON) with decision reason codes
- Admin endpoints to add/remove permissions dynamically

---

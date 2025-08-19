# Permission Authorization Service

This is a small project built using **FastAPI** and **SQLite**.  
It checks if a user is **allowed or denied** to perform certain actions (like `read`, `write`, `delete`) on resources (like `transactions`, `accounts`, `wallets`).

---

## Features
- `/authorize` API endpoint → takes:
  - access token  
  - method (GET, POST, DELETE…)  
  - path (like `/transactions` or `/wallets/wallet-789/transactions`)  
- Returns either **ALLOW** or **DENY** with a reason.  
- Permissions are stored in a simple SQLite database.  
- Comes with some sample data to test different cases.  
- Includes basic test cases (`pytest`) that match the given assignment examples.  

---

## Project Structure
```
perm-authz-service/
├─ app/            # main FastAPI code
├─ scripts/        # database setup scripts
├─ tests/          # test cases
├─ requirements.txt
└─ README.md
```

---

## How to Run
1. **Create virtual environment & install dependencies**
   ```bash
   python -m venv venv
   venv\Scripts\activate     # Windows
   pip install -r requirements.txt
   ```

2. **Start the service**
   ```bash
   uvicorn app.main:app --reload
   ```

3. **Open in browser**
   - Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)  
   - Here you can test the `/authorize` endpoint directly.

---

## How to Test
Run all test cases with:
```bash
pytest
```

---

## Example
Send a POST request to `/authorize`:
```json
{
  "access_token": "valid_token_for_user123",
  "method": "GET",
  "path": "/transactions"
}
```

Response:
```json
{
  "decision": "ALLOW",
  "user_id": "user123",
  "reason": "User has read permission"
}
```

---


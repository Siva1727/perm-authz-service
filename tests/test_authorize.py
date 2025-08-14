import os
os.environ.setdefault("AUTH_PROVIDER", "stub")

import asyncio
import aiosqlite
import json
from httpx import AsyncClient
from app.main import app
from app.config import settings

DB_FILE = settings.DATABASE_URL

async def _ensure_db():
    async with aiosqlite.connect(DB_FILE) as db:
        await db.executescript(open("scripts/seed_db.sql", "r").read())
        await db.commit()

async def _post(ac, token, method, path):
    return await ac.post(
        "/authorize",
        json={"access_token": token, "method": method, "path": path},
        headers={"Content-Type": "application/json"},
    )

async def run_tests():
    await _ensure_db()
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # 1) Should ALLOW - user123 read transactions
        res = await _post(ac, "valid_token_for_user123", "GET", "/transactions")
        assert res.status_code == 200
        body = res.json()
        assert body["decision"] == "ALLOW"

        # 2) Should DENY - user123 delete transactions (explicit deny)
        res = await _post(ac, "valid_token_for_user123", "DELETE", "/transactions/txn-456")
        assert res.status_code == 200
        body = res.json()
        assert body["decision"] == "DENY"

        # 3) Should ALLOW - user456 specific permission for wallet-789 transactions (read)
        res = await _post(ac, "valid_token_for_user456", "GET", "/wallets/wallet-789/transactions")
        assert res.status_code == 200
        body = res.json()
        assert body["decision"] == "ALLOW"

        # 4) Should ALLOW - user789 write to any transaction in any wallet
        res = await _post(ac, "valid_token_for_user789", "POST", "/wallets/wallet-456/transactions/txn-999")
        assert res.status_code == 200
        body = res.json()
        assert body["decision"] == "ALLOW"

        # 5) Should DENY - user456 has only read, not write to wallet-789 transactions
        res = await _post(ac, "valid_token_for_user456", "POST", "/wallets/wallet-789/transactions")
        assert res.status_code == 200
        body = res.json()
        assert body["decision"] == "DENY"

        # 6) Should ALLOW - admin789 global wildcard
        res = await _post(ac, "valid_token_for_admin789", "DELETE", "/accounts/acc-123/settings")
        assert res.status_code == 200
        body = res.json()
        assert body["decision"] == "ALLOW"

        # 7) Optional: wallet-999 test (implementation dependent)
        res = await _post(ac, "valid_token_for_user456", "GET", "/wallets/wallet-999")
        assert res.status_code == 200
        # Our matcher: user456 has 'read wallets/*' so prefix match applies -> ALLOW
        body = res.json()
        assert body["decision"] == "ALLOW"

if __name__ == "__main__":
    asyncio.run(run_tests())

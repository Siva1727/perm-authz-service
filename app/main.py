from __future__ import annotations
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List
from .models import AuthorizeRequest, AuthorizeResponse, MatchedPermission
from .config import settings
from .db import get_db
from .auth.token_validator import validate_and_get_user_id, TokenValidationError
from .permissions.matcher import method_to_action, normalize_resource, PermissionRow, resolve_decision

app = FastAPI(title="Permission Authorization Service", version="1.0.0")

# CORS is optional; enabled to simplify local testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/authorize", response_model=AuthorizeResponse)
async def authorize(req: AuthorizeRequest, db=Depends(get_db)):
    # 1) Validate token -> get user_id
    try:
        user_id = validate_and_get_user_id(req.access_token)
    except TokenValidationError as e:
        raise HTTPException(status_code=401, detail=str(e))

    # 2) Map method/path -> action/resource
    try:
        action = method_to_action(req.method)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    resource = normalize_resource(req.path)

    # 3) Load permissions for user_id
    rows: List[PermissionRow] = []
    async with db.execute(
        "SELECT action, resource, effect FROM user_permissions WHERE user_id = ?",
        (user_id,),
    ) as cursor:
        async for r in cursor:
            rows.append(PermissionRow(action=r["action"], resource=r["resource"], effect=r["effect"]))

    # 4) Resolve decision
    decision, reason, matched = resolve_decision(action, resource, rows)

    # 5) Build response
    return AuthorizeResponse(
        decision=decision,
        user_id=user_id,
        reason=reason,
        matched_permissions=[
            MatchedPermission(action=m.action, resource=m.resource, effect=m.effect) for m in matched
        ],
    )

@app.get("/health")
async def health():
    return {"status": "ok", "mode": settings.AUTH_PROVIDER}

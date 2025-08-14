from pydantic import BaseModel, Field

class AuthorizeRequest(BaseModel):
    access_token: str = Field(..., min_length=1)
    method: str = Field(..., min_length=3)
    path: str = Field(..., min_length=1)

class MatchedPermission(BaseModel):
    action: str
    resource: str
    effect: str

class AuthorizeResponse(BaseModel):
    decision: str
    user_id: str | None = None
    reason: str
    matched_permissions: list[MatchedPermission] = []

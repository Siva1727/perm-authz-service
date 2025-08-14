from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # 'stub' or 'jwks'
    AUTH_PROVIDER: str = Field(default="stub")
    # SQLite file path
    DATABASE_URL: str = Field(default="authz.db")
    # OIDC
    OIDC_ISSUER: str | None = None
    OIDC_JWKS_URL: str | None = None  # if you have the jwks url directly
    OIDC_AUDIENCE: str | None = None
    USER_ID_CLAIM: str = Field(default="sub")

    # optional: toggle simple audit print
    AUDIT_LOG: bool = Field(default=True)

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    PROJECT_NAME: str = "FinSight AI"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = Field(default="finsight-ai-super-secret-production-grade-key-2026-xyz-change-in-prod")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database: Default to local SQLite for instant zero-dependency execution and testing;
    # easily overridden with postgresql+psycopg://user:pass@localhost:5432/finsight via env.
    DATABASE_URL: str = Field(default="sqlite:///./finsight.db")
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    
    # AI configuration
    LLM_PROVIDER: str = Field(default="demo")  # demo, openai, anthropic, gemini, groq
    LLM_API_KEY: Optional[str] = Field(default=None)
    LLM_MODEL: str = Field(default="demo-financial-model")
    
    # Defaults
    DEFAULT_CURRENCY: str = "INR"
    DEFAULT_CURRENCY_SYMBOL: str = "₹"
    
    class Config:
        case_sensitive = True
        env_file = ".env"
        extra = "allow"

settings = Settings()
